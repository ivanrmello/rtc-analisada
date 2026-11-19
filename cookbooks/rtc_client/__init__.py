"""Funções compartilhadas pelas receitas do cookbook.

- apuracao:    API da Apuração Assistida da CBS (nuvem da Receita, família A)
- calculadora: Calculadora RTC rodando no seu computador (família B)
- planilha:    utilidades para transformar o JSON em linhas de planilha (CSV)
"""

import sys

# No Windows, o terminal às vezes não mostra acentos e emojis; isto evita o erro UnicodeEncodeError.
for _fluxo in (sys.stdout, sys.stderr):
    try:
        _fluxo.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass
