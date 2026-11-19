# Roteiros dos episódios

Legenda: 🎬 = o que aparece na tela · 🗣️ = fala (sugestão, adaptar à voz de quem apresenta) · ⚠️ = cuidado de segurança.

---

<a id="ep-1"></a>
## Ep. 1: API não morde: sua primeira consulta em 2 minutos

| | |
|---|---|
| **Objetivo** | Fazer um GET pelo navegador e ler um JSON como uma planilha |
| **Frase-âncora** | "Se você sabe colar um endereço no navegador, você já sabe usar uma API." |
| **Duração** | ~6 min |
| **Base** | guia, capítulo 1, passos 1 e 2 |

**Gancho (0:00–0:30)**

🗣️ "A Receita colocou à disposição uma calculadora da CBS e do IBS que qualquer um pode consultar. Sem login, sem instalar nada. Em dois minutos você vai fazer a sua primeira consulta a uma API. E eu aposto que vai achar fácil."

🎬 Navegador limpo, só a barra de endereço.

**Conceito sem jargão (0:30–2:00)**

🗣️ "API é um balcão de atendimento para programas. Você entrega um pedido escrito e recebe uma resposta escrita. Existem dois tipos de pedido que importam: o *me mostra*, que se chama GET, e o *processa isto*, que se chama POST. Hoje é só o *me mostra*."

🎬 Slide simples: balcão, pedido e resposta. Duas etiquetas: GET = "me mostra" e POST = "processa isto".

**Demonstração (2:00–5:00)**

1. 🎬 Colar `https://piloto-cbs.tributos.gov.br/servico/calculadora-consumo/api/calculadora/dados-abertos/versao` e apertar Enter.
2. 🗣️ "Isso aqui é um JSON. Parece bagunçado, mas é uma planilha de uma linha só." 🎬 Ao lado, a mesma informação montada numa planilha de Excel: títulos em cima, valores embaixo.
3. 🗣️ "Olhe a `dataVersaoDb`: é de quando é a tabela de regras. Antes de confiar num cálculo, confira isso."
4. 🎬 Colar a consulta do cClassTrib 000001. 🗣️ "Agora eu fiz uma pergunta: o que significa o 000001 hoje?" Destacar `descricao`, `percentualReducaoCbs` e `indicaApropriacaoCreditoAdquirenteCbs`.
5. 🎬 Mostrar a anatomia da URL com setas: balcão / guichê / código / `?data=` (a pergunta).
6. 🎬 Consulta da alíquota da União em 2026 (`0.9`). Depois trocar para 2027 e mostrar o erro. 🗣️ "Erro não é bicho-papão: ele está dizendo que não há alíquota de referência carregada para 2027. A partir de 2027, quem informa a alíquota é você."

**Resumo e gancho (5:00–6:00)**

🗣️ "Você fez três chamadas de API, leu um JSON e interpretou um erro. No próximo episódio vamos calcular a CBS e o IBS de uma nota inteira e espiar o que a tela da Receita manda por trás."

**Checklist visual**

- [ ] Abas abertas: só uma, em branco
- [ ] Planilha do Excel pronta com o JSON da versão "traduzido"
- [ ] Zoom do navegador em 150%
- [ ] Extensão de visualização de JSON **desligada** (mostrar o JSON cru primeiro, depois a opção "Formatar" do navegador)

---

<a id="ep-2"></a>
## Ep. 2: A tela e o bastidor: um cálculo de CBS e IBS pela calculadora da Receita

| | |
|---|---|
| **Objetivo** | Simular uma NF-e no simulador do piloto e enxergar o JSON enviado e recebido |
| **Frase-âncora** | "Toda tela de sistema é só um formulário bonito em cima de uma API." |
| **Duração** | ~8 min |
| **Base** | guia, capítulo 1, passo 3 |

**Gancho (0:00–0:30)**

🗣️ "Você vai calcular a CBS e o IBS de uma nota em 2026, e no final eu vou te mostrar o *raio-X* do que a tela fez. É esse raio-X que vai te deixar automatizar tudo depois."

**Conceito (0:30–1:30)**

🗣️ "Quando você clica em *calcular* numa tela, ela monta um pedido em JSON, manda para uma API e mostra a resposta bonitinha. Hoje vamos ver os dois lados."

**Demonstração (1:30–7:00)**

