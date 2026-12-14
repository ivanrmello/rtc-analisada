# API da Apuração Assistida da CBS (família A)

> Fontes: F1 = https://docs.receitafederal.gov.br/apuracao-cbs/ (cópia em `fontes/docs-apuracao-cbs/`, acessada em 19/11/2026 e **atualizada em 11/12/2026**) e F2 = manual "Receita Integra – Documentação Técnica" v1.4, de 17/07/2026 (cópia em `fontes/receita-integra/`).
> Citação: `F1/debito §4.5` = página `debito.html`, seção 4.5.

> **O que mudou em 11/12/2026** (notícia da Receita "Liberadas novas APIs para Apuração de CBS" e versões 1.2 a 1.5 das páginas):
> - nova **produção restrita** (ambiente de testes) em `https://api.receitafederal.gov.br/prr-apuracao-cbs/v2`;
> - as APIs de **DARF** (`/pcont` e `/rad`) passaram a ser **assíncronas**, usam o **CNPJ base de 8 dígitos** e **não contam** na cota de 4 por dia;
> - o corpo do `/rad` mudou para listas (`chaveDFE[]` de 1 a 99 chaves e `valorDarfParcial[]`), com soma mínima de R$ 10,00;
> - o webhook (`urlRetorno`) passou a aceitar só HTTPS;
> - as tabelas de origem e de tipo de documento foram para a seção 5.1 de débitos e créditos, com códigos novos e o código de origem 55 com outro significado.

## 1. O que é

Conjunto de APIs **na nuvem** da Receita Federal que entrega, para um CNPJ, o que a Receita já apurou de CBS a partir dos documentos fiscais eletrônicos (NF-e, NFC-e, CT-e, NFS-e e outros):

- débitos;
- créditos;
- pagamentos e recolhimentos;
- geração de DARF.

Usa **dados reais do contribuinte**, exige credencial e conta pelas cotas.

## 2. Mapa de endpoints

URLs base (F1, seção 4 de cada página):

- **Produção:** `https://api.receitafederal.gov.br/apuracao-cbs/v2`
- **Produção restrita** (testes, desde 11/12/2026): `https://api.receitafederal.gov.br/prr-apuracao-cbs/v2`
  - `[GAP NA DOCUMENTAÇÃO]` Não diz se usa a mesma credencial e o mesmo `/token` da produção, nem se os dados são reais ou fictícios.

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
| 8 | POST | `/rad/{cnpj8}` | assíncrono (desde 11/12/2026) | **Gerar DARF** de recolhimento como adquirente, para 1 a 99 DF-e | F1/gerar-darf-ad §4 |
| 9 | POST | `/pcont/{cnpj8}` | assíncrono (desde 11/12/2026) | **Gerar DARF** de pagamento como contribuinte, por período de apuração | F1/gerar-darf-contrib §4 |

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

## 4. Fluxo assíncrono (endpoints 1 a 4, 8 e 9)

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

- **Corpo da abertura:** `{"urlRetorno": ""}`. Sem webhook, o campo vai como string vazia (F1/guiaapiassincrona §3, §4; F1/faq 2). Nos DARFs, o corpo leva também os campos do DARF (seção 7).
  - Com webhook, a URL precisa ser **HTTPS** (F1/debito v1.4, 09/12/2026). A Receita faz um `HEAD` na URL e rejeita o pedido se ela não responder.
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
| **Cota diária** | 4 aberturas **por API, por dia, por credencial**; a cota zera à meia-noite e, depois dela, a resposta é HTTP 429. Situação, download e **geração de DARF** não entram na cota. | F1/faq 12, F1/guiaapiassincrona §7 (v1.2) |
| **Janela de dados incremental** | Cada pedido traz só **o que mudou desde o último pedido concluído**, limitado aos últimos **8 dias**. Sem pedido concluído nos últimos 3 meses, começa no 1º dia do mês corrente. **Quem não consulta com frequência perde movimentação** (não volta mais que 8 dias). | F1/faq 13, F1/debito §3 |
| **Consequência prática** | O arquivo não é um extrato completo, é um **diff**. Para ter uma visão consolidada é preciso **guardar e somar** os arquivos, que é o motivo do cookbook de histórico local. | dedução das regras acima |
| **CNPJ de 8 dígitos** | Débitos, créditos, pagamentos e recolhimentos usam o CNPJ **base** (8 dígitos). | F1/debito §4.1 |
| **CNPJ nas APIs de DARF** | **Resolvido em 11/12/2026:** as tabelas passaram a dizer `String (8)`, CNPJ base. Resta um exemplo do `/pcont` (pagamento parcial) com 14 dígitos no endereço. `[INCONSISTÊNCIA NA DOC]` menor; seguir a tabela. | F1/gerar-darf-ad §4.1; F1/gerar-darf-contrib §4.1 e §4.4 |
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

**Nos DARFs (desde 11/12/2026),** o erro chega de duas formas:

