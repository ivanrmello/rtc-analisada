"""Receita 09 - RAD: recolher a CBS da nota do fornecedor, como adquirente.

Três comandos, na ordem da rotina do guia (capítulo 6.6):

  candidatas  Lista as notas de compra com crédito ainda "a apropriar".
              Usa o histórico da receita 04, se existir (não gasta cota);
              senão, consulta os créditos (gasta 1 dos 4 pedidos do dia).
  gerar       ⚠️ EFEITO REAL: gera UM DARF RAD para 1 a 99 notas (F1/gerar-darf-ad).
  conferir    Consulta os recolhimentos feitos como adquirente (F1/recolhimentos)
              e mostra quais DARFs gerados aqui já aparecem na Receita.

Rodar:  python receitas/09-rad-recolhimento-adquirente/rad.py candidatas
        python receitas/09-rad-recolhimento-adquirente/rad.py gerar CHAVE1 [CHAVE2 ...]          (total)
        python receitas/09-rad-recolhimento-adquirente/rad.py gerar CHAVE1:500,00 CHAVE2:20,00  (parcial)
        python receitas/09-rad-recolhimento-adquirente/rad.py gerar CHAVE 500,00                (parcial, uma nota)
        python receitas/09-rad-recolhimento-adquirente/rad.py conferir

Como a API funciona desde 11/12/2026 (F1/gerar-darf-ad v1.1 e v1.2):
  - assíncrona: pedido -> tíquete -> situação -> download do resultado com o DARF;
  - CNPJ base (8 dígitos) no endereço; não gasta a cota de 4 pedidos por dia;
  - um DARF para uma lista de 1 a 99 chaves, sem repetição;
  - a soma dos valores principais precisa ser de pelo menos R$ 10,00. Para notas pequenas,
    junte várias no mesmo DARF;
  - para testar sem efeito real, use RTC_MODO=real e RTC_AMBIENTE=restrita (produção restrita).

Cuidados (documentados no guia, capítulo 6.9):
  - A documentação não diz se pedir duas vezes gera dois DARFs [GAP NA DOCUMENTAÇÃO].
    Por isso cada nota com DARF gerado fica registrada em saida/rad/ e a receita se recusa
    a gerar de novo para a mesma nota (a não ser com --forcar).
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

# Desde 11/12/2026 o arquivo de retorno só traz DARF_GERADO (F1/gerar-darf-ad §5).
# Os erros chegam pela situação do pedido e são traduzidos por rtc_client.apuracao.

USO = (
    "Uso:\n"
    "  python rad.py candidatas\n"
    "  python rad.py gerar CHAVE1[:valor_parcial] [CHAVE2[:valor_parcial] ...] [--forcar]\n"
    "  python rad.py gerar CHAVE valor_parcial [--forcar]\n"
    "  python rad.py conferir"
)


# ------------------------------------------------------------ apoio --------

def cnpj_do_env() -> str:
    return "".join(c for c in os.getenv("CNPJ", "") if c.isdigit())


def pasta_historico() -> Path:
    """A mesma pasta da receita 04: o que uma consulta guarda, a outra aproveita.

    Separada por modo e ambiente (demo, restrita, produção): um ensaio nunca é lido como dado real.
    """
    return apuracao.pasta_historico(cnpj_do_env() or "12345678")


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

    def valor(texto: str) -> Decimal:
        try:
            v = Decimal(texto.replace(".", "").replace(",", ".")) if "," in texto else Decimal(texto)
        except InvalidOperation:
            print(f"Valor parcial inválido: {texto}")
            sys.exit(2)
        if v <= 0:
            print("O valor parcial precisa ser maior que zero.")
            sys.exit(2)
        return v.quantize(Decimal("0.01"))

    # Forma antiga continua valendo: "gerar CHAVE 500,00" = uma nota, parcial.
    if len(args) == 2 and ":" not in args[0] and len("".join(c for c in args[1] if c.isdigit())) != 44:
        args = [f"{args[0]}:{args[1]}"]

    chaves: list[str] = []
    parciais: list[Decimal] = []
    for item in args:
        texto_chave, _, texto_valor = item.partition(":")
        chave = "".join(c for c in texto_chave if c.isdigit())
        if len(chave) != 44:
            print(f"A chave precisa ter 44 dígitos; esta tem {len(chave)}: {texto_chave}")
            sys.exit(2)
        chaves.append(chave)
        if texto_valor:
            parciais.append(valor(texto_valor))

    if parciais and len(parciais) != len(chaves):
        print("Para pagamento parcial, informe CHAVE:VALOR para todas as notas (um valor por nota).")
        sys.exit(2)
    if not 1 <= len(chaves) <= 99:
        print("Um DARF RAD aceita de 1 a 99 notas.")
        sys.exit(2)
    if len(set(chaves)) != len(chaves):
        print("Há chaves repetidas na lista.")
        sys.exit(2)
    if parciais and sum(parciais) < Decimal("10.00"):
        print("A soma dos valores do DARF precisa ser de pelo menos R$ 10,00. Junte mais notas no mesmo DARF.")
        sys.exit(2)

    cnpj = cnpj_do_env()
    if len(cnpj) not in (8, 14):
        print("Preencha o CNPJ do comprador no .env (a API usa os 8 primeiros dígitos).")
        sys.exit(2)

    ja_gerados = [c for c in chaves if (pasta_registro() / f"{c}.json").exists()]
    if ja_gerados and not forcar:
        print("⛔ Já existe DARF RAD gerado por esta receita para:")
        for c in ja_gerados:
            anterior = json.loads((pasta_registro() / f"{c}.json").read_text(encoding="utf-8"))
            print(f"   {c} (gerado em {anterior.get('gerado_em')})")
        print("   A documentação não diz se pedir de novo gera outro DARF. Pague o que já foi gerado.")
        print("   Tire essas notas da lista ou, se tiver certeza, repita com --forcar.")
        sys.exit(1)

    tipo = (f"PARCIAL, total de {planilha.brl(sum(parciais))}" if parciais
            else "TOTAL (todo o débito ainda aberto de cada nota)")
    print(f"Comprador (CNPJ base): {apuracao.cnpj_base(cnpj)}")
    print(f"Notas no DARF:         {len(chaves)}")
    for i, c in enumerate(chaves):
        print(f"   {c}" + (f"  {planilha.brl(parciais[i])}" if parciais else ""))
    print(f"Pagamento:             {tipo}")
    if not apuracao.modo_demo():
        print(f"\n⚠️  EFEITO REAL ({apuracao.ambiente()}): um DARF de verdade será emitido na Receita,")
        print("   para pagar a CBS do FORNECEDOR. Combine antes o desconto no preço (guia, 6.4).")
        esperado = chaves[0][-6:] if len(chaves) == 1 else str(len(chaves))
        pergunta = ("Digite os 6 últimos dígitos da chave para confirmar: " if len(chaves) == 1
                    else "Digite a quantidade de notas para confirmar: ")
        if input(pergunta).strip() != esperado:
            print("Cancelado.")
            return

    try:
        r = apuracao.gerar_darf_rad(cnpj, chaves, [float(v) for v in parciais] or None,
                                    pasta_saida=RAIZ / "saida" / "darf")
    except (apuracao.ErroReceita, ValueError) as erro:
        print(f"\n❌ {erro}")
        sys.exit(1)

    if r.get("cdRetorno") != "DARF_GERADO":
        print(f"\n{r.get('cdRetorno')}: {r.get('mensagem', '')}")
        sys.exit(1)
    print("\nDARF_GERADO")

    pedido = {"chaveDFE": chaves, "valorDarfParcial": [float(v) for v in parciais] or None}
    registro = pasta_registro()
    registro.mkdir(parents=True, exist_ok=True)
    for c in chaves:
        (registro / f"{c}.json").write_text(
            json.dumps({"gerado_em": time.strftime("%Y-%m-%d %H:%M:%S"), "pedido": pedido, "resposta": r},
                       ensure_ascii=False, indent=2), encoding="utf-8")

    info, darf = r["informacoesPagamento"], r["darf"]
    print(f"Pagar até:   {info['dataMaximaPagamento']}")
    print(f"Principal    {planilha.brl(Decimal(str(info['valorDarfPrincipal'])))}")
    print(f"TOTAL        {planilha.brl(Decimal(str(info['valorDarfTotal'])))}")
    if info["valorDarfTotal"] != info["valorDarfPrincipal"]:
        print("⚠️  O total é maior que o principal: há acréscimos (multa/juros) do débito do fornecedor.")
    print(f"PDF do DARF: {darf['linkDarfPDF']}")
    print(f"Código de barras: {darf['codigoBarras']}")
    print(f"\nRegistrado em {registro} (um arquivo por nota)")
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