1. 🎬 Abrir https://piloto-cbs.tributos.gov.br/servico/calculadora-consumo/calculadora e clicar em **Regime Regular e Simples Nacional → Acessar**.
2. 🎬 Preencher os dados da operação: data de hoje, SP / São Paulo, NF-e.
3. 🎬 Preencher o item: CST 000, cClassTrib 000001, base 1000. Clicar em **Incluir**.
4. 🗣️ "CBS de 0,90% dá R$ 9,00; IBS estadual de 0,10% dá R$ 1,00. São as alíquotas de teste de 2026."
5. 🎬 Clicar na aba **Chamadas de API**. 🗣️ "Isso aqui é o pedido que a tela mandou. Olhe: `cst`, `cClassTrib`, `baseCalculo`, os mesmos campos que você preencheu. E isso aqui é a resposta, com a memória de cálculo escrita em português."
6. 🎬 Ler a `memoriaCalculo` em voz alta.
7. 🎬 Mostrar o Swagger do piloto. 🗣️ "Este é o cardápio com todos os guichês da calculadora: dados abertos, NCM, NBS, XML… Serve para ler. O botão *Try it out* daqui não funciona de fora, então nem perca tempo; o simulador e os nossos scripts resolvem."

**Resumo e gancho (7:00–8:00)**

🗣️ "Você fez um cálculo e viu o JSON por trás. Copie esse JSON para um bloco de notas e guarde. No próximo episódio vamos instalar o Python, sem trauma, e mandar esse mesmo pedido por um script."

**Checklist visual**

- [ ] Simulador já carregado (a página demora alguns segundos)
- [ ] Município de exemplo fictício (São Paulo), sem nada que identifique cliente
- [ ] ⚠️ Lembrar na fala: "no piloto público, só dados fictícios"

---

<a id="ep-3"></a>
## Ep. 3: Instalando o Python sem trauma

| | |
|---|---|
| **Objetivo** | Instalar o Python, preparar a pasta `cookbooks` e rodar a receita 01 |
| **Frase-âncora** | "Instalar o Python é como instalar o leitor de PDF: uma vez só, e ele fica quietinho no canto." |
| **Duração** | ~9 min |
| **Base** | guia, capítulo 2 |

**Gancho (0:00–0:30)**

🗣️ "Até agora foi tudo no navegador. Hoje você vai ter um *assistente* no seu computador que faz o cálculo por você. E tem uma caixinha no instalador que, se você esquecer, nada funciona. Eu vou te mostrar qual."

**Conceito (0:30–1:30)**

🗣️ "Python é uma linguagem, mas pense nele como o *motor* que executa receitas prontas. Você não precisa escrever receita nenhuma: só vai *rodar* as que estão prontas."

🎬 Analogias na tela:

- Python = motor;
- receita = arquivo `.py`;
- `.venv` = caixinha separada só deste projeto;
- `.env` = cofre de senhas.

**Demonstração (1:30–8:00)**

1. 🎬 Baixar o Python em python.org. ⚠️ **Zoom e seta grande na caixinha "Add python.exe to PATH".**
2. 🎬 PowerShell: `python --version`.
3. 🎬 Baixar o repositório como ZIP e descompactar em Documentos.
4. 🎬 Rodar, um por vez, com pausa explicando cada um:
   - `cd`;
   - `python -m venv .venv`;
   - `.\.venv\Scripts\Activate.ps1` (mostrar o `(.venv)` aparecendo e, se der o erro de política, mostrar a solução);
   - `pip install -r requirements.txt`;
   - `Copy-Item .env.example .env`.
5. 🎬 `notepad .env`. 🗣️ "Aqui é o cofre. Por enquanto ele está em modo demonstração; não mexa em nada."
6. 🎬 `python receitas\01-primeiro-calculo-cbs-ibs\primeiro_calculo.py`. Mostrar o resultado: o mesmo R$ 9,00 do episódio 2.
7. 🗣️ "Mesmo pedido, mesmo resultado, só que agora quem fez foi o seu computador."

**Resumo e gancho (8:00–9:00)**

🗣️ "Python instalado, caixinha criada, primeira receita rodada. No próximo: em vez de uma nota, uma planilha inteira, e a calculadora vai te dizer quais cadastros estão errados."

**Checklist visual**

- [ ] Usuário do Windows de gravação (o caminho `C:\Users\...` não pode mostrar o nome real)
- [ ] PowerShell com fonte grande e fundo claro
- [ ] Ter o erro de "execução de scripts" preparado para mostrar (é o que mais trava as pessoas)

---

<a id="ep-4"></a>
## Ep. 4: Da planilha à API: revisando o cadastro fiscal de um cliente

