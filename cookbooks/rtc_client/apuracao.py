"""Cliente da API da Apuração Assistida da CBS (família A).

Fontes:
  F1 = https://docs.receitafederal.gov.br/apuracao-cbs/ (versão de 11/12/2026)
  F2 = Receita Integra - Documentação Técnica v1.4 (autenticação)

Modo demonstração (RTC_MODO=demo no .env): nada é enviado à Receita.
As respostas vêm dos exemplos oficiais copiados em cookbooks/exemplos/apuracao-cbs/.

Ambiente (RTC_AMBIENTE no .env), só vale com RTC_MODO=real:
  producao  -> https://api.receitafederal.gov.br/apuracao-cbs/v2      (dados reais)
  restrita  -> https://api.receitafederal.gov.br/prr-apuracao-cbs/v2  (produção restrita, para testes;
               liberada em 11/12/2026, F1 seção 4 de cada página)
"""

from __future__ import annotations

import json
import os
import re
import time
from decimal import Decimal
from pathlib import Path

import requests
from dotenv import load_dotenv

RAIZ = Path(__file__).resolve().parent.parent
load_dotenv(RAIZ / ".env")

URL_TOKEN = "https://api.receitafederal.gov.br/token"  # F2, "Ambientes"
URLS_BASE = {
    "producao": "https://api.receitafederal.gov.br/apuracao-cbs/v2",
    "restrita": "https://api.receitafederal.gov.br/prr-apuracao-cbs/v2",
}
PASTA_CACHE = RAIZ / ".cache"
PASTA_EXEMPLOS = RAIZ / "exemplos" / "apuracao-cbs"

# Todas as APIs são assíncronas desde 11/12/2026, inclusive as de DARF.
# nome -> (caminho no endereço, arquivo de exemplo, conta na cota de 4/dia?)
APIS = {
    "debitos": ("debitos", "debitos.json", True),
    "creditos": ("creditos", "creditos.json", True),
    "pagamentos": ("pagamentos", "pagamentos.json", True),
    "recolhimentos": ("recolhimentos", "recolhimentos.json", True),
    "darf-pcont": ("pcont", "darf-pcont.json", False),  # F1/guiaapiassincrona §7: DARF fora da cota
    "darf-rad": ("rad", "darf-rad.json", False),
}
# Mantido para quem já usava: as 4 APIs de consulta.
APIS_ASSINCRONAS = {k: v[1] for k, v in APIS.items() if not k.startswith("darf")}


class ErroReceita(Exception):
    """Erro devolvido pela Receita, já traduzido para português claro."""


# Tradução dos erros documentados (F1 seção 4.5 de cada página; F2 "Tabela de Erros").
EXPLICACAO_HTTP = {
    400: "Pedido mal preenchido (por exemplo, corpo sem o campo urlRetorno).",
    401: "A Receita não reconheceu você para esse CNPJ: token vencido ou inválido, "
         "ou a credencial não representa essa empresa.",
    403: "O token é válido, mas a credencial não tem permissão para essa API.",
    404: "Não encontrado. No download, costuma significar que o arquivo ainda não está pronto ou já expirou (48 h).",
    429: "Limite atingido. Lembre: 4 pedidos por API por dia (DARF não conta) e 2 tokens por hora.",
    500: "Erro do lado da Receita. Tente de novo mais tarde.",
    # Não documentado: observado na produção restrita em 16/12/2026 (consulta e DARF), com token válido.
    503: "Serviço da Receita fora do ar no momento (não é erro seu nem da credencial). "
         "Espere e tente mais tarde; para ensaiar, use RTC_MODO=demo. "
         "A documentação não diz se este pedido conta na cota.",
}
# Qualquer outro 5xx não listado acima recebe esta explicação.
EXPLICACAO_5XX = "Problema do lado da Receita. Tente de novo mais tarde; se persistir, guarde o horário."

