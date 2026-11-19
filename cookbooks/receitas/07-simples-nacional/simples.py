"""Receita 07 - Simular CBS/IBS de uma nota de cliente do Simples Nacional.

Usa a calculadora do Simples Nacional INSTALADA NO SEU COMPUTADOR
(repositório calculadora-rtc-simples-nacional; porta 8082). Não há piloto público
documentado para ela. Veja guia/02-instalar-calculadoras-no-computador.md.

O que você precisa saber antes (análise em analise/repo-simples-nacional.md):
  • Ela NÃO calcula a alíquota efetiva do Simples (nem RBT12, faixa ou Fator R).
    Você informa pIBSSN e pCBSSN em pontos percentuais (ex.: "1.25" = 1,25 %).
  • Só calcula datas a partir de 2027-01-01.
  • Todos os valores vão e voltam como TEXTO ("950.00"), não como número.
  • Responde HTTP 200 mesmo quando algum item tem erro: olhe o estadoItem de cada item.

Status: escrita a partir do código e dos testes oficiais. Não foi executada contra
uma instalação real durante esta análise.

Rodar:  python receitas/07-simples-nacional/simples.py
"""

import json
import os
import sys
from pathlib import Path

import requests
from dotenv import load_dotenv

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))

import rtc_client  # noqa: E402,F401  (acentos no terminal do Windows)

load_dotenv(RAIZ / ".env")
URL = os.getenv("SIMPLES_URL", "http://localhost:8082/api/calculadora")

# Exemplo copiado do teste oficial SimplesNacionalControllerTest.java:45-63
OPERACAO = {
    "id": "507f1f77bcf86cd799439011",
    "versao": "2.0.0",
    "data": "2027-03-15",
    "tpDoc": "55",
    "CRT": "1",
    "itens": [{
        "numero": 1,
        "cAtivSN": "01",
        "cClassTrib": "000001",
        "baseCalculo": "950.00",
        "valorImpostoSeletivo": "50.00",
        "pIBSSN": "1.25",
        "pCBSSN": "2.75",
    }],
}


def main() -> None:
    try:
        r = requests.post(f"{URL}/observabilidade/simples-nacional", json=OPERACAO, timeout=60)
    except requests.ConnectionError:
        print(f"❌ Não achei a calculadora do Simples em {URL}. Ela está ligada? (porta 8082)")
        sys.exit(1)

    if r.status_code == 422:
        # Erro da operação inteira (códigos VSN-011 a VSN-026)
        for e in r.json().get("errors", []):
            print(f"❌ {e['code']} em {e['pointer']}: {e['detail']}")
        sys.exit(1)
    r.raise_for_status()
    resposta = r.json()

    for obj in resposta["objetos"]:
        print(f"Item {obj['nObj']}: {obj['estadoItem']}")
        if obj.get("tribCalc"):
            t = obj["tribCalc"]
            print(f"  Receita bruta do item: R$ {t['vRBSNitem']} ({t['tpRBSNDescricao']})")
            print(f"  CBS {t.get('pCBSSN')}% = R$ {t.get('vCBSSN')}  | pendente/suspenso R$ {t.get('vCBSPendSusp')}")
            if "vIBSSN" in t:  # no CRT=2 o IBS não aparece
                print(f"  IBS {t.get('pIBSSN')}% = R$ {t.get('vIBSSN')}  | pendente/suspenso R$ {t.get('vIBSPendSusp')}")
            print(f"  Total do item (IBS + CBS + IS): R$ {t['totalItem']}")
        for e in obj.get("erros", []):
            # O link em e["type"] não abre direto (sem porta); o endpoint /erros explica o código.
            print(f"  ⚠️ {e['code']}: {e['detail']}")
    print("\nResposta completa:")
    print(json.dumps(resposta.get("total", {}), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