| | |
|---|---|
| **Objetivo** | Rodar a receita 06 com um CSV e interpretar `CALCULADO` × `INCONSISTENCIA_ENTRADA` |
| **Frase-âncora** | "A calculadora vira um revisor incansável do cadastro de produtos." |
| **Duração** | ~8 min |
| **Base** | cookbook, receita 06 |

**Gancho:** 🗣️ "Quatro itens, duas notas, e a calculadora acha dois erros de cadastro sozinha. Um deles é daqueles que dá autuação."

**Conceito:** 🗣️ "Esse guichê da calculadora se chama *observabilidade*: ele calcula item por item e, se um der errado, os outros continuam. É como um revisor que marca a linha errada com caneta vermelha, mas termina a planilha."

**Demonstração**

1. 🎬 Abrir `itens_exemplo.csv` no Excel. Explicar as colunas e mostrar que a vírgula decimal funciona.
2. 🎬 `python receitas\06-calculo-em-lote-planilha\lote.py`
3. 🎬 Abrir `saida\itens_exemplo_calculado.csv` e filtrar a coluna `situacao`.
4. 🗣️ Erro `REG-005`: "cClassTrib 999999 não existe. Erro de digitação de cadastro."
5. 🗣️ Erro `REG-013`: "NCM 2203 é cerveja: tem Imposto Seletivo, e o cadastro não informou. Esse é o tipo de erro que a Reforma vai pegar."
6. 🎬 Abrir no navegador `.../observabilidade/erros?codigo=REG-013` para ler a explicação oficial.
7. 🗣️ "Para usar com o seu cliente: exporte o cadastro do ERP nesse formato. E dados de cliente vão para a calculadora **instalada no seu computador**, não para o piloto público. O guia ensina, no capítulo 3."

**Resumo e gancho:** 🗣️ "Até aqui foi tudo simulação. No próximo episódio entramos no mundo real: a Apuração Assistida, onde a Receita mostra o que *já apurou* de CBS do seu cliente. Mas antes de pegar em credencial, vamos entender o jogo, em modo demonstração."

**Checklist visual**

- [ ] ⚠️ Usar só o CSV de exemplo (dados fictícios) no piloto
- [ ] Excel com o filtro pronto para aplicar
- [ ] Se gravar com a calculadora local, mostrar o `.env` com `localhost`

---

<a id="ep-5"></a>
## Ep. 5: Apuração Assistida explicada: a senha do banco e o crachá de visitante

| | |
|---|---|
| **Objetivo** | Entender credencial, token, tíquete, espera assíncrona, `urlAssinada` e a janela de 8 dias, rodando as receitas 02 e 04 em **modo demo** |
| **Frase-âncora** | "É um extrato que fica pronto depois, e que só mostra o que mudou." |
| **Duração** | ~9 min |
| **Base** | guia, capítulos 4 e 5; `analise/api-apuracao-cbs.md` |

**Gancho:** 🗣️ "Tem uma regra na API da Receita que, se o escritório não souber, vai perder débito do cliente sem perceber. Fica até o minuto seis."

**Conceito (a parte mais importante da série), com animação simples**

1. **Prédio da Receita:**
   - credencial (`client_id` + `client_secret`) = cadastro na portaria;
   - token = crachá de visitante que vence em 1 hora;
   - só 2 crachás por hora.
2. **Senha do banco:**
   - você pede (POST) e recebe uma senha (tíquete);
   - pergunta "já?" (situação);
   - quando fica pronto, recebe um link de 48 h (`urlAssinada`) e baixa o arquivo.
3. **Cota:** 4 pedidos por dia, por tipo de consulta.
4. **A regra dos 8 dias** (animação de uma linha do tempo): "cada consulta só traz o que mudou desde a última, e nunca volta mais que 8 dias. Consultou no dia 1º e de novo no dia 20? Do dia 2 ao dia 11 você perdeu."

**Demonstração (modo demo)**

1. 🎬 Mostrar `RTC_MODO=demo` no `.env`. 🗣️ "Aqui nada vai para a Receita: o programa usa os exemplos oficiais da documentação."
2. 🎬 `python receitas\02-debitos-cbs-do-mes\debitos.py`. Narrar: tíquete, situação CONCLUIDA, arquivo guardado.
3. 🎬 Abrir `debitos.csv` e ler o exemplo oficial: apurado 70, inexigível 5, suspenso 15, extinto 10, **saldo devedor 40**.
4. 🎬 `python receitas\04-rotina-diaria-livro-cbs\rotina.py --so-livro`. 🗣️ "Esta é a solução para a regra dos 8 dias: consultar todo dia e juntar tudo num livro."