# Erros que a consulta de situação devolve para as APIs de DARF (F1/situacao-solicitacao §4.5, v1.3).
EXPLICACAO_SITUACAO = {
    "DEBITOS_NAO_ENCONTRADOS": "Nenhum débito encontrado para esse período de apuração.",
    "PA_SEM_SALDO_DEVEDOR": "O período de apuração não tem saldo a pagar.",
    "VALOR_PARCIAL_SUPERIOR_TOTAL": "O valor parcial é maior que o total devido no período.",
    "PCONT_RECUSADO": "A Receita recusou a emissão do DARF.",
    "PCONT_EXPIRADO": "O pedido de DARF expirou antes de ser processado.",
    "DFE_NAO_ENCONTRADO": "Documento fiscal não encontrado.",
    "DFE_SEM_VALOR_PARA_PAGAMENTO": "O documento fiscal não tem valor a pagar.",
    "CNPJ_NAO_ADQUIRENTE": "O seu CNPJ não é o comprador nesse documento fiscal.",
    "VALOR_PARCIAL_SUPERIOR_DFE": "Algum valor parcial é maior que o valor do documento fiscal.",
    "DADOS_PAGAMENTO_RAD_INVALIDOS": "A soma dos valores principais do DARF precisa ser de pelo menos R$ 10,00.",
    "EXPIRADA": "Passou de 240 minutos sem concluir.",
}


def modo_demo() -> bool:
    return os.getenv("RTC_MODO", "demo").strip().lower() == "demo"


def ambiente() -> str:
    valor = os.getenv("RTC_AMBIENTE", "producao").strip().lower()
    if valor not in URLS_BASE:
        raise ErroReceita(f"RTC_AMBIENTE deve ser 'producao' ou 'restrita' (veio '{valor}').")
    return valor


def url_base() -> str:
    return URLS_BASE[ambiente()]


def _exemplo(nome: str) -> dict:
    return json.loads((PASTA_EXEMPLOS / nome).read_text(encoding="utf-8"))


def _levantar_erro(resp: requests.Response) -> None:
    if resp.ok:
        return
    try:
        corpo = resp.json()
    except ValueError:
        corpo = {}
    codigo = corpo.get("codigoErro") or corpo.get("cdRetorno") or ""
    mensagem = corpo.get("mensagemErro") or corpo.get("mensagem") or resp.text[:200]
    dica = EXPLICACAO_HTTP.get(resp.status_code) or (EXPLICACAO_5XX if resp.status_code >= 500 else "")
    detalhes = f"\n  Detalhes: {corpo['dadosInvalidos']}" if corpo.get("dadosInvalidos") else ""
    raise ErroReceita(f"HTTP {resp.status_code} {codigo}: {mensagem}{detalhes}\n  O que isso quer dizer: {dica}")


# ---------------------------------------------------------------- token ----

def obter_token() -> str:
    """Devolve um token válido, reaproveitando o guardado em disco.

    F2: o token dura 1 hora e só podem ser gerados 2 por hora.
    Por isso ele é guardado em .cache/token_<ambiente>.json e reutilizado até 5 minutos antes de vencer.
    [GAP NA DOCUMENTAÇÃO] A F1 não diz se a produção restrita usa a mesma credencial e o mesmo
    servidor de token da produção. Aqui usamos o mesmo, com cache separado por ambiente.
    """
    if modo_demo():
        return "token-de-demonstracao"

    cache = PASTA_CACHE / f"token_{ambiente()}.json"
    if cache.exists():
        dados = json.loads(cache.read_text(encoding="utf-8"))
        if dados.get("expira_em", 0) - 300 > time.time():
            return dados["access_token"]

    client_id = os.getenv("RECEITA_CLIENT_ID")
    client_secret = os.getenv("RECEITA_CLIENT_SECRET")
    if not client_id or not client_secret:
        raise ErroReceita("Preencha RECEITA_CLIENT_ID e RECEITA_CLIENT_SECRET no arquivo .env.")

    # [GAP NA DOCUMENTAÇÃO] O manual (F2) só mostra os três campos.
    # Aqui eles vão como formulário, o padrão da RFC 6749 §4.4 citada no próprio manual.
    resp = requests.post(
        URL_TOKEN,
        data={
            "grant_type": "client_credentials",
            "client_id": client_id,
            "client_secret": client_secret,
        },
        timeout=30,
    )
    _levantar_erro(resp)
    corpo = resp.json()
    validade = int(corpo.get("expires_in", 3600))  # F2: 60 minutos
    PASTA_CACHE.mkdir(exist_ok=True)
    cache.write_text(
        json.dumps({"access_token": corpo["access_token"], "expira_em": time.time() + validade}),
        encoding="utf-8",
    )
    return corpo["access_token"]


def _cabecalhos() -> dict:
    return {
        "Authorization": f"Bearer {obter_token()}",
        "Content-Type": "application/json",
        "Accept": "application/json",
    }


# ------------------------------------------------- fluxo assíncrono --------

