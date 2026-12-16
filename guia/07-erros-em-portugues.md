# 7. Erros em português claro

Só aparecem aqui erros **documentados nas fontes oficiais** ou **observados no piloto** (com data).

## 7.1 Carimbos HTTP (valem para tudo)

| Código | Quer dizer | O que fazer |
|---|---|---|
| **200 / 201** | Deu certo (201 = "pedido aberto") | — mas veja 7.3: na calculadora, um 200 pode ter itens com erro dentro |
| **400** | **Pedido mal preenchido.** Campo faltando, data em formato errado, JSON quebrado | Confira o campo apontado na mensagem |
| **401** | **"Não te reconheço"**: token vencido, inválido ou ausente; ou a credencial não representa aquele CNPJ (`NAO_AUTORIZADO: consumidor não autorizado para este NI`) | Gere um novo token (apague `.cache\token.json`); confira se o CNPJ é o da credencial |
| **403** | **"Te reconheço, mas você não pode entrar aqui"**: token válido, sem permissão para esse serviço | Verifique a credencial/procuração no portal |
| **404** | **Não encontrado.** No download da Apuração: arquivo ainda não pronto ou já expirado (`ARQUIVO_INDISPONIVEL`). Na calculadora: código que não existe (NCM, cClassTrib, município) ou alíquota sem tabela na data | Espere concluir / confira o código e a data |
| **413** | (Gerador de DANFSe) XML grande demais (padrão: 5 MiB) | Confira o arquivo |
| **422** | (Calculadoras) Regra de negócio violada na operação inteira | Leia a lista `errors` |
| **429** | **"Calma!"**: limite estourado (4 pedidos/dia por API de consulta, 2 tokens/hora; gerar DARF não conta) | Espere; a cota de pedidos zera à meia-noite |
| **500** | **Problema do lado da Receita** | Tente mais tarde; se persistir, guarde o horário e o tíquete |
| **503** | **"Fechado para balanço"**: o portão de entrada da Receita respondeu, mas o serviço por trás dele está fora do ar (`No server is available to handle this request`). **Não documentado**; observado na produção restrita da Apuração Assistida em 16/12/2026, tanto em consulta quanto em geração de DARF, com o token funcionando | Não é erro seu nem da credencial. Não insista seguidamente: espere e tente mais tarde. Para ensaiar enquanto isso, use `RTC_MODO=demo`. `[GAP NA DOCUMENTAÇÃO]` A Receita não diz se um pedido recusado com 503 conta na cota de 4 por dia |

## 7.2 Apuração Assistida da CBS

| Onde aparece | Código | Significado |
|---|---|---|
| abertura do pedido | `REQUISICAO_INVALIDA` | corpo do pedido errado (ex.: faltou `{"urlRetorno": ""}`) |
| qualquer um | `NAO_AUTORIZADO` | ver 401 acima |
| situação | `situacao: ERRO` + `codigoErro` | o processamento falhou; abra um novo pedido (gasta cota) |
| situação | `situacao: EXPIRADA` | passou de 240 minutos sem concluir |
| download | `ARQUIVO_INDISPONIVEL` | ainda processando ou passou de 48 h |
| abertura do DARF | `DADOS_DE_ENTRADA_INVALIDOS` | pedido mal montado: veja `dadosInvalidos` (ex.: chave repetida, ou número de valores parciais diferente do número de notas) |
| situação, DARF de contribuinte (PCONT) | `DEBITOS_NAO_ENCONTRADOS` | não há débito nesse período de apuração |
| situação, PCONT | `PA_SEM_SALDO_DEVEDOR` | o período não tem nada a pagar |
| situação, PCONT | `VALOR_PARCIAL_SUPERIOR_TOTAL` | o valor parcial passa do devido no período |
| situação, PCONT | `PCONT_RECUSADO` / `PCONT_EXPIRADO` | a emissão foi recusada / o pedido expirou: tente de novo |
| situação, DARF de adquirente (RAD) | `DFE_NAO_ENCONTRADO` | documento fiscal não encontrado |
| situação, RAD | `DFE_SEM_VALOR_PARA_PAGAMENTO` | a nota não tem valor a pagar (por exemplo, o fornecedor já pagou) |
| situação, RAD | `CNPJ_NAO_ADQUIRENTE` | o seu CNPJ não é o comprador nessa nota ([capítulo 6](06-recolhimento-pelo-adquirente.md)) |
| situação, RAD | `VALOR_PARCIAL_SUPERIOR_DFE` | algum valor parcial passa do valor da nota |
| situação, RAD | `DADOS_PAGAMENTO_RAD_INVALIDOS` | a soma do DARF ficou abaixo do mínimo de R$ 10,00 |

> Desde 11/12/2026 o DARF é pedido como as consultas (tíquete, situação, download). Por isso a maioria dos erros de DARF aparece na consulta de **situação**, não na hora do pedido.

## 7.3 Calculadoras: o erro "escondido" dentro do 200

Nos endpoints de **observabilidade** (usados na receita 06 e no Simples), a resposta vem **200 mesmo com itens errados**. Cada item traz um `estadoItem`:

| estadoItem | Significado |
|---|---|
| `CALCULADO` | ok |
| `INCONSISTENCIA_ENTRADA` | dado do item errado: veja `erros[].code` e `detail` |
| `NAO_CALCULADO` | (Simples) faltou a atividade `cAtivSN` ou ela não vale para o documento |
| `NAO_IMPLEMENTADO` | a calculadora ainda não trata esse cClassTrib |
| `FALHA_TECNICA` | erro interno naquele item |

Exemplos reais observados no piloto em 19/11/2026:

- `REG-005`: *Classificação tributária não encontrada para código 999999…*
- `REG-013`: *Dados do Imposto Seletivo devem ser informados para NCM 22030000…*

Para ler a explicação oficial de qualquer código, abra no navegador:

```
https://piloto-cbs.tributos.gov.br/servico/calculadora-consumo/api/calculadora/observabilidade/erros?codigo=REG-005
```

(Na instalação local: `http://localhost:8080/api/calculadora/observabilidade/erros?codigo=...`. No Simples, porta 8082 e caminho `/observabilidade/simples-nacional/erros`.)

> ⚠️ O link que vem dentro do erro (campo `type`) **não abre direto**, porque falta a porta ou o `/api`. Use os endereços acima.

## 7.4 Erros do seu computador (não são da Receita)

| Mensagem | Causa | Solução |
|---|---|---|
| `python não é reconhecido` | Python sem "Add to PATH" | reinstalar marcando a caixinha |
| `execução de scripts foi desabilitada` | política do PowerShell | `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` |
| `ModuleNotFoundError: requests` | caixinha `.venv` não ativada | `.\.venv\Scripts\Activate.ps1` |
| `Não consegui falar com http://localhost:...` | a calculadora local não está ligada | ligar (capítulo 3) ou voltar o `.env` para o piloto |
| `JAVA_HOME not found` | Java sem a variável | reinstalar o Temurin marcando "Set JAVA_HOME" |
| `release version 25 not supported` | o `JAVA_HOME` aponta para um Java mais antigo que o 25 | instalar o JDK 25 e apontar o `JAVA_HOME` para ele ([capítulo 3.1](03-calculadoras-no-computador.md)) |
| `Preencha RECEITA_CLIENT_ID…` | `.env` sem credencial | capítulo 4 |
