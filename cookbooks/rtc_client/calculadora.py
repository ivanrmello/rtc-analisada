"""Cliente das Calculadoras RTC (família B): nenhum token, nenhuma cota, só dados que você digita.

Funciona com duas instalações, escolhidas por CALCULADORA_URL no .env:

  1. Piloto público da Receita (nada para instalar):
     https://piloto-cbs.tributos.gov.br/servico/calculadora-consumo/api/calculadora
     (URL que aparece no código do repositório: calculadora-rtc-simples-nacional,
      application-offline.yml:129; Swagger em .../api/swagger-ui.html)
  2. Instalação no seu computador (repositório calculadora-rtc-regime-regular):
     http://localhost:8080/api/calculadora

⚠️ O piloto é um ambiente de testes público. Use dados fictícios, nunca dados de clientes.
"""

from __future__ import annotations

import os
from pathlib import Path

import requests
from dotenv import load_dotenv

RAIZ = Path(__file__).resolve().parent.parent
load_dotenv(RAIZ / ".env")

URL_PILOTO = "https://piloto-cbs.tributos.gov.br/servico/calculadora-consumo/api/calculadora"
URL_LOCAL = "http://localhost:8080/api/calculadora"


class ErroCalculadora(Exception):
    pass


def url_base() -> str:
    return os.getenv("CALCULADORA_URL", URL_PILOTO).rstrip("/")


def _tratar(resp: requests.Response) -> dict | list:
    if resp.ok:
        return resp.json()
    # A calculadora devolve erros no padrão "ProblemDetail" (title, detail, errors[]).
    try:
        corpo = resp.json()
    except ValueError:
        raise ErroCalculadora(f"HTTP {resp.status_code}: {resp.text[:300]}")
    linhas = [f"HTTP {resp.status_code} - {corpo.get('title', '')}: {corpo.get('detail', '')}"]
    for e in corpo.get("errors", []) or []:
        linhas.append(f"  • {e.get('code', '')} {e.get('pointer', '')}: {e.get('detail') or e.get('title')}")
    raise ErroCalculadora("\n".join(linhas))


def get(caminho: str, **params) -> dict | list:
    try:
        resp = requests.get(f"{url_base()}{caminho}", params=params, timeout=60)
    except requests.ConnectionError:
        raise ErroCalculadora(
            f"Não consegui falar com {url_base()}. Se for a instalação local, ela está ligada?"
        ) from None
    return _tratar(resp)


def post(caminho: str, corpo: dict, **params) -> dict | list:
    try:
        resp = requests.post(f"{url_base()}{caminho}", json=corpo, params=params, timeout=120)
    except requests.ConnectionError:
        raise ErroCalculadora(
            f"Não consegui falar com {url_base()}. Se for a instalação local, ela está ligada?"
        ) from None
    return _tratar(resp)


# Atalhos com nomes em português -------------------------------------------

def calcular_regime_geral(operacao: dict) -> dict:
    """POST /regime-geral: a operação inteira falha no primeiro erro."""
    return post("/regime-geral", operacao)


def calcular_com_observabilidade(operacao: dict) -> dict:
    """POST /observabilidade/regime-geral: erros por item, sem parar os demais."""
    return post("/observabilidade/regime-geral", operacao)


def versao() -> dict:
    return get("/dados-abertos/versao")


def classificacao(cclasstrib: str, data: str) -> dict:
    """O que um cClassTrib significa, na data informada (AAAA-MM-DD)."""
    return get(f"/dados-abertos/classificacoes-tributarias/cbs-ibs/class-trib/{cclasstrib}", data=data)
