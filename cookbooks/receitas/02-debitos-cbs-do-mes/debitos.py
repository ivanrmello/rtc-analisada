"""Receita 02 - Quanto de CBS meu cliente está devendo?

Busca os débitos de CBS na Apuração Assistida, mostra o resumo por período
e grava uma planilha (CSV) com uma linha por documento fiscal.

Rodar:  python receitas/02-debitos-cbs-do-mes/debitos.py
"""

import os
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))

from rtc_client import apuracao, planilha  # noqa: E402


def main() -> None:
    cnpj = os.getenv("CNPJ", "12345678")
    if not apuracao.modo_demo():
        print("⚠️  EFEITO REAL: isto usa 1 dos 4 pedidos de DÉBITOS que a credencial tem por dia.")
        if input("Continuar? (s/n) ").strip().lower() != "s":
            return

    try:
        arquivo = apuracao.consultar("debitos", cnpj, pasta_saida=RAIZ / "saida" / "brutos")
    except apuracao.ErroReceita as erro:
        print(f"\n❌ {erro}")
        sys.exit(1)

    linhas = planilha.linhas_debitos(arquivo)
    print(f"\nArquivo gerado pela Receita em {arquivo['geradoEm']} | documentos: {len(linhas)}")
    if not linhas:
        print("Nenhum débito novo ou alterado desde a última consulta (janela de até 8 dias).")
        return

    print(f"\n{'Período':<10}{'Apurado':>18}{'Saldo devedor':>18}")
    apurado = planilha.somar(linhas, "apurado")
    saldo = planilha.somar(linhas, "saldo_devedor")
    for periodo in apurado:
        print(f"{periodo:<10}{planilha.brl(apurado[periodo]):>18}{planilha.brl(saldo[periodo]):>18}")

    destino = RAIZ / "saida" / "debitos.csv"
    planilha.salvar_csv(linhas, destino)
    print(f"\nPlanilha: {destino}")
    print("Lembrete: este arquivo traz só o que MUDOU desde a última consulta. "
          "Para ter o retrato completo, use a receita 04.")


if __name__ == "__main__":
    main()
