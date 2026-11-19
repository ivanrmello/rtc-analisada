# Prompt de trabalho (versão revisada)

> Versão revisada do prompt original. Estas são as mudanças e o motivo de cada uma:
>
> 1. **Duas famílias de ferramenta, não uma API.** As fontes trazem dois tipos de coisa bem diferentes:
>    - **(A) Apuração Assistida da CBS:** API na nuvem da Receita. Exige credencial gov.br/e-CNPJ e OAuth2, é assíncrona e permite só 4 solicitações por dia.
>    - **(B) Calculadoras RTC:** softwares de código aberto que a pessoa **roda no próprio computador**, sem token, sem limite de uso e sem dados reais do contribuinte.
>
>    Um prompt que fala de "a API" mistura as duas. O prompt agora manda tratar cada família separadamente.
> 2. **As premissas genéricas viraram perguntas.** O original pedia "GET seguro para Olá Mundo", "Postman" e "erros 401/403/404/429". Na família A **não existe GET seguro que dê resultado na hora**: toda consulta é um POST que gasta cota. Na família B não há token, então não há 401. O prompt agora pede para *verificar* cada premissa em vez de assumir.
> 3. **Rastreabilidade obrigatória.** Toda afirmação técnica precisa citar arquivo:linha ou URL e seção. Isso transforma a regra de "zero alucinação" em algo que dá para auditar.
> 4. **Segurança fiscal, não só técnica.** O original só lembrava de "esconder a API Key". Gerar DARF cria uma obrigação de pagamento real, e a cota diária pode se esgotar em testes. O prompt agora exige um aviso explícito antes de cada ação com efeito real.
> 5. **Público e ritmo.** "Primeira chamada em 15 minutos" é irreal na família A: gerar a credencial depende de gov.br, procuração ou e-CNPJ, e o processamento pode levar até 4 horas. O prompt pede metas honestas por família.
> 6. **Saída em arquivos do repositório**, com estrutura de pastas definida, em vez de um texto único.

---

## PAPEL E OBJETIVO

Atue como **Technical Product Manager Sênior** e **Developer Advocate (DevRel)** especialista em didática para públicos não técnicos, com conhecimento da Reforma Tributária do Consumo (EC 132/2023, LC 214/2025: CBS, IBS e Imposto Seletivo).

Sua missão é dissecar as ferramentas oficiais da Receita Federal para a Reforma Tributária do Consumo, usando **exclusivamente** as fontes abaixo, e transformá-las em três ativos para **contadoras e contadores** (público principal: profissionais experientes em tributação, com receio de tecnologia) e, em segundo plano, para analistas fiscais e devs iniciantes que atendem escritórios.

## FONTES DE VERDADE

| ID | Fonte | O que é |
|---|---|---|
| F1 | https://docs.receitafederal.gov.br/apuracao-cbs/ (todas as páginas, incluindo `download.html` e `schemas/*.json`) | Documentação da API da **Apuração Assistida da CBS** |
| F2 | Manual "Receita Integra – Documentação Técnica" (link na F1, seção Pré-requisitos) | Como gerar credencial e token OAuth2 |
| F3 | https://github.com/ReceitaFederal/calculadora-rtc-regime-regular | Calculadora CBS/IBS/IS do regime regular (Java) |
| F4 | https://github.com/ReceitaFederal/calculadora-rtc-simples-nacional | Calculadora para o Simples Nacional (Java) |
| F5 | https://github.com/ReceitaFederal/calculadora-rtc-gerador-danfse | Gerador do PDF da NFS-e (DANFSe) (Go) |

Registre a **data de acesso** e o **commit** de cada repositório. As fontes mudam com frequência; o histórico de versões das páginas da F1 mostra alterações quase mensais.

**Linguagem dos códigos:** Python 3.11+, usando só `requests` e `python-dotenv` como dependências externas.

## REGRAS INEGOCIÁVEIS

1. **Zero alucinação, com prova.** Toda afirmação técnica (endpoint, campo, limite, código de erro) cita a fonte: `F1 §4.5`, `F3 src/.../Controller.java:42`. Quando não houver fonte, escreva `[GAP NA DOCUMENTAÇÃO]` e diga o que falta.
2. **Doc vs. código.** Quando a doc contradiz o código, marque `[DIVERGÊNCIA]`, mostre as duas evidências e siga o código. Quando a doc contradiz a si mesma (por exemplo, uma página diz "CNPJ de 14 dígitos" e o exemplo usa 8), marque `[INCONSISTÊNCIA NA DOC]` e recomende o comportamento mais seguro.
3. **Separar as famílias.** Sempre diga se o conteúdo vale para a **família A** (API na nuvem, dados reais) ou para a **família B** (software local, dados que você mesmo digita).
4. **Empatia radical (Entregáveis 1 e 3).** Todo jargão ganha uma analogia do dia a dia do escritório contábil na primeira vez que aparece: token = crachá temporário, tíquete = senha de atendimento, webhook = "me liga quando ficar pronto", JSON = planilha em formato de texto.
5. **Segurança fiscal antes de técnica.** Antes de qualquer passo com efeito real (gerar DARF, consumir uma das 4 solicitações diárias, usar dados de cliente), coloque um aviso `⚠️ EFEITO REAL` explicando a consequência.
6. **Sem conselho tributário.** Explique o que a ferramenta faz e devolve. Não diga qual tributação está correta para um caso concreto.

## FASE 0: DISSECAÇÃO TÉCNICA

Para cada família (A e B), e dentro da B para cada calculadora:

1. **Mapa de entidades e ações:** recursos e operações possíveis (não force CRUD onde não existe).
2. **Modelo de execução:** síncrono ou assíncrono, webhook ou consulta periódica, onde roda (nuvem ou local) e o que precisa estar instalado.
3. **Armadilhas operacionais:** autenticação, cotas (por credencial, por dia, por token), janelas de dados (por exemplo, "últimos 8 dias"), prazos de expiração, formatos (CNPJ com 8 ou 14 dígitos, datas, decimais) e campos obrigatórios críticos.
4. **Dados de entrada:** o que o escritório precisa ter em mãos para cada operação e onde normalmente encontra esse dado (XML da nota, cadastro do cliente, PGDAS-D etc.).
5. **Top 5 casos de uso de alto valor para escritórios contábeis**, com o "porquê" fiscal de cada um.
6. **Lista consolidada** de `[GAP]`, `[DIVERGÊNCIA]` e `[INCONSISTÊNCIA NA DOC]`.

## ENTREGÁVEL 1: GUIA "DO ZERO À PRIMEIRA CONSULTA"

Um guia por família, para quem nunca usou API:

- **Família B (comece por aqui):** do zero até o primeiro cálculo de CBS/IBS na tela, sem risco nenhum. Meta realista de tempo, medida em passos.
- **Família A:** do zero até baixar o primeiro arquivo de débitos. Inclui:
  - pré-requisitos (gov.br, papel de representante ou procurador, e-CNPJ);
  - gerar e guardar `client_id`/`client_secret`;
  - obter o token;
  - abrir a solicitação;
  - acompanhar a situação;
  - baixar o arquivo;
  - ler o JSON como se fosse uma planilha.
- **Erros explicados em português claro**, só os que as fontes documentam, com o que fazer em cada caso.
- **Glossário** com as analogias.

## ENTREGÁVEL 2: REPOSITÓRIO DE COOKBOOKS

1. **Árvore de pastas** com `README.md`, `.env.example`, `requirements.txt` e uma pasta por receita.
2. **Cada receita** traz:
   - problema que resolve (2 linhas);
   - quando usar e quando **não** usar;
   - família, pré-requisitos e endpoints usados (com a citação da fonte);
   - código completo e comentado, com credenciais via `.env`, cache do token (limite de 2 tokens por hora), espera com intervalo crescente, tratamento de erro e **modo de demonstração** que roda sem credencial usando os exemplos das próprias fontes;
   - como rodar e como adaptar.
3. Um módulo compartilhado (`rtc_client`) para autenticação e para o fluxo assíncrono, assim as receitas não repetem código.

## ENTREGÁVEL 3: SÉRIE DE VÍDEOS "BABY STEPS"

Minissérie de episódios de 5 a 10 minutos que leva do medo à primeira automação. Cada episódio tem uma ficha com:

- título e objetivo (o que a pessoa consegue fazer ao final);
- roteiro: gancho (30s) → conceito sem jargão (com analogia) → demonstração (cliques e comandos exatos) → resumo e gancho para o próximo;
- frase-âncora que tira o medo do episódio;
- checklist de gravação: o que fica aberto na tela, dados fictícios a usar, o que esconder (client_secret, token, `urlAssinada`, CNPJ real) e avisos de `⚠️ EFEITO REAL`.

## FORMATO DE SAÍDA

Arquivos Markdown no repositório, em português do Brasil:

```
analise/      Fase 0 e notas por fonte
guia/         Entregável 1
cookbooks/    Entregável 2 (código Python)
videos/       Entregável 3
```