**Resumo e gancho:** 🗣️ "Agora você entende o jogo inteiro sem ter gastado nada. No próximo episódio: credencial de verdade, e como guardar a senha do cliente sem risco."

**Checklist visual**

- [ ] Animações prontas (prédio/crachá, banco/senha, linha do tempo de 8 dias)
- [ ] `.env` em modo demo, **sem** credencial preenchida

---

<a id="ep-6"></a>
## Ep. 6: Credencial na mão: a primeira consulta real de débitos de CBS

| | |
|---|---|
| **Objetivo** | Gerar a credencial no portal, guardar com segurança e fazer a primeira consulta real |
| **Frase-âncora** | "O `client_secret` é a senha do banco do cliente: não sai do cofre." |
| **Duração** | ~10 min |
| **Base** | guia, capítulos 4 e 5 |

**Gancho:** 🗣️ "Hoje é o dia do dado real. E também o dia em que você vai aprender os três lugares onde senha **nunca** pode ir parar."

**Conceito:**

- quem pode gerar a credencial: gov.br + representante/procurador, ou e-CNPJ, sempre da matriz;
- os três lugares proibidos: e-mail ou WhatsApp, print ou gravação de tela, GitHub;
- o `.env` e o `.gitignore`: "o cofre que nunca vai para a internet".

**Demonstração**

1. 🎬 Portal (servicos.receitafederal.gov.br ou consumo.tributos.gov.br) → serviço **"Gerar Credencial de Acesso para API"**.
   - ⚠️ **Gravar este trecho com o CNPJ do próprio escritório** (ou de empresa de teste da equipe) e **borrar** CNPJ, nome e os valores gerados na edição.
   - `[GAP]` As telas desse serviço não estão documentadas: roteirizar na hora da gravação.
2. 🎬 Colar a credencial no cofre de senhas do escritório. Depois, no `.env`.
   - ⚠️ **Na gravação, digitar valores falsos** (`MEU-CLIENT-ID`, `MEU-CLIENT-SECRET`) e explicar: "aqui vai o seu".
3. 🎬 Mudar para `RTC_MODO=real`.
4. 🎬 `python receitas\02-debitos-cbs-do-mes\debitos.py` e confirmar com `s`. Narrar o aviso ⚠️ EFEITO REAL ("gasta 1 dos 4 pedidos de hoje").
5. 🎬 Esperar (cortar na edição) e mostrar o resumo por período.
   - ⚠️ **Borrar CNPJ, chaves de nota e valores** se a empresa for real.
6. 🎬 Mostrar `saida\brutos` e explicar que a `urlAssinada` **não é impressa** de propósito.

**Resumo e gancho:** 🗣️ "Primeira consulta real feita, sem vazar nada. No próximo: o crédito, e por que ele quase nunca é o que o cliente acha que é."

**Checklist visual**

- [ ] ⚠️ Revisar o vídeo quadro a quadro antes de publicar: `client_secret`, token `eyJ...`, `urlAssinada`, CNPJ, chave de nota
- [ ] Desligar o histórico do PowerShell antes de digitar segredos (ou digitar só no Bloco de Notas)
- [ ] Após gravar, **gerar nova credencial** se houver qualquer dúvida de exposição

---

<a id="ep-7"></a>
## Ep. 7: O funil do crédito: por que o crédito das notas não é o crédito disponível

| | |
|---|---|
| **Objetivo** | Ler o funil de créditos da receita 03 e saber explicar ao cliente |
| **Frase-âncora** | "Crédito apurado é promessa; saldo credor é dinheiro na mão." |
| **Duração** | ~7 min |
| **Base** | cookbook, receita 03; página de créditos, seção 5 |

**Gancho:** 🗣️ "Seu cliente comprou R$ 9 mil em CBS de fornecedores e acha que tem R$ 9 mil de crédito. A API mostra que ele tem zero, e está tudo certo. Vou te mostrar por quê."

**Conceito:** 🎬 Desenho de funil:

1. **apurado:** tudo que as notas geraram;
2. sai pelos lados: **a apropriar** (ainda não liberado), **suspenso** (pelo cClassTrib), **prescrito**, **inapropriável**;
3. **apropriado:** liberado para uso;
4. dele saem **utilizado** (já abateu débito) e **pedido de ressarcimento**;
5. o que sobra é o **saldo credor**.

**Demonstração (modo demo, com dados do exemplo oficial)**

