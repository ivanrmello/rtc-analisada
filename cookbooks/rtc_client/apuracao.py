"""Cliente da API da Apuração Assistida da CBS (família A).

Fontes:
  F1 = https://docs.receitafederal.gov.br/apuracao-cbs/
  F2 = Receita Integra - Documentação Técnica v1.4 (autenticação)

Modo demonstração (RTC_MODO=demo no .env): nada é enviado à Receita.
As respostas vêm dos exemplos oficiais copiados em cookbooks/exemplos/apuracao-cbs/.
"""

from __future__ import annotations

import json
import os
import time
from pathlib import Path

import requests
from dotenv import load_dotenv

RAIZ = Path(__file__).resolve().parent.parent
load_dotenv(RAIZ / ".env")

URL_TOKEN = "https://api.receitafederal.gov.br/token"  # F2, "Ambientes"
URL_BASE = "https://api.receitafederal.gov.br/apuracao-cbs/v2"  # F1, seção 4 de cada página
PASTA_CACHE = RAIZ / ".cache"
PASTA_EXEMPLOS = RAIZ / "exemplos" / "apuracao-cbs"

# As 4 APIs assíncronas e o nome do arquivo de exemplo de cada uma.
APIS_ASSINCRONAS = {
    "debitos": "debitos.json",
    "creditos": "creditos.json",
    "pagamentos": "pagamentos.json",
    "recolhimentos": "recolhimentos.json",
}


class ErroReceita(Exception):
    """Erro devolvido pela Receita, já traduzido para português claro."""


# Tradução dos erros documentados (F1 seção 4.5 de cada página; F2 "Tabela de Erros").
EXPLICACAO_HTTP = {
    400: "Pedido mal preenchido (por exemplo, corpo sem o campo urlRetorno).",
    401: "A Receita não reconheceu você para esse CNPJ: token vencido ou inválido, "
         "ou a credencial não representa essa empresa.",
    403: "O token é válido, mas a credencial não tem permissão para essa API.",
    404: "Não encontrado. No download, costuma significar que o arquivo ainda não está pronto ou já expirou (48 h).",
    429: "Limite atingido. Lembre: 4 pedidos por API por dia e 2 tokens por hora.",
    500: "Erro do lado da Receita. Tente de novo mais tarde.",
}


def modo_demo() -> bool:
    return os.getenv("RTC_MODO", "demo").strip().lower() == "demo"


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
    dica = EXPLICACAO_HTTP.get(resp.status_code, "")
    raise ErroReceita(f"HTTP {resp.status_code} {codigo}: {mensagem}\n  O que isso quer dizer: {dica}")


# ---------------------------------------------------------------- token ----

def obter_token() -> str:
    """Devolve um token válido, reaproveitando o guardado em disco.

    F2: o token dura 1 hora e só podem ser gerados 2 por hora.
    Por isso ele é guardado em .cache/token.json e reutilizado até 5 minutos antes de vencer.
    """
    if modo_demo():
        return "token-de-demonstracao"

    cache = PASTA_CACHE / "token.json"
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
    """'12.345.678/0001-95' -> '12345678' (as APIs assíncronas usam 8 dígitos, F1/debito §4.1)."""
    digitos = "".join(c for c in cnpj if c.isdigit())
    if len(digitos) not in (8, 14):
        raise ValueError(f"CNPJ '{cnpj}' deveria ter 8 ou 14 dígitos.")
    return digitos[:8]


def abrir_solicitacao(api: str, cnpj: str, url_retorno: str = "") -> dict:
    """⚠️ EFEITO REAL: consome 1 dos 4 pedidos diários dessa API (F1/faq 12).

    Devolve {"tiqueteSolicitacao": ..., "tEASegundos": ...}.
    """
    if api not in APIS_ASSINCRONAS:
        raise ValueError(f"API deve ser uma de {list(APIS_ASSINCRONAS)}")
    if modo_demo():
        return {"tiqueteSolicitacao": f"DEMO-{api}", "tEASegundos": 1}
    resp = requests.post(
        f"{URL_BASE}/{api}/{cnpj_base(cnpj)}",
        headers=_cabecalhos(),
        json={"urlRetorno": url_retorno},  # sem webhook: string vazia (F1/faq 2)
        timeout=60,
    )
    _levantar_erro(resp)
    return resp.json()


def consultar_situacao(tiquete: str) -> dict:
    """PENDENTE, EM_PROCESSAMENTO, CONCLUIDA, ERRO ou EXPIRADA (F1/situacao-solicitacao §4.4)."""
    if modo_demo():
        return {"situacao": "CONCLUIDA"}
    resp = requests.get(f"{URL_BASE}/situacao/{tiquete}", headers=_cabecalhos(), timeout=30)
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
            raise ErroReceita(f"{situacao.get('codigoErro')}: {situacao.get('mensagemErro')}")
        if time.time() - inicio > limite_total:
            raise ErroReceita("Passou de 4 horas sem concluir. Guarde o tíquete e consulte depois.")
        time.sleep(espera)
        espera = min(espera * 2, espera_maxima)


def baixar_arquivo(tiquete: str, api: str) -> dict:
    """Pede o link temporário e baixa o JSON (F1/download).

    A urlAssinada é um segredo temporário: nunca é impressa nem gravada em log (F1/guiaapiassincrona §5.1).
    """
    if modo_demo():
        return _exemplo(APIS_ASSINCRONAS[api])
    resp = requests.get(f"{URL_BASE}/download/{tiquete}", headers=_cabecalhos(), timeout=30)
    _levantar_erro(resp)
    url_assinada = resp.json()["urlAssinada"]
    # Download direto, SEM token e sem cabeçalhos extras (F1/faq 7).
    arquivo = requests.get(url_assinada, timeout=300)
    arquivo.raise_for_status()
    arquivo.encoding = "utf-8"
    return arquivo.json()


def consultar(api: str, cnpj: str, pasta_saida: Path | None = None) -> dict:
    """Atalho: abre, espera, baixa e (opcionalmente) guarda o arquivo em disco."""
    print(f"Abrindo pedido de {api} para o CNPJ base {cnpj_base(cnpj)}"
          f"{' (MODO DEMONSTRAÇÃO)' if modo_demo() else ''}...")
    aberto = abrir_solicitacao(api, cnpj)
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

def gerar_darf_pcont(cnpj14: str, pa: str, valor_parcial: float | None = None) -> dict:
    """⚠️ EFEITO REAL: emite DARF de pagamento de CBS como contribuinte (F1/gerar-darf-contrib)."""
    corpo = {"pa": pa, "opcaoPagamento": "PAGAMENTO_PARCIAL" if valor_parcial else "PAGAMENTO_TOTAL"}
    if valor_parcial:
        corpo["valorDarfParcial"] = round(valor_parcial, 2)
    if modo_demo():
        return _exemplo("darf-pcont-sucesso.json")
    resp = requests.post(f"{URL_BASE}/pcont/{cnpj14}", headers=_cabecalhos(), json=corpo, timeout=60)
    _levantar_erro(resp)
    return resp.json()


def gerar_darf_rad(cnpj: str, itens: list[dict]) -> dict:
    """⚠️ EFEITO REAL: emite DARF de recolhimento como adquirente (F1/gerar-darf-ad).

    itens = [{"chaveDFE": "...", "opcaoPagamento": "PAGAMENTO_TOTAL"}, ...]
    """
    if modo_demo():
        return _exemplo("darf-rad-sucesso.json")
    resp = requests.post(f"{URL_BASE}/rad/{cnpj}", headers=_cabecalhos(), json=itens, timeout=60)
    _levantar_erro(resp)
    return resp.json()