def cnpj_base(cnpj: str) -> str:
    """'12.345.678/0001-95' -> '12345678'.

    Todas as APIs, inclusive as de DARF desde 11/12/2026, usam o CNPJ base de 8 dígitos
    (F1/debito §4.1, F1/gerar-darf-contrib §4.1, F1/gerar-darf-ad §4.1).
    """
    digitos = "".join(c for c in cnpj if c.isdigit())
    if len(digitos) not in (8, 14):
        raise ValueError(f"CNPJ '{cnpj}' deveria ter 8 ou 14 dígitos.")
    return digitos[:8]


def pasta_historico(cnpj: str) -> Path:
    """Pasta do histórico de consultas (receitas 04 e 09), separada por modo e ambiente.

      demo      -> saida/historico-demo/<cnpj8>/      (exemplos oficiais, nunca dados do cliente)
      restrita  -> saida/historico-restrita/<cnpj8>/  (ambiente de testes da Receita)
      producao  -> saida/historico/<cnpj8>/           (dados reais; caminho de sempre)

    Assim um ensaio em demo ou na produção restrita nunca se mistura com o histórico real:
    a receita 09 usa o histórico para não gastar cota, e leria exemplos como se fossem do cliente.
    """
    if modo_demo():
        nome = "historico-demo"
    elif ambiente() == "restrita":
        nome = "historico-restrita"
    else:
        nome = "historico"
    return RAIZ / "saida" / nome / cnpj_base(cnpj)


def abrir_solicitacao(api: str, cnpj: str, corpo_extra: dict | list | None = None, url_retorno: str = "") -> dict:
    """Abre um pedido e devolve {"tiqueteSolicitacao": ..., "tEASegundos": ...}.

    ⚠️ EFEITO REAL: as APIs de consulta gastam 1 dos 4 pedidos diários (F1/faq 12);
    as de DARF não gastam cota, mas emitem um documento de arrecadação real.
    """
    if api not in APIS:
        raise ValueError(f"API deve ser uma de {list(APIS)}")
    caminho, _, _ = APIS[api]
    corpo = {"urlRetorno": url_retorno}  # sem webhook: string vazia; com webhook, só HTTPS (F1 v1.4)
    if corpo_extra:
        corpo.update(corpo_extra)
    if modo_demo():
        return {"tiqueteSolicitacao": f"DEMO-{api}", "tEASegundos": 1}
    resp = requests.post(f"{url_base()}/{caminho}/{cnpj_base(cnpj)}", headers=_cabecalhos(), json=corpo, timeout=60)
    _levantar_erro(resp)
    return resp.json()


def consultar_situacao(tiquete: str) -> dict:
    """PENDENTE, EM_PROCESSAMENTO, CONCLUIDA, ERRO ou EXPIRADA (F1/situacao-solicitacao §4.4)."""
    if modo_demo():
        return {"situacao": "CONCLUIDA"}
    resp = requests.get(f"{url_base()}/situacao/{tiquete}", headers=_cabecalhos(), timeout=30)
    _levantar_erro(resp)
    return resp.json()


def aguardar_conclusao(tiquete: str, espera_inicial: int = 60, espera_maxima: int = 900,
                       limite_total: int = 4 * 60 * 60) -> None:
    """Consulta a situação com intervalo crescente até concluir.

    O processamento pode levar até 240 minutos (F1/guiaapiassincrona §5).
    """
    inicio = time.time()
    espera = espera_inicial
    while True:
        situacao = consultar_situacao(tiquete)
        estado = situacao.get("situacao")
        print(f"  situação: {estado}")
        if estado == "CONCLUIDA":
            return
        if estado in ("ERRO", "EXPIRADA"):
            codigo = situacao.get("codigoErro", "")
            explicacao = EXPLICACAO_SITUACAO.get(codigo, "")
            detalhes = f"\n  Detalhes: {situacao['dadosInvalidos']}" if situacao.get("dadosInvalidos") else ""
            raise ErroReceita(f"{codigo}: {situacao.get('mensagemErro')}{detalhes}"
                              + (f"\n  O que isso quer dizer: {explicacao}" if explicacao else ""))
        if time.time() - inicio > limite_total:
            raise ErroReceita("Passou de 4 horas sem concluir. Guarde o tíquete e consulte depois.")
        time.sleep(espera)
        espera = min(espera * 2, espera_maxima)