1. **Na abertura do pedido** (HTTP 400): `DADOS_DE_ENTRADA_INVALIDOS`, com `dadosInvalidos` indicando o problema. Exemplos: quantidade diferente entre `chaveDFE` e `valorDarfParcial`, ou chaves duplicadas (índices começando em zero). Fonte: F1/gerar-darf-ad §4.5.
2. **Na consulta de situação** (`situacao: ERRO`):

| Código | DARF | Significado |
|---|---|---|
| `DEBITOS_NAO_ENCONTRADOS` | PCONT | nenhum débito no período de apuração |
| `PA_SEM_SALDO_DEVEDOR` | PCONT | período sem saldo a pagar |
| `VALOR_PARCIAL_SUPERIOR_TOTAL` | PCONT | parcial maior que o devido no período |
| `PCONT_RECUSADO` / `PCONT_EXPIRADO` | PCONT | emissão recusada / pedido expirado |
| `DFE_NAO_ENCONTRADO` | RAD | documento fiscal não encontrado |
| `DFE_SEM_VALOR_PARA_PAGAMENTO` | RAD | documento sem valor a pagar |
| `CNPJ_NAO_ADQUIRENTE` | RAD | o CNPJ não é o comprador no documento |
| `VALOR_PARCIAL_SUPERIOR_DFE` | RAD | parcial maior que o valor elegível do documento |
| `DADOS_PAGAMENTO_RAD_INVALIDOS` | RAD | soma dos valores principais abaixo de R$ 10,00 |

Fonte: F1/situacao-solicitacao §4.5 (v1.3, 27/11/2026) e F1/gerar-darf-ad §4.3.

A inconsistência anterior (tabela de `cdRetorno` do `/pcont` copiada da do `/rad`) foi corrigida: hoje o arquivo de retorno só traz `DARF_GERADO`, e os erros vêm pela situação.

## 7. Estrutura dos arquivos de retorno

Os JSON Schemas oficiais (Draft 2020-12, v1.0.0) estão em `fontes/docs-apuracao-cbs/schemas/`.

- **Débitos:** `apuracao[].pa` → `debitos[]` com:
  - `origem`: código da tabela de domínio (F1/debito §5.1): 0 = NORMAL; 20 a 29 = devoluções (inclusive por crédito de PIS/Cofins); 30 a 34 = cancelamentos; 50 a 56 = perecimento no transporte.
    - ⚠️ Desde 11/12/2026, **o código 55 mudou de significado**: era `NOTA_CREDITO_MULTA_JUROS` e passou a ser `DEVOLUCAO_PERECIMENTO_TRANSPORTE_CIF_POR_APROPRIADO_NA_CRIACAO`.
  - `documento`: modelo (F1/debito §5.1): 55 NF-e, 57 CT-e, 62 NFCom, 63 BP-e, 65 NFC-e, 66 NF3-e, 67 CT-e OS, 83 BP-e TA, 91 NFS-e, 92 NFS-e Via, 93 BP-e TM, 97 CT-e Simplificado, 98 PUC (pedido de uso de crédito de PIS/Cofins para compensar a CBS). Os códigos 64 (GTV-e) e 94 (DERE) saíram da tabela;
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
- **DARF** (arquivo baixado pela `urlAssinada`, desde 11/12/2026):
  - `tiqueteSolicitacao` e `cdRetorno` (`DARF_GERADO`);
  - `darf{chavePIX, codigoBarras, linkDarfPDF}`;
  - `informacoesPagamento{dataMaximaPagamento, valorDarfPrincipal, [valorDarfMulta, valorDarfJuros], valorDarfTotal}` (multa e juros só no `/pcont`).
  - **Pedido do PCONT:** `{"urlRetorno": "", "pa": "MM/AAAA", "opcaoPagamento": "PAGAMENTO_TOTAL" | "PAGAMENTO_PARCIAL", "valorDarfParcial": 1500.75}`.
  - **Pedido do RAD:** `{"urlRetorno": "", "chaveDFE": ["<44 dígitos>", ...], "opcaoPagamento": ..., "valorDarfParcial": [10.00, ...]}`. De 1 a 99 chaves, sem repetição. No parcial, um valor por chave, na mesma ordem. A soma dos valores principais precisa ser de pelo menos R$ 10,00 (F1/gerar-darf-ad §4.3).

## 8. Outros pontos sem documentação

`[GAP NA DOCUMENTAÇÃO]` em todos:

- ~~Não há ambiente de homologação ou sandbox.~~ **Resolvido em 11/12/2026** com a produção restrita (seção 2). Continua sem documentação a credencial que ela usa e a natureza dos dados.
- Não há escopos OAuth documentados, nem a lista de quais APIs uma credencial acessa.
- Nada sobre filiais: a consulta é sempre pela matriz, com CNPJ base?
- Nada sobre o que acontece se dois sistemas (por exemplo, o ERP e o escritório) consultarem com a mesma credencial. Pela regra incremental, **um "rouba" a janela do outro**: o segundo só recebe o que mudou depois da consulta do primeiro.
- Os DARFs não têm idempotência documentada: chamar duas vezes gera dois DARFs?
- O manual da F2 cita o portal com acento ("serviços.receitafederal.gov.br"). O domínio real é `servicos.receitafederal.gov.br`.
