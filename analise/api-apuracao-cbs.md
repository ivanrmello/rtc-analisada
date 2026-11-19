# API da Apuração Assistida da CBS (família A)

> Fontes: F1 = https://docs.receitafederal.gov.br/apuracao-cbs/ (cópia em `fontes/docs-apuracao-cbs/`, acessada em 19/11/2026) e F2 = manual "Receita Integra – Documentação Técnica" v1.4, de 17/07/2026 (cópia em `fontes/receita-integra/`).
> Citação: `F1/debito §4.5` = página `debito.html`, seção 4.5.

## 1. O que é

Conjunto de APIs **na nuvem** da Receita Federal que entrega, para um CNPJ, o que a Receita já apurou de CBS a partir dos documentos fiscais eletrônicos (NF-e, NFC-e, CT-e, NFS-e e outros):

- débitos;
- créditos;
- pagamentos e recolhimentos;
- geração de DARF.

Usa **dados reais do contribuinte**, exige credencial e conta pelas cotas.

## 2. Mapa de endpoints

URL base: `https://api.receitafederal.gov.br/apuracao-cbs/v2` (ambiente de produção; nenhuma fonte cita um ambiente de testes: `[GAP NA DOCUMENTAÇÃO]`).

| # | Método | Caminho | Modo | Para que serve | Fonte |
|---|---|---|---|---|---|
| 0 | POST | `https://api.receitafederal.gov.br/token` | síncrono | Trocar `client_id` + `client_secret` por um token | F2 "Ambientes", diagrama |
| 1 | POST | `/debitos/{cnpj8}` | assíncrono | Abrir pedido de **débitos** de CBS | F1/debito §4 |
| 2 | POST | `/creditos/{cnpj8}` | assíncrono | Abrir pedido de **créditos** de CBS | F1/credito §4 |
| 3 | POST | `/pagamentos/{cnpj8}` | assíncrono | Abrir pedido de **pagamentos** que extinguem débitos do contribuinte (PCONT, pagos por ele, e RAD, recolhidos pelos adquirentes) | F1/pagamentos §1, §4 |
| 4 | POST | `/recolhimentos/{cnpj8}` | assíncrono | Abrir pedido dos **recolhimentos feitos como adquirente** (RAD) | F1/recolhimentos §1, §4 |
| 5 | GET | `/situacao/{tiqueteSolicitacao}` | síncrono | Ver se o pedido terminou | F1/situacao-solicitacao §4 |
| 6 | GET | `/download/{tiqueteSolicitacao}` | síncrono | Pegar o link temporário (`urlAssinada`) do arquivo | F1/download §4 |
| 7 | GET | `{urlAssinada}` | — | Baixar o arquivo JSON, **sem** token e sem cabeçalhos | F1/guiaapiassincrona §6, F1/faq 7 |
| 8 | POST | `/rad/{cnpj}` | síncrono | **Gerar DARF** de recolhimento como adquirente, um por DF-e | F1/gerar-darf-ad §4 |
| 9 | POST | `/pcont/{cnpj}` | síncrono | **Gerar DARF** de pagamento como contribuinte, por período de apuração | F1/gerar-darf-contrib §4 |

A página `download.html` **não aparece no índice** da F1; só é alcançada por links dentro do guia e da FAQ. `[GAP NA DOCUMENTAÇÃO]`

## 3. Autenticação (F2)

- **Padrão:** OAuth 2.0 *Client Credentials* (RFC 6749), com Bearer token (RFC 6750) sobre HTTPS.
- **Credencial:** gerada pelo serviço "Gerar Credencial de Acesso para API", nos portais https://servicos.receitafederal.gov.br e https://consumo.tributos.gov.br. Exige login gov.br. Sem e-CNPJ, a pessoa precisa ser representante ou procuradora da pessoa jurídica.
- **O que se recebe:** `client_id` e `client_secret`, uma credencial por empresa.
- **Token:** dura **1 hora**, com limite de **2 tokens por hora**. O manual manda guardar o token em cache e reutilizá-lo.
- **Pedido do token:** POST em `/token` com `client_id`, `client_secret` e `grant_type=client_credentials` (diagrama na pág. 3 do manual).
  - `[GAP NA DOCUMENTAÇÃO]` O manual não diz se os campos vão como `application/x-www-form-urlencoded` (padrão da RFC 6749 §4.4) ou via HTTP Basic, nem mostra o JSON de resposta completo (só `access_token`).
  - Por isso os cookbooks tentam primeiro o envio em formulário, conforme a RFC.
