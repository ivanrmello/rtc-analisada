"""Receita 03 - Quanto crédito de CBS meu cliente tem de verdade?

O crédito passa por um funil (F1/credito §5):
  apurado -> apropriado (pode ser usado) -> utilizado (já abateu débito) -> saldo credor (sobra)
Ao longo do caminho, parte pode ficar "a apropriar", "suspensa", "prescrita", "inapropriável"
ou ir para "pedido de ressarcimento".

Rodar:  python receitas/03-funil-de-creditos/creditos.py
"""

import os
import sys
from decimal import Decimal
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))

from rtc_client import apuracao, planilha  # noqa: E402

ETAPAS = [
    ("apurado", "Crédito apurado (tudo que as notas de compra geraram)"),
    ("a_apropriar", "  ainda a apropriar (não liberado para uso)"),
    ("suspenso", "  suspenso (exigibilidade suspensa pelo cClassTrib)"),
    ("prescrito", "  prescrito"),
    ("inapropriavel", "  inapropriável (evento posterior impediu)"),
    ("apropriado", "Crédito apropriado (liberado para uso)"),
    ("utilizado", "  já utilizado para abater débitos"),
    ("pedido_ressarcimento", "  em pedido de ressarcimento"),
    ("saldo_credor", "Saldo credor disponível"),
]


def main() -> None:
    cnpj = os.getenv("CNPJ", "12345678")
    if not apuracao.modo_demo():
        print("⚠️  EFEITO REAL: isto usa 1 dos 4 pedidos de CRÉDITOS que a credencial tem por dia.")
        if input("Continuar? (s/n) ").strip().lower() != "s":
            return
    try:
        arquivo = apuracao.consultar("creditos", cnpj, pasta_saida=RAIZ / "saida" / "brutos")
    except apuracao.ErroReceita as erro:
        print(f"\n❌ {erro}")
        sys.exit(1)

    linhas = planilha.linhas_creditos(arquivo)
    if not linhas:
        print("Nenhum crédito novo ou alterado na janela consultada.")
        return

    periodos = sorted({l["periodo"] for l in linhas})
    for periodo in periodos:
        do_periodo = [l for l in linhas if l["periodo"] == periodo]
        print(f"\n=== Período {periodo} ({len(do_periodo)} documentos) ===")
        for campo, rotulo in ETAPAS:
            total = sum((l[campo] for l in do_periodo), Decimal("0"))
            print(f"{rotulo:<55}{planilha.brl(total):>16}")

    destino = RAIZ / "saida" / "creditos.csv"
    planilha.salvar_csv(linhas, destino)
    print(f"\nPlanilha por documento: {destino}")


if __name__ == "__main__":
    main()
