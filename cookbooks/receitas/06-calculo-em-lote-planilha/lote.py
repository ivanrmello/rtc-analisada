"""Receita 06 - Simular CBS/IBS de uma planilha inteira de itens.

Entrada: um CSV (separado por ';', como o Excel em português salva) com uma linha por item.
Saída:   o mesmo CSV com colunas de CBS, IBS e o erro de cada linha, se houver.

Usa o endpoint de "observabilidade": um item com problema NÃO derruba os outros
(cada item volta com estadoItem = CALCULADO, INCONSISTENCIA_ENTRADA etc.).

Colunas esperadas (veja itens_exemplo.csv):
  nota;data;municipio;uf;tpDoc;ncm;nbs;cst;cClassTrib;baseCalculo;quantidade;unidade
Linhas com o mesmo valor em "nota" viram itens da mesma operação.

Rodar:  python receitas/06-calculo-em-lote-planilha/lote.py
        python receitas/06-calculo-em-lote-planilha/lote.py minha_planilha.csv
"""

import csv
import sys
from collections import defaultdict
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))

from rtc_client import calculadora  # noqa: E402

AQUI = Path(__file__).resolve().parent


def numero(texto: str) -> float:
    """'1.234,56' ou '1234.56' -> 1234.56"""
    texto = texto.strip()
    if "," in texto:
        texto = texto.replace(".", "").replace(",", ".")
    return float(texto)


def montar_operacao(nota: str, linhas: list[dict]) -> dict:
    primeira = linhas[0]
    itens = []
    for i, l in enumerate(linhas, start=1):
        item = {
            "numero": i,
            "cst": l["cst"].strip().zfill(3),
            "cClassTrib": l["cClassTrib"].strip().zfill(6),
            "baseCalculo": numero(l["baseCalculo"]),
            "quantidade": numero(l.get("quantidade") or "1"),
            "unidade": (l.get("unidade") or "UN").strip(),
        }
        if l.get("ncm", "").strip():
            item["ncm"] = l["ncm"].strip()
        if l.get("nbs", "").strip():
            item["nbs"] = l["nbs"].strip()
        itens.append(item)
    return {
        "id": f"lote-{nota}",
        "versao": "1.0.0",
        "dhFatoGerador": f"{primeira['data'].strip()}T12:00:00-03:00",
        "municipio": int(primeira["municipio"]),
        "uf": primeira["uf"].strip().upper(),
        "tpDoc": int(primeira["tpDoc"]),
        "itens": itens,
    }


def main() -> None:
    entrada = Path(sys.argv[1]) if len(sys.argv) > 1 else AQUI / "itens_exemplo.csv"
    with entrada.open(encoding="utf-8-sig") as f:
        linhas = list(csv.DictReader(f, delimiter=";"))

    por_nota = defaultdict(list)
    for linha in linhas:
        por_nota[linha["nota"]].append(linha)

    print(f"{len(linhas)} itens em {len(por_nota)} notas -> {calculadora.url_base()}\n")
    saida = []
    for nota, itens in por_nota.items():
        try:
            resposta = calculadora.calcular_com_observabilidade(montar_operacao(nota, itens))
        except calculadora.ErroCalculadora as erro:
            # Erro da nota inteira (ex.: município inválido): marca todas as linhas.
            for l in itens:
                saida.append({**l, "situacao": "ERRO_NA_NOTA", "cbs": "", "ibs": "", "erro": str(erro).splitlines()[0]})
            print(f"Nota {nota}: ❌ {str(erro).splitlines()[0]}")
            continue
        for l, obj in zip(itens, resposta["objetos"]):
            linha = {**l, "situacao": obj["estadoItem"], "cbs": "", "ibs": "", "erro": ""}
            if obj.get("tribCalc"):
                g = obj["tribCalc"]["IBSCBS"]["gIBSCBS"]
                linha["cbs"] = g["gCBS"]["vCBS"].replace(".", ",")
                linha["ibs"] = g["vIBS"].replace(".", ",")
            if obj.get("erros"):
                linha["erro"] = "; ".join(f"{e['code']}: {e['detail']}" for e in obj["erros"])
            saida.append(linha)
        ok = sum(1 for o in resposta["objetos"] if o["estadoItem"] == "CALCULADO")
        print(f"Nota {nota}: {ok}/{len(itens)} itens calculados")

    destino = RAIZ / "saida" / f"{entrada.stem}_calculado.csv"
    destino.parent.mkdir(exist_ok=True)
    with destino.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(saida[0]), delimiter=";")
        w.writeheader()
        w.writerows(saida)
    print(f"\nPlanilha com resultados: {destino}")


if __name__ == "__main__":
    main()
