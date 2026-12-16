# Cookbook: receitas prontas para a Reforma Tributária do Consumo

Receitas em Python, comentadas em português, para escritórios contábeis. A preparação do computador está no [guia, capítulo 2](../guia/02-preparar-o-computador.md).

```
cookbooks/
├── .env.example          modelo do cofre de senhas (copie para .env)
├── requirements.txt      requests + python-dotenv
├── notebook-live.ipynb   todas as etapas do guia num notebook só (para apresentar)
├── requirements-notebook.txt  o que instalar para abrir o notebook
├── rtc_client/           código compartilhado (as receitas usam)
│   ├── apuracao.py       Apuração Assistida: token com cache, fluxo assíncrono, DARF
│   ├── calculadora.py    Calculadoras RTC (piloto público ou instalação local)
│   └── planilha.py       JSON → linhas de planilha (CSV para Excel em português)
├── exemplos/             respostas oficiais da documentação (usadas no modo demo)
├── receitas/             uma pasta por receita
└── saida/                tudo que as receitas geram (fica fora do Git)
```

## Modo demonstração

Com `RTC_MODO=demo` no `.env` (o padrão), as receitas da Apuração Assistida **não chamam a Receita**: usam os exemplos JSON publicados na documentação oficial. Dá para aprender e gravar vídeos sem credencial e sem gastar cota.

## Produção restrita (ambiente de testes da Receita)

Desde 11/12/2026, a Receita oferece um ambiente de testes para as APIs da Apuração Assistida, a "produção restrita" (`https://api.receitafederal.gov.br/prr-apuracao-cbs/v2`). Para usar, coloque `RTC_MODO=real` e `RTC_AMBIENTE=restrita` no `.env`.

> `[GAP NA DOCUMENTAÇÃO]` A documentação não diz se a produção restrita usa a mesma credencial e o mesmo servidor de token da produção, nem se traz dados reais ou fictícios. As receitas usam a mesma credencial, com o token guardado em cache separado por ambiente.

## Notebook da live: o guia inteiro numa tela só

[`notebook-live.ipynb`](notebook-live.ipynb) percorre as etapas do guia, do `load_dotenv` ao DARF, mostrando em cada célula **o pedido** (método, endereço, corpo) e **o retorno** (JSON e tabela). Foi feito para apresentar ao vivo.

| Seção | O que mostra |
|---|---|
| 1 | carregar o `.env` (sem exibir segredos), painel de segurança, funções de apoio |
| 2 | calculadora: GETs de tabelas, POST de cálculo, lote com erros por item, piloto × local |
| 3 | Simples Nacional (8082) e DANFSe (8090) instalados no computador |
| 4 | Apuração Assistida: token, débitos nos 4 passos, créditos, pagamentos, recolhimentos, livro |
| 5 | RAD e PCONT: candidatas, montar e gerar DARF, conferir |
| 6 | tradutor de erros, com a simulação do 503 |
| 7 | contador de pedidos reais e checklist da live |

**Segurança:** o painel da seção 1.3 começa com `PERMITIR_CONSULTAS_REAIS = False` e `PERMITIR_DARF_REAL = False`. Em modo real, as células travadas mostram o exemplo oficial no lugar e não gastam cota. Com `MASCARAR = True`, CNPJ, chaves de nota, token e `client_id` nunca aparecem inteiros na tela.

**Para abrir** (dentro de `cookbooks`, com a `.venv` ativada):

```powershell
pip install -r requirements-notebook.txt
```

```powershell
jupyter lab notebook-live.ipynb
```

O VS Code também abre o notebook: escolha o Python da `.venv` como kernel.

> Testado em 16/12/2026 em modo demo, do início ao fim: piloto público, calculadoras locais 8080 e 8082 e DANFSe 8090. Nenhum pedido foi enviado à Apuração Assistida.

## As receitas

