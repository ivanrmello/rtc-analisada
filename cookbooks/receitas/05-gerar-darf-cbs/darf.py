"""Receita 05 - Gerar o DARF de CBS do período (PCONT), com dupla confirmação.

Fonte: F1/gerar-darf-contrib (versão de 11/12/2026).
Para recolher a CBS de notas de compra como adquirente (RAD), use a receita 09.

Como funciona desde 11/12/2026: a API é ASSÍNCRONA, como as consultas.
Abre o pedido -> recebe um tíquete -> espera concluir -> baixa o resultado com o DARF.
Usa o CNPJ base (8 dígitos) e NÃO gasta a cota de 4 pedidos por dia.

⚠️ EFEITO REAL: em modo real, isto EMITE um documento de arrecadação na Receita
   (com PIX e código de barras). Não paga nada sozinho, mas cria um DARF real.
   A documentação não informa se pedir duas vezes gera dois DARFs [GAP NA DOCUMENTAÇÃO].
   Para testar, use RTC_AMBIENTE=restrita (produção restrita) no .env.

Rodar:  python receitas/05-gerar-darf-cbs/darf.py 08/2026
        python receitas/05-gerar-darf-cbs/darf.py 08/2026 1500,75   (pagamento parcial)
"""

import os
import re
import sys
from decimal import Decimal
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))

from rtc_client import apuracao, planilha  # noqa: E402


def numero(texto: str) -> float:
    return float(texto.replace(".", "").replace(",", ".")) if "," in texto else float(texto)


def main() -> None:
    args = sys.argv[1:]
    if not args or not re.fullmatch(r"\d{2}/\d{4}", args[0]):
        print(__doc__)
        sys.exit(2)
    cnpj = os.getenv("CNPJ", "")
    if not cnpj:
        print("Preencha o CNPJ no .env.")
        sys.exit(2)

    pa = args[0]
    parcial = numero(args[1]) if len(args) > 1 else None
    tipo = f"PARCIAL de {planilha.brl(Decimal(str(parcial)))}" if parcial else "TOTAL"
    print(f"PCONT | CNPJ base {apuracao.cnpj_base(cnpj)} | período {pa} | {tipo}")
    if not apuracao.modo_demo():
        print(f"⚠️  EFEITO REAL ({apuracao.ambiente()}): um DARF de pagamento da CBS será emitido.")
        if input(f"Digite o período ({pa}) para confirmar: ").strip() != pa:
            print("Cancelado.")
            return

    try:
        r = apuracao.gerar_darf_pcont(cnpj, pa, parcial, RAIZ / "saida" / "darf")
    except (apuracao.ErroReceita, ValueError) as erro:
        print(f"❌ {erro}")
        sys.exit(1)

    codigo = r.get("cdRetorno")
    print(f"\n{codigo}")
    if codigo != "DARF_GERADO":
        print(r.get("mensagem", ""))
        sys.exit(1)
    info, darf = r["informacoesPagamento"], r["darf"]
    print(f"Pagar até:  {info['dataMaximaPagamento']}")
    for campo, rotulo in [("valorDarfPrincipal", "Principal"), ("valorDarfMulta", "Multa"),
                          ("valorDarfJuros", "Juros"), ("valorDarfTotal", "TOTAL")]:
        if campo in info:
            print(f"{rotulo:<11} {planilha.brl(Decimal(str(info[campo])))}")
    print(f"PDF do DARF: {darf['linkDarfPDF']}")
    print(f"Código de barras: {darf['codigoBarras']}")


if __name__ == "__main__":
    main()