- **Uso:** cabeçalho `Authorization: Bearer <access_token>` em todas as chamadas.
- **Escopo da credencial:** F1/guiaapiassincrona §3 exige "credenciais válidas para o estabelecimento **matriz**".

## 4. Fluxo assíncrono (endpoints 1 a 4)

```
POST /debitos/12345678  {"urlRetorno": ""}
  → 201 {"tiqueteSolicitacao": "...", "tEASegundos": 120}
GET /situacao/{tiquete}   (repetir até CONCLUIDA, ERRO ou EXPIRADA)
  → 200 {"situacao": "CONCLUIDA"}
GET /download/{tiquete}
  → 200 {"urlAssinada": "https://...", "urlAssinadaExpiraEm": "..."}
GET {urlAssinada}  (sem token)
  → arquivo JSON (UTF-8)
```

- **Corpo da abertura:** `{"urlRetorno": ""}`. Sem webhook, o campo vai como string vazia (F1/guiaapiassincrona §3, §4; F1/faq 2).
  - Com webhook, a Receita faz um `HEAD` na URL e rejeita o pedido se ela não responder.
  - O webhook recebe POST JSON com `tiqueteSolicitacao` e `situacao`, ou `codigoErro` e `mensagemErro`.
  - Não há assinatura nem autenticação de origem (F1/faq 3). Recomenda-se aceitar só o IP de produção `189.9.61.23/32` (F1/guiaapiassincrona §5.2).
- **`tEASegundos`:** tempo estimado de processamento; `-1` significa sem estimativa (F1/debito §4.5).
- **Situações possíveis:** `PENDENTE`, `EM_PROCESSAMENTO`, `CONCLUIDA`, `ERRO`, `EXPIRADA`. `ERRO` e `EXPIRADA` trazem `codigoErro` e `mensagemErro` (F1/situacao-solicitacao §4.4).
- **Prazos:**
  - processamento: até **240 min**; passou disso, o pedido vira erro/expirada (F1/guiaapiassincrona §5);
  - arquivo disponível por **48 h** (F1/guiaapiassincrona §7).

## 5. Armadilhas operacionais

| Armadilha | Detalhe | Fonte |
|---|---|---|
| **Cota diária** | 4 aberturas **por API, por dia, por credencial**; a cota zera à meia-noite. Situação e download não entram na cota. | F1/faq 12 |
| **Janela de dados incremental** | Cada pedido traz só **o que mudou desde o último pedido concluído**, limitado aos últimos **8 dias**. Sem pedido concluído nos últimos 3 meses, começa no 1º dia do mês corrente. **Quem não consulta com frequência perde movimentação** (não volta mais que 8 dias). | F1/faq 13, F1/debito §3 |
| **Consequência prática** | O arquivo não é um extrato completo, é um **diff**. Para ter uma visão consolidada é preciso **guardar e somar** os arquivos, que é o motivo do cookbook de histórico local. | dedução das regras acima |
| **CNPJ de 8 dígitos** | Débitos, créditos, pagamentos e recolhimentos usam o CNPJ **base** (8 dígitos). | F1/debito §4.1 |
| **CNPJ nas APIs de DARF** | Tabela diz `String (14)`, mas o exemplo de `/rad` usa `12345678` (8 dígitos) e o de `/pcont` usa 14. `[INCONSISTÊNCIA NA DOC]` | F1/gerar-darf-ad §4.1 e §4.4; F1/gerar-darf-contrib §4.4 |
| **Cabeçalho Authorization** | A tabela de headers de créditos, pagamentos e recolhimentos lista só `Content-Type`, mas os exemplos `curl` mandam `Authorization`. Débitos lista `Authorization`. `[INCONSISTÊNCIA NA DOC]`; seguir os exemplos e mandar os dois. | F1/credito §4.2 vs §4.4 |
| **Zeros omitidos** | Campos de valor iguais a zero **não aparecem** no JSON, exceto `apurado`/`saldoDevedor` (débitos) e `apurado`/`saldoCredor` (créditos). O código deve usar 0 quando o campo faltar. | F1/debito §5, F1/credito §5 |
| **`urlAssinada` é segredo** | Quem tiver o link baixa o arquivo por 48 h. Não registrar em log. | F1/guiaapiassincrona §5.1 |
| **Gerar DARF tem efeito real** | Os endpoints `/rad` e `/pcont` emitem documento de arrecadação com PIX e código de barras. | F1/gerar-darf-* §1 |
| **Erros de token** | Respostas 400, 401, 403, 404, 429 e 500 vêm do API Gateway ou do backend. Um 429 significa limite excedido. | F2 "Tabela de Erros" |

