"""Receita 09 - RAD: recolher a CBS da nota do fornecedor, como adquirente.

Três comandos, na ordem da rotina do guia (capítulo 6.6):

  candidatas  Lista as notas de compra com crédito ainda "a apropriar".
              Usa o histórico da receita 04, se existir (não gasta cota);
              senão, consulta os créditos (gasta 1 dos 4 pedidos do dia).
  gerar       ⚠️ EFEITO REAL: gera o DARF RAD de UMA nota (F1/gerar-darf-ad).
  conferir    Consulta os recolhimentos feitos como adquirente (F1/recolhimentos)
              e mostra quais DARFs gerados aqui já aparecem na Receita.

Rodar:  python receitas/09-rad-recolhimento-adquirente/rad.py candidatas
        python receitas/09-rad-recolhimento-adquirente/rad.py gerar CHAVE_DE_44_DIGITOS
        python receitas/09-rad-recolhimento-adquirente/rad.py gerar CHAVE_DE_44_DIGITOS 500,00   (parcial)
        python receitas/09-rad-recolhimento-adquirente/rad.py conferir

Cuidados (todos documentados no guia, capítulo 6.9):
  - A documentação não diz se pedir duas vezes gera dois DARFs [GAP NA DOCUMENTAÇÃO].
    Por isso cada DARF gerado fica registrado em saida/rad/ e a receita se recusa
    a gerar de novo para a mesma nota (a não ser com --forcar).
  - O pedido aceita várias notas, mas a doc não diz se volta um DARF por nota ou um
    para todas [GAP NA DOCUMENTAÇÃO]. Por isso esta receita manda UMA nota por pedido.
  - A tabela da doc pede CNPJ de 14 dígitos; o exemplo usa 8 [INCONSISTÊNCIA NA DOC].
    Aqui vai o de 14, como na tabela e na receita 05.
"""

from __future__ import annotations

import importlib.util
import json
import os
import re
import sys
import time
from decimal import Decimal, InvalidOperation
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))

from rtc_client import apuracao, planilha  # noqa: E402

EXPLICA_RETORNO = {  # F1/gerar-darf-ad §4.5
    "DARF_GERADO": "DARF gerado com sucesso.",
    "DFE_NAO_ENCONTRADO": "Nota não encontrada, ou não ligada ao seu CNPJ.",
    "VALOR_PARCIAL_SUPERIOR_DFE": "O valor parcial é maior que o valor da nota.",
    "CNPJ_NAO_ADQUIRENTE": "O seu CNPJ não é o comprador (destinatário) dessa nota.",
    "DADOS_DE_ENTRADA_INVALIDOS": "Algum dado foi preenchido errado.",
}

USO = (
    "Uso:\n"
    "  python rad.py candidatas\n"
    "  python rad.py gerar CHAVE_DE_44_DIGITOS [valor_parcial] [--forcar]\n"
    "  python rad.py conferir"
)


# ------------------------------------------------------------ apoio --------

def cnpj_do_env() -> str:
    return "".join(c for c in os.getenv("CNPJ", "") if c.isdigit())


def pasta_historico() -> Path:
    """A mesma pasta da receita 04: o que uma consulta guarda, a outra aproveita."""
    return RAIZ / "saida" / "historico" / apuracao.cnpj_base(cnpj_do_env() or "12345678")


def pasta_registro() -> Path:
    """Onde ficam os DARFs gerados. Em demonstração, numa pasta separada."""
    pasta = RAIZ / "saida" / "rad"
    return pasta / "demo" if apuracao.modo_demo() else pasta


def carregar_rotina():
    """Reaproveita montar_livro() da receita 04 (a pasta tem hífen, então não dá para importar direto)."""
    caminho = RAIZ / "receitas" / "04-rotina-diaria-livro-cbs" / "rotina.py"
    spec = importlib.util.spec_from_file_location("rotina04", caminho)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def confirmar_cota(api: str) -> bool:
    if apuracao.modo_demo():
        return True
    print(f"⚠️  EFEITO REAL: isto usa 1 dos 4 pedidos de {api.upper()} que a credencial tem por dia.")
    return input("Continuar? (s/n) ").strip().lower() == "s"


# ------------------------------------------------------- candidatas -------

