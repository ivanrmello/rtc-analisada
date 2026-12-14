# Fontes de verdade

Cópias das fontes oficiais usadas na análise, **acessadas em 19/11/2026**. Elas mudam com frequência: confira a data antes de confiar.

| Pasta | Origem | O que tem |
|---|---|---|
| `docs-apuracao-cbs/` | https://docs.receitafederal.gov.br/apuracao-cbs/ | As 9 páginas do índice, mais `download.html` (não listada no índice) em `.html` original e `.txt` extraído; `schemas/` com os 6 JSON Schemas oficiais dos retornos. **Atualizada em 11/12/2026** (produção restrita, DARF assíncrono e novas tabelas de domínio) |
| `receita-integra/` | https://arquivos.receitafederal.gov.br → Documentos > Técnicos > Receita Integra | Manual "Receita Integra – Documentação Técnica – Prod – v1.4" (17/07/2026), o texto extraído e o diagrama do fluxo de token |
| `piloto-calculadora/` | https://piloto-cbs.tributos.gov.br/servico/calculadora-consumo/api/api-docs | Especificação OpenAPI 3.1 do piloto público da calculadora (versão 1.7.1, banco V0073) |
| `github/` (não versionada) | https://github.com/ReceitaFederal | Clones dos 3 repositórios. Rode `.\fontes\baixar-fontes.ps1` |

## Versões analisadas dos repositórios

| Repositório | Commit | Data |
|---|---|---|
| `calculadora-rtc-regime-regular` | `150cccb` | 22/10/2026 |
| `calculadora-rtc-simples-nacional` | `c5b0f01` | 27/10/2026 (release 0.0.6) |
| `calculadora-rtc-gerador-danfse` | `8d79e6b` | 22/10/2026 (release 1.0.0) |

Em 19/11/2026 a organização `ReceitaFederal` no GitHub tinha **apenas estes 3 repositórios públicos**.