## 6. Erros documentados

| HTTP | `codigoErro` | Quando | Fonte |
|---|---|---|---|
| 400 | `REQUISICAO_INVALIDA` | corpo inválido (por exemplo, sem `urlRetorno`) | F1/debito §4.5 |
| 401 | `NAO_AUTORIZADO` | "consumidor não autorizado para este NI": a credencial não representa esse CNPJ, ou o token é inválido | F1/debito §4.5, F1/download §4.4 |
| 403 | — | token válido mas sem escopo ou permissão | F2 |
| 404 | `ARQUIVO_INDISPONIVEL` | download pedido antes de concluir, ou depois de expirar | F1/download §4.4 |
| 429 | — | limite de requisições excedido | F2 |
| 500 | `ERRO_INTERNO` | erro do lado da Receita | F1/* |
| 200 | `EXPIRADA` (em `situacao`) | passou de 240 min | F1/situacao-solicitacao §4.5 |

Nos DARFs o erro vem em `cdRetorno`:

- `DFE_NAO_ENCONTRADO`
- `VALOR_PARCIAL_SUPERIOR_DFE`
- `CNPJ_NAO_ADQUIRENTE`
- `DADOS_DE_ENTRADA_INVALIDOS` (acompanhado de `dadosInvalidos[]`)

Fonte: F1/gerar-darf-ad §4.5.

A tabela de `cdRetorno` de `/pcont` é cópia da de `/rad`: cita "DF-e" e "adquirente", o que não faz sentido para pagamento por período. `[INCONSISTÊNCIA NA DOC]`

## 7. Estrutura dos arquivos de retorno

Os JSON Schemas oficiais (Draft 2020-12, v1.0.0) estão em `fontes/docs-apuracao-cbs/schemas/`.

- **Débitos:** `apuracao[].pa` → `debitos[]` com:
  - `origem`: código; 0 = NORMAL, 20 a 55 = devoluções, cancelamentos, perecimento e nota de crédito;
  - `documento`: modelo; 55 NF-e, 65 NFC-e, 57 CT-e, 91 NFS-e etc.;
  - `chave`, `emissao`, `registro`, `atualizacao`;
  - `cbs{excedente, apurado, inexigivel, suspenso, pgtoAntecipado, extinto, saldoDevedor}`.
  - Leitura: `saldoDevedor` é o que ainda é cobrável (F1/debito §5).
- **Créditos:** a mesma cabeça, mais `cbs{apurado, apropriacao{inapropriavel, suspenso, prescrito, aApropriar, apropriado, utilizacao{inutilizavel, utilizado, restabelecido, naoUtilizado{saldoCredor, pedidoRessarcimento}}}}`.
  - Leitura em funil: apurado → apropriado → utilizado → saldo credor (F1/credito §5).
- **Pagamentos:** `apuracao[].dataArrecadacao` → `pagamentos[]` com:
  - `numeroDARF`;
  - `tipo` (1 = RAD, 2 = PCONT);
  - `niAdquirente` ou `niContribuinte`;
  - `composicao[]{sequencial, pa, vencimento, chaveDFE?, principal, multa, juros, total}`.
- **Recolhimentos:** igual a pagamentos, mas sempre `tipo` 1 e `composicao[].niFornecedor`.
- **DARF:**
  - `cdRetorno`;
  - `darf{chavePIX, codigoBarras, linkDarfPDF}`;
  - `informacoesPagamento{dataMaximaPagamento, valorDarfPrincipal, [valorDarfMulta, valorDarfJuros], valorDarfTotal}` (multa e juros só no `/pcont`).

## 8. Outros pontos sem documentação

`[GAP NA DOCUMENTAÇÃO]` em todos:

- Não há ambiente de homologação ou sandbox. Todo teste usa dados reais e consome cota.
- Não há escopos OAuth documentados, nem a lista de quais APIs uma credencial acessa.
- Nada sobre filiais: a consulta é sempre pela matriz, com CNPJ base?
- Nada sobre o que acontece se dois sistemas (por exemplo, o ERP e o escritório) consultarem com a mesma credencial. Pela regra incremental, **um "rouba" a janela do outro**: o segundo só recebe o que mudou depois da consulta do primeiro.
- Os DARFs não têm idempotência documentada: chamar duas vezes gera dois DARFs?
- O manual da F2 cita o portal com acento ("serviços.receitafederal.gov.br"). O domínio real é `servicos.receitafederal.gov.br`.