def candidatas() -> None:
    pasta = pasta_historico()
    rotina = carregar_rotina()
    if apuracao.modo_demo() or not any(pasta.glob("creditos_*.json")):
        if not apuracao.modo_demo():
            print("Não achei histórico de créditos da receita 04; vou consultar a Receita.")
        if not confirmar_cota("creditos"):
            return
        try:
            apuracao.consultar("creditos", cnpj_do_env() or "12345678", pasta_saida=pasta)
        except apuracao.ErroReceita as erro:
            print(f"\n❌ {erro}")
            sys.exit(1)
    else:
        print(f"Usando o histórico de créditos em {pasta} (não gasta cota).")

    livro = rotina.montar_livro("creditos", pasta)
    # "aApropriar" = crédito que ainda não está disponível (F1/credito §5).
    # Só origem NORMAL: devoluções e cancelamentos não são compras a quitar.
    lista = [l for l in livro if l["a_apropriar"] > 0 and l["origem"] == "NORMAL"]
    lista.sort(key=lambda l: l["a_apropriar"], reverse=True)

    if not lista:
        print("\nNenhuma nota com crédito a apropriar no histórico.")
        return
    print(f"\n{len(lista)} nota(s) com crédito ainda preso (candidatas ao RAD):\n")
    print(f"{'Período':<9}{'Doc':<7}{'A apropriar':>16}  Chave")
    for l in lista:
        print(f"{l['periodo']:<9}{l['documento']:<7}{planilha.brl(l['a_apropriar']):>16}  {l['chave']}")
    destino = RAIZ / "saida" / "rad_candidatas.csv"
    planilha.salvar_csv(lista, destino)
    print(f"\nPlanilha: {destino}")
    print("Isto é uma leitura das regras, não uma ordem: a decisão de recolher é sua (guia, 6.2 e 6.4).")


# ------------------------------------------------------------ gerar -------

def gerar(args: list[str]) -> None:
    forcar = "--forcar" in args
    args = [a for a in args if a != "--forcar"]
    if not args:
        print(USO)
        sys.exit(2)

    chave = "".join(c for c in args[0] if c.isdigit())
    if len(chave) != 44:
        print(f"A chave precisa ter 44 dígitos; esta tem {len(chave)}.")
        sys.exit(2)

    parcial = None
    if len(args) > 1:
        try:
            parcial = Decimal(args[1].replace(".", "").replace(",", ".")) if "," in args[1] else Decimal(args[1])
        except InvalidOperation:
            print(f"Valor parcial inválido: {args[1]}")
            sys.exit(2)
        if parcial <= 0:
            print("O valor parcial precisa ser maior que zero.")
            sys.exit(2)

    cnpj14 = cnpj_do_env()
    if len(cnpj14) != 14:
        print("Para DARF a tabela da documentação pede o CNPJ completo (14 dígitos) no .env.")
        sys.exit(2)

    registro = pasta_registro() / f"{chave}.json"
    if registro.exists() and not forcar:
        anterior = json.loads(registro.read_text(encoding="utf-8"))
        print("⛔ Já existe um DARF RAD gerado por esta receita para essa nota:")
        print(f"   gerado em {anterior.get('gerado_em')} | arquivo {registro}")
        print("   A documentação não diz se pedir de novo gera outro DARF. Pague o que já foi gerado.")
        print("   Se tiver certeza de que precisa de outro, repita com --forcar.")
        sys.exit(1)

    item = {"chaveDFE": chave, "opcaoPagamento": "PAGAMENTO_PARCIAL" if parcial else "PAGAMENTO_TOTAL"}
    if parcial:
        item["valorDarfParcial"] = float(parcial.quantize(Decimal("0.01")))

    tipo = f"PARCIAL de {planilha.brl(parcial)}" if parcial else "TOTAL (todo o débito ainda aberto da nota)"
    print(f"Comprador (seu CNPJ): {cnpj14}")
    print(f"Nota:                 {chave}")
    print(f"Pagamento:            {tipo}")
    if not apuracao.modo_demo():
        print("\n⚠️  EFEITO REAL: um DARF de verdade será emitido na Receita,")
        print("   para pagar a CBS do FORNECEDOR. Combine antes o desconto no preço (guia, 6.4).")
        if input("Digite os 6 últimos dígitos da chave para confirmar: ").strip() != chave[-6:]:
            print("Cancelado.")
            return

    try:
        r = apuracao.gerar_darf_rad(cnpj14, [item])
    except apuracao.ErroReceita as erro:
        print(f"\n❌ {erro}")
        sys.exit(1)

    codigo = r.get("cdRetorno")
    print(f"\n{codigo}: {EXPLICA_RETORNO.get(codigo, r.get('mensagem', ''))}")
    if r.get("dadosInvalidos"):
        print("Campos com problema:", ", ".join(r["dadosInvalidos"]))
    if codigo != "DARF_GERADO":
        sys.exit(1)

    registro.parent.mkdir(parents=True, exist_ok=True)
    registro.write_text(json.dumps({"gerado_em": time.strftime("%Y-%m-%d %H:%M:%S"), "pedido": item,
                                    "resposta": r}, ensure_ascii=False, indent=2), encoding="utf-8")

    info, darf = r["informacoesPagamento"], r["darf"]
    print(f"Pagar até:   {info['dataMaximaPagamento']}")
    print(f"Principal    {planilha.brl(Decimal(str(info['valorDarfPrincipal'])))}")
    print(f"TOTAL        {planilha.brl(Decimal(str(info['valorDarfTotal'])))}")
    if info["valorDarfTotal"] != info["valorDarfPrincipal"]:
        print("⚠️  O total é maior que o principal: há acréscimos (multa/juros) do débito do fornecedor.")
    print(f"PDF do DARF: {darf['linkDarfPDF']}")
    print(f"Código de barras: {darf['codigoBarras']}")
    print(f"\nRegistrado em {registro}")
    print("Próximos passos: pagar o DARF, avisar o fornecedor e, depois, rodar 'conferir'.")