def baixar_arquivo(tiquete: str, api: str) -> dict:
    """Pede o link temporário e baixa o JSON (F1/download).

    A urlAssinada é um segredo temporário: nunca é impressa nem gravada em log (F1/guiaapiassincrona §5.1).
    """
    if modo_demo():
        return _exemplo(APIS[api][1])
    resp = requests.get(f"{url_base()}/download/{tiquete}", headers=_cabecalhos(), timeout=30)
    _levantar_erro(resp)
    url_assinada = resp.json()["urlAssinada"]
    # Download direto, SEM token e sem cabeçalhos extras (F1/faq 7).
    arquivo = requests.get(url_assinada, timeout=300)
    arquivo.raise_for_status()
    arquivo.encoding = "utf-8"
    return arquivo.json()


def consultar(api: str, cnpj: str, pasta_saida: Path | None = None, corpo_extra: dict | None = None) -> dict:
    """Atalho: abre, espera, baixa e (opcionalmente) guarda o arquivo em disco."""
    rotulo = " (MODO DEMONSTRAÇÃO)" if modo_demo() else f" (ambiente: {ambiente()})"
    print(f"Abrindo pedido de {api} para o CNPJ base {cnpj_base(cnpj)}{rotulo}...")
    aberto = abrir_solicitacao(api, cnpj, corpo_extra)
    tiquete = aberto["tiqueteSolicitacao"]
    print(f"  tíquete: {tiquete} | tempo estimado: {aberto.get('tEASegundos')} s")
    aguardar_conclusao(tiquete, espera_inicial=1 if modo_demo() else 60)
    dados = baixar_arquivo(tiquete, api)
    if pasta_saida:
        pasta_saida.mkdir(parents=True, exist_ok=True)
        nome = f"{api}_{cnpj_base(cnpj)}_{time.strftime('%Y%m%d-%H%M%S')}.json"
        (pasta_saida / nome).write_text(json.dumps(dados, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"  arquivo guardado em {pasta_saida / nome}")
    return dados


# ------------------------------------------------------------- DARF --------
# Desde 11/12/2026 (F1/gerar-darf-* v1.1 e v1.2): assíncronas, CNPJ base de 8 dígitos,
# fora da cota de 4/dia. O resultado vem no arquivo baixado pela urlAssinada.

def gerar_darf_pcont(cnpj: str, pa: str, valor_parcial: float | None = None,
                     pasta_saida: Path | None = None) -> dict:
    """⚠️ EFEITO REAL: emite DARF de pagamento de CBS como contribuinte (F1/gerar-darf-contrib)."""
    if not re.fullmatch(r"\d{2}/\d{4}", pa):
        raise ValueError("O período de apuração deve estar no formato MM/AAAA.")
    corpo = {"pa": pa, "opcaoPagamento": "PAGAMENTO_PARCIAL" if valor_parcial else "PAGAMENTO_TOTAL"}
    if valor_parcial:
        corpo["valorDarfParcial"] = float(round(Decimal(str(valor_parcial)), 2))
    return consultar("darf-pcont", cnpj, pasta_saida, corpo)


def gerar_darf_rad(cnpj: str, chaves: list[str], valores_parciais: list[float] | None = None,
                   pasta_saida: Path | None = None) -> dict:
    """⚠️ EFEITO REAL: emite DARF de recolhimento de CBS como adquirente (F1/gerar-darf-ad).

    chaves: de 1 a 99 chaves de acesso (44 dígitos) das notas de compra, sem repetição.
    valores_parciais: None para pagar o total; ou uma lista com um valor por chave, na mesma ordem.
    A soma dos valores principais precisa ser de pelo menos R$ 10,00 (validado pela Receita).
    """
    if not 1 <= len(chaves) <= 99:
        raise ValueError("Informe de 1 a 99 chaves de documento fiscal.")
    for chave in chaves:
        if not re.fullmatch(r"\d{44}", chave):
            raise ValueError(f"Chave inválida (precisa de 44 dígitos): {chave}")
    if len(set(chaves)) != len(chaves):
        raise ValueError("Há chaves de documento fiscal repetidas.")
    corpo: dict = {"chaveDFE": chaves, "opcaoPagamento": "PAGAMENTO_TOTAL"}
    if valores_parciais is not None:
        if len(valores_parciais) != len(chaves):
            raise ValueError("Para pagamento parcial, informe um valor para cada chave, na mesma ordem.")
        if sum(Decimal(str(v)) for v in valores_parciais) < Decimal("10.00"):
            raise ValueError("A soma dos valores do DARF precisa ser de pelo menos R$ 10,00.")
        corpo["opcaoPagamento"] = "PAGAMENTO_PARCIAL"
        corpo["valorDarfParcial"] = [float(round(Decimal(str(v)), 2)) for v in valores_parciais]
    return consultar("darf-rad", cnpj, pasta_saida, corpo)
