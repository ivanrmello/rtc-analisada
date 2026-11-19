"""Receita 05 - Gerar o DARF de CBS do período (PCONT), com dupla confirmação.

⚠️ EFEITO REAL: em modo real, isto EMITE um documento de arrecadação na Receita
   (com PIX e código de barras). Não paga nada sozinho, mas cria um DARF real.
   A documentação não informa se chamar duas vezes gera dois DARFs [GAP NA DOCUMENTAÇÃO].

Fonte: F1/gerar-darf-contrib (POST /apuracao-cbs/v2/pcont/{cnpj de 14 dígitos}).

Rodar:  python receitas/05-gerar-darf-cbs/darf.py 08/2026
        python receitas/05-gerar-darf-cbs/darf.py 08/2026 1500.75   (pagamento parcial)
"""

import os
import re
import sys
from decimal import Decimal
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))

from rtc_client import apuracao, planilha  # noqa: E402

EXPLICA_RETORNO = {  # F1/gerar-darf-contrib §4.5
    "DARF_GERADO": "DARF gerado com sucesso.",
    "DFE_NAO_ENCONTRADO": "Nada encontrado para esse CNPJ/período.",
    "VALOR_PARCIAL_SUPERIOR_DFE": "O valor parcial é maior que o devido.",
    "DADOS_DE_ENTRADA_INVALIDOS": "Algum dado foi preenchido errado.",
}


def main() -> None:
    if len(sys.argv) < 2 or not re.fullmatch(r"\d{2}/\d{4}", sys.argv[1]):
        print("Uso: python darf.py MM/AAAA [valor_parcial]")
        sys.exit(2)
    pa = sys.argv[1]
    parcial = float(sys.argv[2].replace(",", ".")) if len(sys.argv) > 2 else None
    cnpj14 = "".join(c for c in os.getenv("CNPJ", "") if c.isdigit())
    if len(cnpj14) != 14:
        print("Para DARF a documentação pede o CNPJ completo (14 dígitos) no .env.")
        sys.exit(2)

    tipo = f"PARCIAL de {planilha.brl(Decimal(str(parcial)))}" if parcial else "TOTAL"
    print(f"Empresa: {cnpj14} | período: {pa} | pagamento: {tipo}")
    if not apuracao.modo_demo():
        print("⚠️  EFEITO REAL: um DARF de verdade será emitido na Receita.")
        if input(f"Digite o período ({pa}) para confirmar: ").strip() != pa:
            print("Cancelado.")
            return

    try:
        r = apuracao.gerar_darf_pcont(cnpj14, pa, parcial)
    except apuracao.ErroReceita as erro:
        print(f"❌ {erro}")
        sys.exit(1)

    print(f"\n{r.get('cdRetorno')}: {EXPLICA_RETORNO.get(r.get('cdRetorno'), r.get('mensagem', ''))}")
    if r.get("dadosInvalidos"):
        print("Campos com problema:", ", ".join(r["dadosInvalidos"]))
    if r.get("cdRetorno") == "DARF_GERADO":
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