# --------------------------------------------------------- conferir -------

def conferir() -> None:
    if not confirmar_cota("recolhimentos"):
        return
    pasta = pasta_historico()
    try:
        arquivo = apuracao.consultar("recolhimentos", cnpj_do_env() or "12345678", pasta_saida=pasta)
    except apuracao.ErroReceita as erro:
        print(f"\n❌ {erro}")
        sys.exit(1)

    novos = planilha.linhas_pagamentos(arquivo)
    print(f"\nArquivo gerado pela Receita em {arquivo['geradoEm']} | itens novos: {len(novos)}")

    # O livro junta todas as consultas guardadas (as desta receita e as da receita 04).
    livro = carregar_rotina().montar_livro("recolhimentos", pasta)
    pagas = {l["chave_dfe"] for l in livro}

    if livro:
        print(f"\n{'DARF':<19}{'Período':<9}{'Fornecedor':<16}{'Principal':>14}{'Total':>14}  Chave")
        for l in livro:
            print(f"{l['numero_darf']:<19}{l['periodo']:<9}{l['contraparte']:<16}"
                  f"{planilha.brl(l['principal']):>14}{planilha.brl(l['total']):>14}  {l['chave_dfe']}")
            if l["total"] > l["principal"]:
                print(f"{'':<19}↳ inclui multa {planilha.brl(l['multa'])} e juros {planilha.brl(l['juros'])}")
        destino = RAIZ / "saida" / "rad_recolhimentos.csv"
        planilha.salvar_csv(livro, destino)
        print(f"\nPlanilha: {destino}")
    else:
        print("Nenhum recolhimento como adquirente no histórico.")

    gerados = sorted(p.stem for p in pasta_registro().glob("*.json"))
    pendentes = [c for c in gerados if c not in pagas]
    if gerados:
        print(f"\nDARFs gerados por esta receita: {len(gerados)} | já aparecem na Receita: "
              f"{len(gerados) - len(pendentes)} | ainda não aparecem: {len(pendentes)}")
        for c in pendentes:
            print(f"  ⏳ {c}  (ainda não pago, ou pagamento ainda não processado pela Receita)")
    print("\nPara ver o crédito liberado, rode 'candidatas' de novo ou a receita 03 (funil de créditos).")


def main() -> None:
    if len(sys.argv) < 2 or sys.argv[1] not in ("candidatas", "gerar", "conferir"):
        print(USO)
        sys.exit(2)
    comando = sys.argv[1]
    if comando == "candidatas":
        candidatas()
    elif comando == "gerar":
        gerar(sys.argv[2:])
    else:
        conferir()


if __name__ == "__main__":
    main()