| # | Receita | Família | Testada em 19/11/2026 |
|---|---|---|---|
| 01 | [Primeiro cálculo de CBS/IBS](#01--primeiro-cálculo-de-cbsibs) | Calculadora | ✅ contra o piloto público |
| 02 | [Débitos de CBS do cliente](#02--débitos-de-cbs-do-cliente) | Apuração | ✅ modo demo |
| 03 | [Funil de créditos de CBS](#03--funil-de-créditos-de-cbs) | Apuração | ✅ modo demo |
| 04 | [Rotina diária: o livro da CBS](#04--rotina-diária-o-livro-da-cbs) | Apuração | ✅ modo demo |
| 05 | [Gerar DARF de CBS (PCONT)](#05--gerar-darf-de-cbs-pcont) | Apuração | ✅ modo demo (atualizada em 11/12/2026) |
| 06 | [Cálculo em lote a partir de planilha](#06--cálculo-em-lote-a-partir-de-planilha) | Calculadora | ✅ contra o piloto público |
| 07 | [Simples Nacional](#07--simples-nacional) | Calculadora local | ⚠️ escrita a partir do código e testes oficiais; não executada |
| 08 | [DANFSe em lote](#08--danfse-em-lote) | Gerador local | ⚠️ escrita a partir do código; não executada |
| 09 | [RAD: recolher a CBS como adquirente](#09--rad-recolher-a-cbs-como-adquirente) | Apuração | ✅ modo demo (atualizada em 11/12/2026) |

> As receitas 02 a 05 **ainda não foram rodadas contra a API real** da Apuração Assistida, porque isso exige credencial de uma empresa. O formato do pedido de token é um `[GAP NA DOCUMENTAÇÃO]` (ver `rtc_client/apuracao.py`).

---

### 01 · Primeiro cálculo de CBS/IBS

- **Problema:** "Quero ver, na prática, quanto dá de CBS e IBS numa nota, e por quê."
- **Quando usar:** para aprender, conferir uma nota isolada ou testar um cClassTrib.
- **Quando NÃO usar:** com dados reais de cliente no piloto público (use a instalação local).
- **Endpoint:** `POST /calculadora/regime-geral` (piloto ou `localhost:8080`).
- **Rodar:** `python receitas\01-primeiro-calculo-cbs-ibs\primeiro_calculo.py [arquivo.json]`
- **Adaptar:** copie `exemplos\calculadora\primeiro-calculo.json`, troque município, data, NCM, CST, cClassTrib e base. Dica: monte a nota na tela do piloto e copie o JSON da aba "Chamadas de API".

### 02 · Débitos de CBS do cliente

- **Problema:** "Quanto de CBS a Receita já apurou contra meu cliente e quanto ainda é cobrável?"
- **Quando usar:** no fechamento, para conferir o débito apurado com o ERP do cliente.
- **Quando NÃO usar:** como extrato completo do mês. O retorno é só **o que mudou** (até 8 dias); para o retrato completo, use a 04.
- **Endpoints:** `POST /apuracao-cbs/v2/debitos/{cnpj8}` → `GET /situacao/{tíquete}` → `GET /download/{tíquete}` → `GET urlAssinada`.
- **Rodar:** `python receitas\02-debitos-cbs-do-mes\debitos.py`
- **Saída:** resumo por período, mais `saida\debitos.csv`.
- ⚠️ Em modo real, gasta 1 dos 4 pedidos diários de débitos.

### 03 · Funil de créditos de CBS

- **Problema:** "Quanto crédito meu cliente tem disponível, e por que não é igual ao crédito das notas de compra?"
- **Quando usar:** para planejar compensação ou ressarcimento e explicar ao cliente a diferença entre crédito apurado e disponível.
- **Endpoints:** `POST /apuracao-cbs/v2/creditos/{cnpj8}` + o mesmo fluxo assíncrono.
- **Rodar:** `python receitas\03-funil-de-creditos\creditos.py`
- **Saída:** funil por período (apurado → a apropriar/suspenso/prescrito → apropriado → utilizado → ressarcimento → saldo credor), mais `saida\creditos.csv`.

### 04 · Rotina diária: o livro da CBS

- **Problema:** a API só devolve o que mudou nos últimos 8 dias. Quem consulta de vez em quando perde movimentação.
- **Quando usar:** **sempre**, para todo cliente cuja Apuração Assistida o escritório acompanha.
- **Quando NÃO usar:** se o ERP do cliente já consulta com a mesma credencial (as consultas "roubam" a janela uma da outra). Combine antes.
- **O que faz:**
  - consulta débitos, créditos, pagamentos e recolhimentos (1 pedido de cada);
  - guarda os arquivos em `saida\historico\<cnpj>\`;
  - remonta `saida\livro_<api>_<cnpj>.csv` com a versão mais recente de cada documento;
  - nos ensaios, usa pastas e livros próprios, que nunca se misturam com os dados reais: `saida\historico-demo\` e `livro_..._demo.csv` em demonstração, `saida\historico-restrita\` e `livro_..._restrita.csv` na produção restrita.
- **Rodar:** `python receitas\04-rotina-diaria-livro-cbs\rotina.py` (pergunta antes de gastar cota).
- **Só remontar o livro** (sem gastar cota): acrescente `--so-livro`.
- **Agendar todo dia útil às 7h** (Agendador de Tarefas do Windows). Ajuste o caminho; o `--sim` pula a pergunta de confirmação:

```powershell
schtasks /Create /SC WEEKLY /D MON,TUE,WED,THU,FRI /ST 07:00 /TN "Livro CBS" /TR "\"$HOME\Documents\rtc-analisada\cookbooks\.venv\Scripts\python.exe\" \"$HOME\Documents\rtc-analisada\cookbooks\receitas\04-rotina-diaria-livro-cbs\rotina.py\" --sim"
```

### 05 · Gerar DARF de CBS (PCONT)

- **Problema:** "Quero emitir o DARF da CBS direto, sem entrar no portal."
- **Quando usar:** depois de conferir o débito (receitas 02/04).
- **Quando NÃO usar:** para "ver quanto dá". **Gerar o DARF é um ato real.** Para ver o saldo, use a 02. Para testar, use `RTC_AMBIENTE=restrita`.
- **Como funciona desde 11/12/2026:** a API de DARF passou a ser **assíncrona**, como as consultas (abre o pedido, recebe um tíquete, espera concluir e baixa o resultado). Usa o **CNPJ base (8 dígitos)** e **não gasta** a cota de 4 pedidos por dia.
- **Endpoint:** `POST /apuracao-cbs/v2/pcont/{cnpj8}` com `{"urlRetorno": "", "pa": "MM/AAAA", "opcaoPagamento": "PAGAMENTO_TOTAL" | "PAGAMENTO_PARCIAL", "valorDarfParcial": 1500.75}`.
- **Rodar:** `python receitas\05-gerar-darf-cbs\darf.py 08/2026` ou `... 08/2026 1500,75` (parcial).
- **Segurança:** em modo real, exige que você **digite o período** para confirmar.
- **Erros:** chegam pela consulta de situação (ex.: `PA_SEM_SALDO_DEVEDOR`, `DEBITOS_NAO_ENCONTRADOS`). A receita traduz cada um.
- ⚠️ A documentação não diz se pedir duas vezes gera dois DARFs.
- Para o **RAD** (recolhimento como adquirente, por nota de compra), use a [receita 09](#09--rad-recolher-a-cbs-como-adquirente).

### 06 · Cálculo em lote a partir de planilha

- **Problema:** "Tenho uma planilha de itens/produtos. Quero saber a CBS/IBS de cada um e quais estão com cadastro errado."
- **Quando usar:** para revisar o cadastro fiscal (CST × cClassTrib × NCM) antes de 2027 e simular notas recorrentes.
- **Endpoint:** `POST /calculadora/observabilidade/regime-geral`. Um item com erro não derruba os outros.
- **Rodar:** `python receitas\06-calculo-em-lote-planilha\lote.py [planilha.csv]`
- **Formato da planilha:** veja `itens_exemplo.csv`, separado por `;`, aceita `1.234,56`. Linhas com a mesma `nota` viram uma operação.
- **Saída:** a mesma planilha com as colunas `situacao`, `cbs`, `ibs` e `erro`.
- O exemplo traz 2 erros **de propósito**: `REG-005` (cClassTrib inexistente) e `REG-013` (NCM de cerveja exige Imposto Seletivo).
- **A partir de 2027**, informe as alíquotas no JSON (`aliquotasNominais`). A receita ainda não lê isso da planilha; é uma adaptação simples.

### 07 · Simples Nacional

- **Problema:** "Cliente do Simples: quanto fica de IBS/CBS na nota e o que fica pendente ou suspenso?"
- **Requisito:** calculadora do Simples instalada (porta 8082), guia capítulo 3.3. Datas a partir de 01/01/2027. Alíquotas efetivas informadas por você (vêm do PGDAS-D; a API não calcula Fator R nem faixa).
- **Endpoint:** `POST /api/calculadora/observabilidade/simples-nacional`.
- **Rodar:** `python receitas\07-simples-nacional\simples.py`
- Usa o exemplo do teste oficial: base de R$ 950,00, CBS 2,75% e IBS 1,25%, que dão CBS **26,12** e IBS **11,88** (arredondamento bancário).

### 08 · DANFSe em lote

- **Problema:** "Tenho uma pasta de XMLs de NFS-e e preciso dos PDFs para o arquivo do cliente."
- **Requisito:** gerador instalado (guia capítulo 3.4, Docker).
- **Endpoint:** `POST /api/danfse?stc=0&canhoto=true`, com o XML no corpo.
- **Rodar:** `python receitas\08-danfse-em-lote\danfse_lote.py C:\pasta\com\xmls [stc] [canhoto]`
- O repositório oficial **não traz XMLs de exemplo**; use XMLs reais da NFS-e nacional (a raiz precisa ser `<NFSe>`).

### 09 · RAD: recolher a CBS como adquirente

- **Problema:** "Quero pagar a CBS da nota do fornecedor para garantir meu crédito, sem pagar duas vezes."
- **Antes de usar:** leia o [capítulo 6 do guia](../guia/06-recolhimento-pelo-adquirente.md). Combine com o fornecedor o desconto no preço.
- **Três comandos, na ordem da rotina:**
  - `python receitas\09-rad-recolhimento-adquirente\rad.py candidatas`: notas de compra com crédito ainda **a apropriar**. Usa o histórico da receita 04 se existir (não gasta cota); senão, gasta 1 pedido de créditos. Grava `saida\rad_candidatas.csv`.
  - `python receitas\09-rad-recolhimento-adquirente\rad.py gerar CHAVE1 [CHAVE2 ...]`: ⚠️ **gera um DARF real** para **1 a 99 notas** de uma vez. Para pagamento parcial, use `CHAVE:VALOR` em cada nota (ou `gerar CHAVE 500,00` para uma só). A soma precisa ser de **pelo menos R$ 10,00**: para notas pequenas, junte várias no mesmo DARF. Para confirmar, pede os 6 últimos dígitos da chave (uma nota) ou a quantidade de notas. Guarda um registro por nota em `saida\rad\` e **se recusa a gerar outro DARF para uma nota já registrada** (a doc não diz se pedir de novo duplica). Para forçar: `--forcar`.
  - `python receitas\09-rad-recolhimento-adquirente\rad.py conferir`: gasta 1 pedido de recolhimentos, mostra os RAD já processados (com multa e juros, se houver) e quais DARFs gerados aqui ainda não aparecem. Grava `saida\rad_recolhimentos.csv`.
- **Endpoints (desde 11/12/2026):** `POST /apuracao-cbs/v2/rad/{cnpj8}` com `{"urlRetorno": "", "chaveDFE": ["44 dígitos", ...], "opcaoPagamento": "PAGAMENTO_TOTAL" | "PAGAMENTO_PARCIAL", "valorDarfParcial": [500.00, ...]}`, que é **assíncrono** (tíquete, situação, download) e **não gasta cota**; `POST /recolhimentos/{cnpj8}`; `POST /creditos/{cnpj8}`.
- **Para testar sem efeito real:** `RTC_MODO=real` e `RTC_AMBIENTE=restrita` (produção restrita).
- Compartilha a pasta de histórico com a receita 04: o que uma consulta guarda, a outra aproveita. Cada modo tem a sua (`historico`, `historico-demo`, `historico-restrita`), então um ensaio nunca vira "candidata" real.
