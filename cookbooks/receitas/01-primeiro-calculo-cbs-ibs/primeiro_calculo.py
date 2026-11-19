"""Receita 01 - Meu primeiro cálculo de CBS e IBS (risco zero).

Manda UMA nota fictícia para a Calculadora RTC e mostra o resultado em português,
incluindo a "memória de cálculo" que a própria calculadora escreve.

Sem token, sem cota, sem dado real. Por padrão usa o piloto público da Receita;
para usar a instalação local, mude CALCULADORA_URL no .env.

Rodar:  python receitas/01-primeiro-calculo-cbs-ibs/primeiro_calculo.py
        python receitas/01-primeiro-calculo-cbs-ibs/primeiro_calculo.py minha_nota.json
"""

import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))

from rtc_client import calculadora  # noqa: E402


def main() -> None:
    arquivo = Path(sys.argv[1]) if len(sys.argv) > 1 else RAIZ / "exemplos" / "calculadora" / "primeiro-calculo.json"
    operacao = json.loads(arquivo.read_text(encoding="utf-8"))

    print(f"Calculadora: {calculadora.url_base()}")
    print(f"Nota: {arquivo.name} | data do fato gerador: {operacao['dhFatoGerador']} | itens: {len(operacao['itens'])}\n")

    try:
        resultado = calculadora.calcular_regime_geral(operacao)
    except calculadora.ErroCalculadora as erro:
        print(f"❌ A calculadora recusou a nota:\n{erro}")
        sys.exit(1)

    for objeto in resultado["objetos"]:
        g = objeto["tribCalc"]["IBSCBS"]["gIBSCBS"]
        print(f"Item {objeto['nObj']}  (base de cálculo R$ {g['vBC']})")
        print(f"  CBS  ........ {g['gCBS']['pCBS']:>6}%  =  R$ {g['gCBS']['vCBS']}")
        print(f"  IBS estadual  {g['gIBSUF']['pIBSUF']:>6}%  =  R$ {g['gIBSUF']['vIBSUF']}")
        print(f"  IBS municipal {g['gIBSMun']['pIBSMun']:>6}%  =  R$ {g['gIBSMun']['vIBSMun']}")
        memoria = objeto["tribCalc"]["IBSCBS"].get("memoriaCalculo", {})
        if memoria.get("cbs"):
            print(f"  Por quê? {memoria['cbs']}")
        print()

    tot = resultado["total"]["tribCalc"]["IBSCBSTot"]
    print(f"TOTAL da nota: CBS R$ {tot['gCBS']['vCBS']} | IBS R$ {tot['gIBS']['vIBS']}")

    destino = RAIZ / "saida" / f"resultado_{arquivo.stem}.json"
    destino.parent.mkdir(exist_ok=True)
    destino.write_text(json.dumps(resultado, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nResposta completa guardada em {destino}")


if __name__ == "__main__":
    main()