1. 🎬 `python receitas\03-funil-de-creditos\creditos.py`
2. 🗣️ Período 03/2026:
   - apurado R$ 9.003,00;
   - utilizado R$ 6.885,51;
   - ressarcimento R$ 2.117,49;
   - **saldo credor R$ 0,00**.

   "Ou seja, o crédito existiu e foi usado ou pedido de volta."
3. 🗣️ Período 08/2026: "R$ 262,43 ainda *a apropriar*: existe, mas ainda não pode ser usado."
4. 🎬 Abrir o CSV e mostrar o detalhe por nota (chave de acesso).

**Resumo e gancho:** 🗣️ "Agora você explica crédito de CBS para qualquer cliente. No último episódio: deixar tudo isso rodando sozinho, todo dia."

**Checklist visual**

- [ ] Funil animado com os números do exemplo oficial
- [ ] Modo demo (os números são da documentação oficial e podem ser mostrados)

---

<a id="ep-8"></a>
## Ep. 8: Piloto automático: a rotina diária que não perde nenhum débito

| | |
|---|---|
| **Objetivo** | Agendar a receita 04 no Agendador de Tarefas do Windows |
| **Frase-âncora** | "O computador consulta; você só confere." |
| **Duração** | ~9 min |
| **Base** | cookbook, receita 04 |

**Gancho:** 🗣️ "Lembra da regra dos 8 dias? Hoje ela deixa de ser um problema, para sempre."

**Conceito:**

- 🗣️ "A rotina gasta 1 pedido de cada tipo por dia (sobram 3 para emergências)."
- 🗣️ "Ela guarda todos os arquivos e monta um livro onde cada nota aparece com a versão mais recente."
- 🗣️ "Atenção: se o ERP do cliente também consulta com a mesma credencial, um rouba a janela do outro. Combine com o cliente quem consulta."

**Demonstração**

1. 🎬 Rodar `rotina.py` em modo demo e mostrar os 4 livros CSV.
2. 🎬 Rodar de novo com `--so-livro`. 🗣️ "Sem gastar cota, só reorganiza."
3. 🎬 Colar o comando `schtasks` do README da receita (dias úteis, às 7h) e abrir o **Agendador de Tarefas** para mostrar a tarefa "Livro CBS" criada.
4. 🎬 Clicar com o botão direito → **Executar** para testar na hora.
5. 🗣️ "Rotina de fechamento: abrir os livros, filtrar `saldo_devedor` maior que zero, conferir com o ERP e, se estiver tudo certo, gerar o DARF." 🎬 Teaser do bônus B2.

**Encerramento da série (últimos 60 s):** 🗣️ "Em oito episódios você foi de *nunca vi uma API* a uma rotina automática de conferência de CBS. Tudo o que usamos está no repositório: guia, receitas e as análises das fontes oficiais, inclusive as lacunas que a documentação ainda tem. Se a Receita mudar algo, e ela vai mudar, confira a data das fontes."

**Checklist visual**

- [ ] ⚠️ O caminho no comando `schtasks` não pode mostrar o nome do usuário real
- [ ] Agendador de Tarefas com a lista limpa (filtrar só a tarefa criada)
- [ ] Mostrar a opção "Executar estando o usuário conectado ou não" sem digitar a senha do Windows na gravação

---

## Bônus

### B1: Simples Nacional na calculadora: cAtivSN e Fator R

- **Base:** guia, capítulo 3.3; receita 07; `analise/repo-simples-nacional.md` §5.
- **Mensagens-chave:**
  1. a API **não** calcula o Fator R nem a alíquota efetiva: ela vem do PGDAS-D;
  2. `GET /simples-nacional/atividades?data=2027-01-01&tpDoc=91&anexos=III,V` mostra o `modoFatorR` da atividade 09;
  3. a resposta 200 pode ter item `NAO_CALCULADO`;
  4. só vale para datas a partir de 2027.
- **Demonstração no simulador web do piloto** (que tem enquadramento no Simples e o botão "Comparar com outro regime").
- ⚠️ A API do Simples só existe instalada localmente.

### B2: Gerando o DARF de CBS com segurança

- **Base:** receita 05.
- **Mensagens-chave:**
  1. gerar DARF é **ato real**;
  2. a receita exige digitar o período para confirmar;
  3. total × parcial;
  4. leitura do retorno (`DARF_GERADO`, vencimento, principal, multa, juros, PIX, código de barras);
  5. a doc não diz se gerar duas vezes duplica: gere uma vez só.
- **Gravar em modo demo** (o retorno é o exemplo oficial).
