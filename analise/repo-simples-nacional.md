# Análise: `calculadora-rtc-simples-nacional`

- **Repositório analisado:** `fontes/github/calculadora-rtc-simples-nacional` (commit `c5b0f01c`, 27/10/2026).
- **Repositório auxiliar consultado** (só para as migrações do banco, que não ficam neste repo): `fontes/github/calculadora-rtc-regime-regular/flyway` (commit `150cccbe`).
- **Método:** análise estática. Nada foi executado (sem Maven, sem a aplicação, sem rede).
- **Convenção:** caminhos relativos à raiz do repo analisado, salvo quando indicado. `RR/` = `fontes/github/calculadora-rtc-regime-regular/`.
- Onde escrevo **"inferência"**, a conclusão vem da leitura do código e não foi confirmada por teste nem por execução.

---

## 1. O que é e o que NÃO é

### O que é
- API REST em Java 21 / Spring Boot 3.5.16 (`pom.xml:7`, `pom.xml:16`), artefato `api-simples-nacional` versão `0.0.6` (`pom.xml:12-13`).
- Ela calcula a **CBS e o IBS de operações de emitentes do Simples Nacional** e devolve, por item, o leiaute do "Evento de Tributação do Simples Nacional (tpEvento 412140)" da NT 2026.005 (`SimplesNacionalControllerOpenApi.java:30-51`).
- Também oferece um **catálogo de atividades do Simples** (`cAtivSN`) com o(s) anexo(s) de cada atividade e o estado da decisão de Fator R (`AtividadeSimplesControllerOpenApi.java:41-59`).
- Lê um banco **SQLite somente leitura** (`application-offline.yml:22`, parâmetro `mode=ro`). Todas as regras que dependem de data (tipos de documento aceitos, efeito do tipo de receita, matriz de regime, transição em compra governamental) estão parametrizadas nesse banco (`ParametroCalculoSimplesService.java:21-35`).

### O que NÃO é (verificado no código)
- **Não calcula a alíquota efetiva do Simples.** O código não recebe anexo, faixa, RBT12 nem folha de salários. Uma busca por `folha|rbt12|faixa` em `src/` não encontra nada. As alíquotas efetivas `pIBSSN` e `pCBSSN` precisam ser **informadas** pelo usuário (`ItemSimplesInput.java:58-68`). O ROADMAP confirma que esse cálculo continua no PGDAS-D (`ROADMAP.md:26-30`).
- **Não calcula o Fator R** (razão folha/receita). O código só informa *quais anexos* cada atividade pode usar e se a escolha do Fator R é obrigatória ou opcional, conforme os anexos que o usuário diz ter configurado (`DerivacaoAnexosSimples.java:54-84`).
- **Não devolve alíquotas por anexo.** O endpoint de atividades declara isso explicitamente (`AtividadeSimplesControllerOpenApi.java:58-59`, `AtividadeSimplesDomain.java:25-27`).
- **Não calcula o regime regular do IBS/CBS.** `tpRegimeIBSCBS=1` é rejeitado com HTTP 422 e `VSN-019` (`SimplesNacionalObservabilidadeService.java:585-590`; teste em `SimplesNacionalControllerTest.java:674-701`). MEI (`CRT=4`) e "regime normal puro" (`CRT=3` sem `tpRegimeIBSCBS=2`) também são rejeitados (`...ObservabilidadeService.java:580-595`).
- **Não calcula o Imposto Seletivo.** Ele apenas repassa o `valorImpostoSeletivo` informado (`SimplesNacionalCalculoService.java:180-181`).
- **Não gera XML nem DANFE.** Não há endpoint para isso (ver a seção 3).

### Roda local? Existe versão hospedada?
- **Roda local.** Há um único perfil de execução no repositório, o `offline` (`src/main/resources/application-offline.yml`). **Não existe `application.yml`** em `src/main/resources`, embora o cabeçalho do yml cite um (`application-offline.yml:2`). Sem o perfil `offline`, a propriedade `application.db.filename` fica sem valor e os beans `DatabaseValidator` e `DatabaseDownloadService` (`@Value("${application.db.filename}")`, `DatabaseValidator.java:21`) não conseguem ser criados (inferência: a aplicação não sobe sem `offline`).
- **Versão hospedada pública desta API:** **nenhuma URL pública da API do Simples aparece em README, docs ou código.** A única URL externa no código é a do comparador de versões: `https://piloto-cbs.tributos.gov.br/servico/calculadora-consumo/api/calculadora/dados-abertos/versao` (`application-offline.yml:129`). Ela aponta para o caminho `calculadora/dados-abertos/versao`, que **não existe nesta API** (aqui o caminho é `/versao`), então parece ser a instalação da calculadora do regime geral (inferência). O ROADMAP fala em "Simulador online", sem URL (`ROADMAP.md:100`). `[GAP NA DOCUMENTAÇÃO]`

### Autenticação, token, CORS e segurança (ADR012)
- **Não há autenticação nem token.** `anyRequest().permitAll()`; `httpBasic`, `formLogin`, `logout` e `anonymous` estão desligados; CSRF desabilitado; sessão `STATELESS` (`WebSecurityConfig.java:30-43`). A exclusão de `UserDetailsServiceAutoConfiguration` impede o Spring de criar um usuário padrão (`CalculadoraTributoApplication.java:17`).
- **CORS:** as origens são configuradas em `app.cors.allowed-origins` (padrão `http://localhost:4200`, que pode ser sobrescrito pela variável `APP_CORS_ALLOWED_ORIGINS`) e em `allowed-origin-patterns` (variável `APP_CORS_ALLOWED_ORIGIN_PATTERNS`). Métodos `GET, POST, OPTIONS`; cabeçalhos `Content-Type, Authorization`; `allow-credentials: false`; `max-age` 3600s (`application-offline.yml:96-106`; `CorsConfig.java:28-63`).
  - Consequência prática para o guia: CORS só afeta páginas web que chamam a API **pelo navegador**. Scripts Python (`requests`) não são afetados.
- `frameOptions sameOrigin`, para permitir o Swagger dentro de um frame (`WebSecurityConfig.java:33-34`).
- O ADR012 descreve tudo isso fielmente. A ressalva do próprio ADR vale: qualquer cliente que alcance a porta consegue usar a API (`docs/adr/ADR012-seguranca-e-cors.md:42-43`).

### Perfis e o que muda entre eles
| Perfil | Arquivo | Porta HTTP | Porta de métricas | `versao.ambiente` | `GET /versao/status` |
|---|---|---|---|---|---|
| `offline` | `src/main/resources/application-offline.yml` | `8082` (l.67) | `9103` (l.117) | `offline` (l.131) | existe (`@Profile("offline")`, `VersaoOfflineController.java:23`) |
| `testes` | `src/test/resources/application-testes.yml` (só para testes) | `0`, aleatória (l.192 no arquivo) | não definida | `testes` | não existe (teste `VersaoControllerTest.java:44-48` espera 404) |

O cabeçalho do yml diz "portas 3000 (HTTP) e 9102 (métricas)" e cita `run-offline.sh` (`application-offline.yml:1`). Ambos divergem dos valores reais (ver a seção 7).

---

## 2. Como rodar do zero no Windows

> **Não há Dockerfile** no repositório (listagem completa: só `pom.xml`, `mvnw`, `mvnw.cmd`, `src/`, `docs/`, `.github/`). O ROADMAP fala em "componentes executáveis (JAR e Docker)" (`ROADMAP.md:16`), mas não há nada de Docker aqui. `[DIVERGÊNCIA]`

### Pré-requisitos
1. **JDK 21** (`pom.xml:16`; a CI usa Temurin 21, `.github/workflows/publish-jacoco-report.yml`, passo "Set up JDK 21"). Confira com `java -version`. O `mvnw.cmd` precisa de `JAVA_HOME` apontando para o JDK.
2. **Git** e **internet na primeira execução.** O Maven Wrapper baixa o Maven 3.9.5 de `repo.maven.apache.org` (`.mvn/wrapper/maven-wrapper.properties`) e, depois, todas as dependências.
3. **Não é preciso instalar Maven nem SQLite.** O driver `sqlite-jdbc` é dependência do projeto (`pom.xml:45-48`).

### Passo a passo (PowerShell; o trabalho é feito na raiz do repo clonado)
```powershell
git clone https://github.com/ReceitaFederal/calculadora-rtc-simples-nacional.git
cd calculadora-rtc-simples-nacional

# 1) Trazer os scripts Flyway, que ficam em OUTRO repositório (regime-regular).
#    É assim que a CI faz: publish-jacoco-report.yml, passos "Download Flyway scripts" / "Copy Flyway scripts".
git clone https://github.com/ReceitaFederal/calculadora-rtc-regime-regular.git ..\calculadora-rtc-regime-regular
Copy-Item -Recurse ..\calculadora-rtc-regime-regular\flyway .\flyway

# 2) Gerar o banco SQLite em .\calculadora\db\calculadora-pro.db
mkdir calculadora\db
.\mvnw.cmd flyway:migrate "-Dflyway.configFiles=flyway\flyway-pro.conf" --batch-mode --errors
dir calculadora\db\calculadora-pro.db

# 3a) Subir com o plugin do Spring Boot
.\mvnw.cmd spring-boot:run "-Dspring-boot.run.profiles=offline"

# 3b) Ou gerar o JAR e rodar (sempre a partir da RAIZ do projeto)
.\mvnw.cmd clean package
java "-Dspring.profiles.active=offline" -jar target\api-simples-nacional.jar
```
- `flyway-pro.conf` gera `jdbc:sqlite:file:./calculadora/db/calculadora-pro.db` a partir de `filesystem:./flyway/sql` (`RR/flyway/flyway-pro.conf`). Os caminhos são **relativos ao diretório atual**, por isso o comando precisa ser executado na raiz.
- O nome do JAR vem de `<finalName>${project.name}</finalName>` (`pom.xml:103`) com `name` = `api-simples-nacional` (`pom.xml:13`), ou seja, `target\api-simples-nacional.jar`. O README manda rodar `api-regime-geral.jar` (`README.md:139,146`). `[DIVERGÊNCIA]`
- `mvnw.cmd clean package` executa os testes, que são de integração e exigem o banco já gerado (`README.md:99`). Pular os testes com `-DskipTests` é opção padrão do Maven, não documentada no repo.

### Endereços depois de subir (perfil `offline`)
| O quê | URL | Fonte |
|---|---|---|
| Base da API | `http://localhost:8082/api` | `application-offline.yml:67-69` |
| Swagger UI | `http://localhost:8082/api/swagger-ui.html` (caminho padrão do springdoc; não há caminho customizado) | `README.md:19`; `application-offline.yml:79-94` |
| Especificação OpenAPI 3.1 | `http://localhost:8082/api/api-docs` | `application-offline.yml:81-83` |
| Saúde | `http://localhost:9103/health` | `application-offline.yml:115-124` |
| Métricas Prometheus | `http://localhost:9103/metrics` | idem (`path-mapping.prometheus: metrics`) |

`springdoc.swagger-ui.use-root-path: true` (`application-offline.yml:90`) indica que o Swagger também responde na raiz do context path. Não verificado em execução.

### Pegadinhas visíveis
1. **O perfil `offline` é obrigatório** (ver a seção 1).
2. **O banco precisa existir antes da subida.** Na inicialização, `DatabaseDownloadService.baixarSeAusente()` roda antes do `dataSource` (`DatabaseDownloadOrderingConfig.java:23-27`). Se o arquivo existe, o download é dispensado (`DatabaseDownloadService.java:81-85`). Se não existe, o serviço tenta baixar de `DB_DOWNLOAD_URL` + `/calculadora-pro.db` (`application-offline.yml:12-13`; `DatabaseDownloadService.java:115-118`). Com `DB_DOWNLOAD_URL` vazio (o padrão), a URL fica `"/calculadora-pro.db"` e a subida falha. Inferência: o `RestTemplate` rejeita URI relativa com uma exceção que não é `IOException`/`RestClientException`, então nem cai na mensagem amigável do `@Recover`. **Nenhuma URL pública de download é documentada.** `[GAP NA DOCUMENTAÇÃO]`
3. **O nome do arquivo do banco precisa terminar em `-pro.db` ou `-nonpro.db`**, senão a aplicação não sobe (`DatabaseValidator.java:30-34`).
4. **A porta é 8082, não 8080.** O README cita as duas (`README.md:19` e `README.md:131`), e o `docs/exemplos.md` usa 8080.
5. **Os scripts Flyway não estão neste repo.** O README manda buscá-los "no repositório … calculadora-rtc-simples-nacional" (`README.md:75,79`), que é este mesmo repo e não tem a pasta `flyway/`. O lugar certo é `calculadora-rtc-regime-regular` (ADR001, ADR009, workflow de CI). `[DIVERGÊNCIA]`
6. **No PowerShell, coloque entre aspas os argumentos `-D...` que contêm ponto.** O próprio README faz isso nos passos 5 e 6 (`README.md:128,146`), mas não no passo 3 (`README.md:92`).
7. **Datas anteriores a 2027-01-01 não calculam.** A parametrização começa em 2027-01-01, e qualquer data anterior devolve HTTP 422 `VSN-015` (`SimplesNacionalControllerTest.java:785-817`). O catálogo de atividades também começa em 2027-01-01 (`RR/flyway/sql/manutencao/V0049__...sql`, coluna `ATSN_INICIO_VIGENCIA`), então consultas com data anterior devolvem lista vazia (`AtividadeSimplesControllerTest.java`, teste `deveListarVazioParaDataAnteriorATodaVigencia`).
8. Na subida, o comparador de versões tenta acessar a URL remota 3 vezes, com intervalo de 2 s. Sem internet, só registra um aviso e a aplicação continua (`VersaoOfflineService.java:59-74`).

---

## 3. Tabela de TODOS os endpoints

Base: `http://localhost:8082/api`. Todos produzem `application/json`. Nenhum exige autenticação.

| # | Método e caminho completo | Para que serve | Parâmetros / corpo | Resposta | Fonte |
|---|---|---|---|---|---|
| 1 | `POST /api/calculadora/observabilidade/simples-nacional` | **Cálculo principal**: CBS/IBS por item, com erros por item sem interromper os demais | Corpo JSON `OperacaoSimplesInput` (`Content-Type: application/json` obrigatório, `consumes`). Detalhes na seção 4 | 200 `ObservabilidadeSimplesDomain` `{oper, objetos[], total}` + cabeçalhos `X-CALC-APP-VERSION`, `X-CALC-DB-VERSION`; 400 / 422 / 500 em `ProblemDetail` | `SimplesNacionalController.java:30,37-49`; `SimplesNacionalControllerOpenApi.java:52-65` |
| 2 | `GET /api/calculadora/observabilidade/simples-nacional/erros?codigo=VSN-001` | Título e descrição de um código `VSN-` | `codigo` (query, **obrigatório**, string, ex.: `VSN-001`; comparação exata) | 200 `{codigo, titulo, descricao}`; 404 com corpo vazio se o código não existir (ex.: `VSN-008`, aposentado) | `SimplesNacionalController.java:51-57`; `ErroDescricaoSimples.java:9`; teste `SimplesNacionalControllerTest.java:848-852` |
| 3 | `GET /api/calculadora/simples-nacional/atividades` | Lista as atividades do Simples vigentes na data, com anexo(s), estado do Fator R e marcações de disponibilidade. **Não remove** atividades incompatíveis: apenas as marca | `data` (**obrigatório**, `AAAA-MM-DD`, ISO); `anexos` (opcional; romanos **maiúsculos** `I..V`, em lista separada por vírgula ou com o parâmetro repetido. Ausente = sem filtro; `anexos=` vazio = nenhum anexo configurado); `tpDoc` (opcional; número existente na tabela `TIPO_DFE`); `cClassTrib` (opcional; 6 dígitos, vigente no grupo da CBS) | 200 `AtividadeSimplesDomain[]` + cabeçalhos `X-CALC-*`; 400 se a data faltar ou for inválida, anexo fora de `I..V`, `tpDoc` inválido ou inexistente, ou `cClassTrib` inexistente ou fora de vigência | `AtividadeSimplesController.java:88,94-106,131-150`; `AtividadeSimplesService.java:105-115,157-211` |
| 4 | `GET /api/calculadora/simples-nacional/atividades/{codigo}` | Uma atividade pelo `cAtivSN` (ex.: `09`, `90`, **com zero à esquerda**, comparação exata) | `codigo` (caminho); `data` (**obrigatório**); `tpDoc` e `cClassTrib` opcionais (sem `anexos`) | 200 `AtividadeSimplesDomain`, com os campos derivados "sem filtro" (`disponivel=true`, `anexosFaltantes=[]`, e `modoFatorR=OPCIONAL` para a `09`); 404 com corpo vazio; 400 como no #3 | `AtividadeSimplesController.java:108-121`; `AtividadeSimplesService.java:132-140`; testes `AtividadeSimplesControllerTest.java` (`deveExporAtividade9SujeitaAFatorR`, `deveRetornar404ParaCodigoInexistente`) |
| 5 | `GET /api/versao` | Versão da aplicação, do banco e do ambiente | nenhum | 200 `{versaoApp, versaoDb, descricaoVersaoDb, dataVersaoDb, ambiente}` + cabeçalhos `X-CALC-*` | `VersaoController.java:29-35`; `VersaoDomain.java:27-42`; `VersaoService.java:29-38` |
| 6 | `GET /api/versao/status` (**só no perfil `offline`**) | Compara a versão local com a instalação online (`versao.url`) | nenhum | 200 `{aplicacaoAtualizada, dbAtualizada, dataDbAtualizada, versaoAplicacaoLocal, versaoAplicacaoRemota, versaoDbLocal, versaoDbRemota, dataDbLocal, dataDbRemota}`. Se o remoto estiver fora, os campos remotos vêm `null` e as flags `false` | `VersaoOfflineController.java:23,31-37`; `VersaoOfflineDomain.java:21-48,63-79`; `VersaoOfflineService.java:82-91` |
| 7 | `GET /api/swagger-ui.html`, `GET /api/api-docs` | Documentação interativa e especificação OpenAPI 3.1 | nenhum | HTML / JSON | `application-offline.yml:79-94` |
| 8 | `GET http://localhost:9103/health`, `GET http://localhost:9103/metrics` | Actuator (saúde e Prometheus) em porta separada | nenhum | JSON / texto Prometheus | `application-offline.yml:115-124` |

**Não existem** (apesar de aparecerem em `docs/exemplos.md`): `/calculadora/observabilidade/regime-geral`, `/regime-geral`, `/calculadora/base-calculo/base-calculo-unificada`, `/calculadora/dados-abertos/*`, `/calculadora/xml/generate` e `/calculadora/xml/validate`. Os únicos `@RequestMapping`/`@GetMapping`/`@PostMapping` estão nos 4 controllers listados acima. `[DIVERGÊNCIA]`

### Campos de `AtividadeSimplesDomain` (resposta dos endpoints #3 e #4)
Fonte: `AtividadeSimplesDomain.java:77-149`. A inclusão é `ALWAYS`, ou seja, campos `null` aparecem, exceto os dois últimos.

| Campo | Tipo | Significado |
|---|---|---|
| `codigo` | string | `cAtivSN` oficial (`'01'..'14'` e `'90'`) |
| `ordem` | int | ordem de exibição (1..15) |
| `descricao` | string | descrição da atividade |
| `anexoSemFatorR` | string ou null | anexo (romano) sem Fator R; `null` no código 90 |
| `anexoComFatorR` | string ou null | anexo com Fator R; preenchido só na `09` (`V`) |
| `sujeitaFatorR` | boolean | derivado de `anexoComFatorR != null` (l.159-160) |
| `rotuloAnexo` / `rotuloCurtoAnexo` | string | rótulo, ex.: `"I, menos ICMS"` / `"I"` |
| `disponivel` | boolean | soma de todos os eixos informados (anexos, documento, cClassTrib) |
| `anexosFaltantes` | string[] | anexos possíveis da atividade que não estão em `anexos` |
| `modoFatorR` | enum | `NAO_APLICAVEL`, `OPCIONAL`, `INDISPONIVEL` ou `OBRIGATORIO` (ver a seção 5) |
| `tpDocsAdmissiveis` | string[] | documentos em que a atividade é admitida (lista branca); sempre presente |
| `admissivelNoDocumento` | boolean | só aparece quando `tpDoc` é informado |
| `compativelComClassTrib` | boolean | só aparece quando `cClassTrib` é informado |

**Catálogo carregado** (`RR/flyway/sql/manutencao/V0049__catalogo_oficial_atividades_simples_nacional.sql`, todos vigentes desde 2027-01-01):

| cAtivSN | Anexo | Documentos admitidos |
|---|---|---|
| 01 | I | 55/65 |
| 02 | I, menos ICMS | 55/65 |
| 03 | II | 55/65 |
| 04 | II, menos ICMS | 55/65 |
| 05 | III, menos ISS, mais ICMS do I (transporte intermunicipal/interestadual) | 57, 63, 67, 93 |
| 06 | III, menos ISS, mais ICMS do I (comunicação) | 62 |
| 07 | III | 91 |
| 08 | III, menos o ISS (contábeis com ISS fixo) | 91 |
| 09 | **III ou V (Fator R)** | 91 |
| 10 | III | 91 |
| 11 | III, menos o ISS | 91 |
| 12 | III (construção civil) | 91 |
| 13 | IV (construção civil) | 91 |
| 14 | IV | 91 |
| 90 | sem anexo (Operações não Tributáveis) | todos os oito documentos |

O vínculo atividade × documento foi conferido em `ParametrizacaoSimplesNacionalTest.java:293-323` e em `RR/.../V0051__...sql`.

---

## 4. Modelo de entrada e saída do cálculo (`POST /calculadora/observabilidade/simples-nacional`)

**Todos os campos de valor são texto (string) no contrato**, para que a API possa validar com tolerância e emitir os códigos `VSN-` corretos (`OperacaoSimplesInput.java:13-16`; `ItemSimplesInput.java:14-16`). **Não há `@Valid` nem anotações Bean Validation no corpo.** Uma busca por `@Valid|@NotNull` em `src/main` só encontra entidades JPA. A obrigatoriedade é verificada à mão no serviço. Campos desconhecidos (ex.: `pRedutor`) são ignorados (`application-offline.yml:51`; teste `SimplesNacionalControllerTest.java:156-191`).

### 4.1 Operação (`OperacaoSimplesInput.java:26-63`)
| Campo | Tipo | Obrigatório? (regra no serviço) | Valores | Significado fiscal |
|---|---|---|---|---|
| `id` | string | **sim**: ausente ou em branco dá `VSN-013` (422) (`...ObservabilidadeService.java:482-485`) | livre | identificador da operação (só ecoado nos logs) |
| `versao` | string | **sim**: `VSN-013` (l.486-489) | livre (exemplo `"2.0.0"`) | versão do payload; o conteúdo não é validado |
| `data` | string | **sim**: ausente ou fora do formato `AAAA-MM-DD` dá `VSN-012` (l.641-654) | data ISO | **data do fato gerador**; todas as consultas de vigência usam esta data |
| `tpDoc` | string | **sim**: ausente dá `VSN-014`; não numérico, não suportado na data ou `77`/`94` dá `VSN-015` (l.524-541; `ParametroCalculoSimplesService.java:40,60-62`) | suportados pela carga: `55` NF-e, `65` NFC-e, `91` NFS-e, `57` CT-e, `67` CT-e OS, `63` BP-e, `93` BP-e TM, `62` NFCom (`ParametrizacaoSimplesNacionalTest.java:100-116`) | tipo do documento fiscal eletrônico |
| `CRT` (maiúsculo) | string | **sim**: fora de 1..4 dá `VSN-016` (l.545-551) | `1` SN; `2` SN com excesso de sublimite; `3` Regime Normal; `4` MEI | código de regime tributário do emitente. **Calculam:** `1`, `2` e `3` combinado com `tpRegimeIBSCBS=2` |
| `tpRegimeIBSCBS` | string | opcional; fora de {1,2} dá `VSN-017` (l.554-564) | `1` regime regular (**rejeitado**, `VSN-019`); `2` apuração pelo regime do SN, só com `CRT=3` | opção de regime de apuração do IBS/CBS. Combinações incoerentes dão `VSN-018` (l.567-577) |
| `tpEnteGov` | string | opcional; fora de 1..4 dá `VSN-024` (l.608-618) | `1` União, `2` Estado, `3` DF, `4` Município | compra governamental: desloca alíquotas CBS↔IBS em **todos** os itens (seção 4.4) |
| `itens` | array | **sim**: ausente ou vazio dá `VSN-011` (l.497-500) | lista de `ItemSimplesInput` | itens da nota |

### 4.2 Item (`ItemSimplesInput.java:24-68`)
| Campo | Tipo | Obrigatório? | Significado fiscal |
|---|---|---|---|
| `numero` | inteiro | **sim**: `VSN-010` (`...ObservabilidadeService.java:179-183`) | número do item; vira `nObj` na saída |
| `cAtivSN` | string (2 caracteres, com zero) | **não**. Ausente, desconhecido, fora de vigência ou não admitido no `tpDoc` deixa o item em **`NAO_CALCULADO` (não é erro)** (l.386-403) | código da atividade do Simples (anexo). Única regra que gera erro: atividade `90` com `cClassTrib` cujo tpRBSN está entre 1 e 5 dá `VSN-023` (l.405-410) |
| `cClassTrib` | string (6 dígitos) | **sim**: `VSN-020` se ausente; `VSN-021` se desconhecido ou fora de vigência; `VSN-022` se não admitido no `tpDoc`; `VSN-026` se não há parametrização do tpRBSN (l.320-355); `VSN-027` / `NAO_IMPLEMENTADO` se o tratamento ainda não foi implementado (l.278-294) | classificação tributária; dela a API tira o **tpRBSN** (tipo de receita bruta do SN), consultando só o grupo da CBS |
| `baseCalculo` | string decimal ≥ 0 | **sim**: `VSN-001` se ausente; `VSN-002` se inválida ou negativa (l.196-197, 456-475) | `vProd + vFrete + vSeg + vOutro − vDesc`, **sem** o IS (`ItemSimplesInput.java:44-49`) |
| `valorImpostoSeletivo` | string decimal ≥ 0 | **sim na prática**: a ausência também gera `VSN-003` (l.198-199 usam `IS_INVALIDO` para "ausente" e para "inválido"); envie `"0.00"` quando não houver IS | valor do IS já calculado; **não entra na receita bruta** e é só repassado e somado ao `totalItem` |
| `pIBSSN` | string decimal ≥ 0 | condicional: exigida (`VSN-006`) só quando o `cAtivSN` é válido, o tpRBSN exige alíquota (1, 4 ou 5) e o regime gera IBS (não gera no CRT=2) (l.216-223). Valor inválido ou negativo sempre dá `VSN-007` | **alíquota efetiva de IBS do SN, em pontos percentuais** (ex.: `"1.25"` = 1,25 %) |
| `pCBSSN` | string decimal ≥ 0 | condicional: exigida (`VSN-004`) quando o `cAtivSN` é válido e o tpRBSN exige alíquota; inválida dá `VSN-005` | **alíquota efetiva de CBS do SN, em pontos percentuais** |

**Significado de tpRBSN** (efeitos carregados no banco e conferidos em `ParametrizacaoSimplesNacionalTest.java:131-143`):

| tpRBSN | Descrição (sai em `tpRBSNDescricao`) | Compõe receita? | Fator sobre a receita | Pendente/suspenso? | Exige alíquota? |
|---|---|---|---|---|---|
| 0 | Não é receita bruta | não | 0 | não | não |
| 1 | Receita bruta - interna | sim | 1 | não | sim |
| 2 | Receita bruta - interna sem cálculo de IBS e CBS | sim | 0 | não | não |
| 3 | Receita bruta - exportação direta | sim | 0 | não | não |
| 4 | Receita bruta - exportação indireta | sim | 1 | **sim** | sim |
| 5 | Receita bruta - mercado interno e exportação | sim | 0,5 | não | sim |
| 9 | Fornecimento incompatível com SN | sim | 0 | não | não |

**Matriz de regime** (`ParametrizacaoSimplesNacionalTest.java:164-174`; `RegimeApuracaoSimples.java`):

| Regime | Gera IBS? | Valor "devido" vai para | Valor "pendente/suspenso" (tpRBSN 4) vai para |
|---|---|---|---|
| CRT=1 | sim | devido (`vIBSSN`/`vCBSSN`) | pendente/suspenso |
| CRT=2 (excesso de sublimite) | **não**: campos de IBS somem da saída | devido | pendente/suspenso |
| CRT=3 + tpRegimeIBSCBS=2 | sim | **pendente/suspenso** | **zero** (literal da NT, segundo o comentário em `RegimeApuracaoSimples.java:74-78`) |

### 4.3 Fórmulas (`SimplesNacionalCalculoService.java`)
- `vRBSNitem` = `baseCalculo` quando o tpRBSN compõe receita, senão 0. O IS não entra (l.135-140).
- Sem `cAtivSN` válido, o estado é `NAO_CALCULADO` e a saída traz só `vRBSNitem`, `tpRBSN` e `tpRBSNDescricao` (l.145-152).
- `vBC` = `vRBSNitem × fator` (l.168).
- Valor do tributo = `vRBSNitem × fator × alíquota/100` (l.299-306), repartido conforme a matriz de regime (l.317-325).
- `totalItem` = IBS devido + CBS devido + IS. Pendente/suspenso **fica fora** (l.184-185).
- Precisão interna de 8 casas com `HALF_EVEN` (arredondamento bancário). A saída monetária tem 2 casas e as alíquotas de 2 a 4 casas, **todas serializadas como string JSON** (`BigDecimalTDec1302Serializer.java:29`; `BigDecimalTDec0302_04Serializer.java:28`; ADR003).

### 4.4 Compra governamental (`tpEnteGov`)
- União (`1`): `pCBS' = pCBS + pIBS` e `pIBS' = 0` (l.273-277).
- Estado, DF ou Município (`2`, `3`, `4`): `pIBS' = pIBS + f×pCBS` e `pCBS' = (1−f)×pCBS` (l.279-288), com `f` tirado da tabela de transição. Valores carregados: 0,00 em 2027–2028; 0,10 em 2029; 0,20 em 2030; 0,30 em 2031; 0,40 em 2032; 1,00 a partir de 2033 (`ParametrizacaoSimplesNacionalTest.java:218-227`). Data sem linha vigente dá `VSN-025` (422).
- O redutor de compra governamental (`pRedutor`) **não** é aplicado nem aceito, por decisão deliberada (l.206-236).

### 4.5 Saída (`ObservabilidadeSimplesDomain` → `{oper, objetos, total}`)
- `oper`: repete `data`, `tpDoc`, `CRT`, `tpRegimeIBSCBS` e `tpEnteGov` (`OperacaoSimplesDomain.java:18-36`).
- `objetos[]`: `{nObj, estadoItem, tribCalc?, erros?}` (`ObjetoSimplesDomain.java:24-30`). `estadoItem` ∈ `CALCULADO`, `NAO_CALCULADO`, `NAO_IMPLEMENTADO`, `INCONSISTENCIA_ENTRADA`, `FALHA_TECNICA` (`EstadoItemSimplesEnum.java:27-33`).
- `tribCalc` (`TributosSimplesDomain.java:31-108`):
  - `vRBSNitem`: receita bruta do item.
  - `tpRBSN` (int) e `tpRBSNDescricao`.
  - `vBC`: base de IBS/CBS.
  - `pIBSSN` / `vIBSSN` / `vIBSPendSusp`: IBS (alíquota, devido, pendente/suspenso; some no CRT=2).
  - `pCBSSN` / `vCBSSN` / `vCBSPendSusp`: CBS.
  - `IS.valor`.
  - `totalItem`.
- `total` (`TotalSimplesDomain.java:41-80`):
  - `vRBSNtot` soma os itens `CALCULADO` e `NAO_CALCULADO`.
  - `vBC`, `vIBSSNtot`, `vIBSSNtotPendSusp`, `vCBSSNtot`, `vCBSSNtotPendSusp`, `totalIs` e `totalTributos` (= IBS + CBS + IS devidos) somam só os itens `CALCULADO`.
  - O objeto `total` some quando nenhum item tem `tribCalc`. Campos nulos são omitidos.
- **A resposta é HTTP 200 mesmo com itens em erro.** É preciso olhar o `estadoItem` de cada item.

### 4.6 Exemplo REAL
`docs/exemplos.md` **não** contém exemplo desta API (ver a seção 7). Por isso, o exemplo vem do teste de integração `SimplesNacionalControllerTest.java:40-95` (`deveCalcularCaminhoFelizCrt1ComImpostoSeletivoForaDaReceitaBruta`).

**Request** (copiado de `SimplesNacionalControllerTest.java:45-63`):
```json
{
  "id": "507f1f77bcf86cd799439011",
  "versao": "2.0.0",
  "data": "2027-03-15",
  "tpDoc": "55",
  "CRT": "1",
  "itens": [
    {
      "numero": 1,
      "cAtivSN": "01",
      "cClassTrib": "000001",
      "baseCalculo": "950.00",
      "valorImpostoSeletivo": "50.00",
      "pIBSSN": "1.25",
      "pCBSSN": "2.75"
    }
  ]
}
```
**Response 200**, montada a partir dos `jsonPath` verificados no teste (`SimplesNacionalControllerTest.java:67-94`). A ordem dos campos segue os `@JsonPropertyOrder`; `oper.tpRegimeIBSCBS` não existe na resposta (l.71):
```json
{
  "oper": { "data": "2027-03-15", "tpDoc": "55", "CRT": "1" },
  "objetos": [
    {
      "nObj": 1,
      "estadoItem": "CALCULADO",
      "tribCalc": {
        "vRBSNitem": "950.00",
        "tpRBSN": 1,
        "tpRBSNDescricao": "Receita bruta - interna",
        "vBC": "950.00",
        "pIBSSN": "1.25",
        "vIBSSN": "11.88",
        "vIBSPendSusp": "0.00",
        "pCBSSN": "2.75",
        "vCBSSN": "26.12",
        "vCBSPendSusp": "0.00",
        "IS": { "valor": "50.00" },
        "totalItem": "88.00"
      }
    }
  ],
  "total": {
    "vRBSNtot": "950.00", "vBC": "950.00",
    "vIBSSNtot": "11.88", "vIBSSNtotPendSusp": "0.00",
    "vCBSSNtot": "26.12", "vCBSSNtotPendSusp": "0.00",
    "totalIs": "50.00", "totalTributos": "88.00"
  }
}
```
Leitura para o contador: 950 × 1,25 % = 11,875, arredondado para **11,88**; 950 × 2,75 % = 26,125, arredondado para **26,12**. Os dois resultados vêm do arredondamento bancário (`HALF_EVEN`), conforme o comentário do teste (l.42-44). O IS de 50 não entra na receita, mas entra no `totalItem`.

Outros cenários já testados e úteis para o cookbook (mesmo arquivo de teste):
- `cAtivSN` inexistente (`"99"`) dá `NAO_CALCULADO` e só `vRBSNitem` (l.227-266).
- Três itens com erro, calculado e não calculado (l.451-504).
- `cClassTrib 620001` dá `NAO_IMPLEMENTADO` e `VSN-027` (l.506-544).
- `tpRegimeIBSCBS=1` dá 422 `VSN-019` (l.674-701).
- Compra governamental com `tpEnteGov=2` em 2029: `pIBSSN 1.525` e `pCBSSN 2.475` (l.156-191).

---

## 5. Fator R e comparador de versões, em linguagem simples

### Fator R (ADR011, `DerivacaoAnexosSimples.java`, `ModoFatorR.java`)
- **O que a API faz:** avisa *se* uma atividade depende do Fator R e *em qual anexo* ela cairia. No catálogo atual, **só a atividade `09`** ("Prestação de serviços — Sujeitos ao Fator R") depende disso: Anexo **III** sem o fator e **V** com ele (`RR/.../V0049...sql`; `ParametrizacaoSimplesNacionalTest.java:263-271`).
- **O que a API NÃO faz:** não calcula a razão folha/receita, não pede folha de salários e não decide o anexo. O cálculo de IBS/CBS usa a alíquota efetiva que o usuário informa (`pIBSSN`/`pCBSSN`). Por isso, o efeito do Fator R chega ao cálculo **indiretamente**, pela alíquota que o contador obteve no PGDAS-D.
- **Como ler `modoFatorR`**, a partir do parâmetro `anexos` ("quais anexos meu cliente usa", `DerivacaoAnexosSimples.java:75-81`):
  - `NAO_APLICAVEL`: a atividade não tem anexo "com Fator R".
  - `OPCIONAL`: os dois anexos (III e V) estão configurados, então a decisão fica em aberto.
  - `OBRIGATORIO`: só o anexo com Fator R (V) está configurado, então, se a atividade for escolhida, o caminho é o do Fator R.
  - `INDISPONIVEL`: o anexo com Fator R não está configurado.
  - Sem o parâmetro `anexos`, a API considera todos os anexos configurados. Com isso, a `09` sai `OPCIONAL` (teste `AtividadeSimplesControllerTest.java:81`). Com `anexos=I,V`, a `09` sai `OBRIGATORIO` e `anexosFaltantes=["III"]` (l.105-108). Com `anexos=` vazio, sai `INDISPONIVEL` e `disponivel=false` (l.132-134).
- Atividade com `anexoComFatorR` preenchido e `anexoSemFatorR` vazio gera `IllegalStateException`, que vira HTTP 500 (`DerivacaoAnexosSimples.java:55-59`).

### Comparador de versões (ADR002, `VersaoOfflineService.java`, `VersaoOfflineDomain.java`)
- **Para que serve:** dizer se a aplicação e o banco locais estão iguais aos da instalação online.
- **Como funciona:**
  1. Lê a versão local (aplicação = `info.app.version`, preenchida com a versão do `pom`; banco = última linha da tabela `VERSAO_BASE_DADO`) (`VersaoService.java:29-38`; `VersaoBaseDadosService.java:23-27`).
  2. Faz `GET` em `versao.url` (variável `VERSAO_URL`; timeouts de 5 s e 10 s) (`VersaoOfflineService.java:93-95`; `application-offline.yml:129-133`).
  3. Compara: a aplicação pela parte `X.Y.Z` da versão (ignora `-SNAPSHOT`); o banco e a data por igualdade de texto (`VersaoOfflineDomain.java:63-97`).
- Na subida, faz 3 tentativas com intervalo de 2 s e, se falhar, só registra um aviso no log (l.59-74). No endpoint, uma falha remota devolve os campos remotos `null` e as flags `false`, sem erro HTTP (l.82-91).
- **Ressalva:** a URL padrão aponta para `.../calculadora-consumo/api/calculadora/dados-abertos/versao`, e não para uma instalação desta API do Simples. Inferência: a comparação de "aplicação" pode nunca bater, porque compara a versão desta app (`0.0.6`) com a de outra aplicação. Não verificado online. `[GAP NA DOCUMENTAÇÃO]`

---

## 6. Tratamento de erros

### Códigos HTTP
| HTTP | Quando | Corpo | Fonte |
|---|---|---|---|
| 200 | cálculo processado, **inclusive com itens em erro** (erros dentro de `objetos[i].erros`) | `ObservabilidadeSimplesDomain` | `SimplesNacionalControllerOpenApi.java:53` |
| 400 | JSON malformado | `ProblemDetail` com `title` "Mensagem incompreensível", `detail` com a mensagem do parser, `timestamp`, sem `errors[]` | `ApiExceptionHandler.java:71-78`; `ProblemType.java:25-26` |
| 400 | query param obrigatório ausente (ex.: `data`) | `ProblemDetail` com `title` "Parâmetro obrigatório ausente" e `errors[{title, pointer:"#/data", detail}]` | `ApiExceptionHandler.java:101-113` |
| 400 | query param mal formado (ex.: `data=01/01/2027`) | `ProblemDetail` com `title` "Tipo de argumento inválido" e `errors[...]` | `ApiExceptionHandler.java:85-94` |
| 400 | atividades: anexo fora de `I..V`, `tpDoc` inválido ou inexistente, `cClassTrib` inexistente ou fora de vigência | `ResponseStatusException`: `ProblemDetail` padrão do Spring com `status` e `detail` (os testes só verificam esses dois campos). **Sem `errors[]`**, porque `ApiExceptionHandler` não sobrescreve esse caminho | `AtividadeSimplesController.java:142-145`; `AtividadeSimplesService.java:166-210`; testes `AtividadeSimplesControllerTest.java` (`deveRetornar400ParaTpDocMalFormado`, `deveRetornar400ParaCClassTribInexistente`) |
| 404 | `atividades/{codigo}` inexistente; `erros?codigo=` desconhecido | **corpo vazio** | `AtividadeSimplesController.java:120`; `SimplesNacionalController.java:56` |
| 404 | `GET /versao/status` fora do perfil `offline` | padrão do Spring | `VersaoControllerTest.java:44-48` |
| 422 | erro **global** da operação (VSN-011 a VSN-019, VSN-024, VSN-025 e VSN-026 no regime): rejeita a operação inteira | `ProblemDetail` (ver abaixo) | `ApiExceptionHandler.java:145-160`; `...ObservabilidadeService.java:96-133` |
| 500 | exceção não prevista | `ProblemDetail` com `title` "Erro de sistema não previsto" e `detail` = mensagem da exceção | `ApiExceptionHandler.java:162-167`; `ProblemType.java:37-38` |

Falha técnica **dentro de um item** não vira 500: o item sai com `FALHA_TECNICA` e `VSN-999` (`...ObservabilidadeService.java:245-251`; `ItemCollectorSimples.java:74-80`).

### Formato do erro 422 (código em `ApiExceptionHandler.java:153-159` e `...ObservabilidadeService.java:668-674`)
```json
{
  "type": "about:blank",
  "title": "Erros no processamento do cálculo do Simples Nacional",
  "status": 422,
  "detail": "O cálculo contém 1 erro(s).",
  "timestamp": "<Instant>",
  "errors": [
    {
      "type": "<esquema>://<host>/calculadora/observabilidade/simples-nacional/erros?codigo=VSN-019",
      "title": "Operação fora do escopo do cálculo assistido do Simples Nacional",
      "code": "VSN-019",
      "pointer": "#/tpRegimeIBSCBS",
      "detail": "<mensagem específica>"
    }
  ]
}
```
- Nos erros por item, o formato de cada elemento de `objetos[i].erros[]` é o mesmo, com `pointer` `#/itens/{índice começando em 0}/{campo}` (`ItemCollectorSimples.java:86-91`; teste `SimplesNacionalControllerTest.java:539` espera `#/itens/0/cClassTrib`).
- `ErroDetalhe` = `{type, title, code, pointer, detail}`, com campos nulos omitidos (`ErroDetalhe.java:26-27`).
- O link em `type` é montado só com esquema e host, **sem porta e sem `/api`** (`HttpUtils.java:19-25`). Num ambiente local, o resultado é algo como `http://localhost/calculadora/...` (inferência; o teste só verifica o sufixo, `SimplesNacionalControllerTest.java:540-541`). Na prática, o link não abre direto. Use o endpoint #2. `[GAP NA DOCUMENTAÇÃO]`

### Catálogo `VSN-` (`CodigoValidacaoSimples.java:33-134`): 27 códigos
O ADR004 fala em "32 ocorrências do prefixo", número que inclui as menções em comentários.

| Código | Título resumido | Nível |
|---|---|---|
| VSN-000 | Erro de validação não categorizado | — |
| VSN-001 / 002 | Base de cálculo ausente / inválida | item |
| VSN-003 | Valor do IS inválido (também usado quando ausente) | item |
| VSN-004 / 005 | pCBSSN ausente / inválida | item |
| VSN-006 / 007 | pIBSSN ausente / inválida | item |
| VSN-008 / 009 | **aposentados**, não reutilizados (consulta devolve 404) | — |
| VSN-010 | Número do item ausente | item |
| VSN-011 | Lista de itens vazia | global (422) |
| VSN-012 | Data ausente / inválida | global |
| VSN-013 | `id` ou `versao` ausente | global |
| VSN-014 / 015 | tpDoc ausente / não suportado | global |
| VSN-016 | CRT ausente / inválido | global |
| VSN-017 / 018 | tpRegimeIBSCBS inválido / incompatível com CRT | global |
| VSN-019 | Operação fora do escopo (regime regular, MEI, regime normal puro) | global |
| VSN-020 / 021 / 022 | cClassTrib ausente / desconhecido ou fora de vigência / incompatível com tpDoc | item |
| VSN-023 | cAtivSN 90 incompatível com cClassTrib (tpRBSN 1–5) | item |
| VSN-024 | tpEnteGov inválido | global |
| VSN-025 | Sem parametrização de compra governamental na data | global |
| VSN-026 | Parametrização indisponível (tpRBSN no item; regime no global) | item / global |
| VSN-027 | cClassTrib sem tratamento implementado, estado `NAO_IMPLEMENTADO` (verificado **antes** de tudo no item) | item |
| VSN-999 | Falha técnica no cálculo do item, estado `FALHA_TECNICA` | item |

---

## 7. Divergências entre docs e código (o código manda)

1. `[DIVERGÊNCIA]` **`docs/exemplos.md` inteiro descreve a API do regime geral, não esta.** Ele usa os endpoints `/calculadora/observabilidade/regime-geral` (l.51), `/base-calculo/base-calculo-unificada` (l.124), `/dados-abertos/*` (l.149-153) e `/xml/generate|validate` (l.165-166), e os campos `dhFatoGerador`, `ncm`, `cst`, `aliquotasNominais`, `quantidade` e `unidade` (l.10-44). Nenhum desses endpoints existe nos controllers (seção 3), e nenhum desses campos existe em `OperacaoSimplesInput.java` / `ItemSimplesInput.java`. O código de erro citado, `REG-011`, também não existe; o catálogo daqui é `VSN-`.
2. `[DIVERGÊNCIA]` **Porta.** `README.md:131` e `docs/exemplos.md` dizem 8080; o cabeçalho de `application-offline.yml:1` diz 3000 (HTTP) e 9102 (métricas). O valor efetivo é `server.port: 8082` e `management.server.port: 9103` (`application-offline.yml:67,117`). `README.md:19` e ADR002 estão corretos.
3. `[DIVERGÊNCIA]` **Nome do JAR.** `README.md:139,146` diz `target/api-regime-geral.jar`. O `pom.xml:13,103` gera `target/api-simples-nacional.jar`.
4. `[DIVERGÊNCIA]` **Origem dos scripts Flyway.** `README.md:75,79` manda buscá-los em `calculadora-rtc-simples-nacional`, que é este repo, sem pasta `flyway/`. ADR001, ADR009 e o workflow de CI (`.github/workflows/publish-jacoco-report.yml`, passo "Download Flyway scripts") usam `calculadora-rtc-regime-regular`, que é onde os scripts estão (`RR/flyway/`).
5. `[DIVERGÊNCIA]` **Documentos suportados.** O Swagger de `tpDoc` diz "na carga atual: 55 - NF-e e 65 - NFC-e" (`OperacaoSimplesInput.java:38-41`), e o ROADMAP diz NFS-e, NF-e e NFC-e (`ROADMAP.md:13`). A carga testada aceita **55, 65, 91, 57, 67, 63, 93 e 62** (`ParametrizacaoSimplesNacionalTest.java:100-116`; `RR/.../V0051...sql`).
6. `[DIVERGÊNCIA]` **Regime regular.** `ROADMAP.md:14` lista como disponível o "tratamento das operações de contribuintes do SN que optarem pelo regime regular do IBS e da CBS". O código rejeita `tpRegimeIBSCBS=1` com 422 `VSN-019` (`...ObservabilidadeService.java:585-590`), e o próprio Swagger diz "fora do escopo deste endpoint" (`OperacaoSimplesInput.java:50-52`).
7. `[DIVERGÊNCIA]` **Percentuais pré-carregados por anexo.** `ROADMAP.md:15` diz que há "percentuais pré-carregados de IBS e CBS, por anexo e ano, aplicáveis à primeira faixa". Nenhum endpoint devolve alíquotas (`AtividadeSimplesControllerOpenApi.java:58-59`), e as entidades mapeadas não têm tabela de alíquota por anexo (`@Table` só em `ATIVIDADE_SIMPLES_NACIONAL`, `CLASSIFICACAO_TRIBUTARIA`, `REGIME_APURACAO_...`, `TIPO_DFE_CALCULO_...`, `TIPO_RECEITA_BRUTA_...`, `TRANSICAO_ALIQUOTA_...` e `VERSAO_BASE_DADO`). As alíquotas precisam ser informadas em `pIBSSN`/`pCBSSN`.
8. `[DIVERGÊNCIA]` **Docker.** `ROADMAP.md:16` cita um componente Docker; não existe Dockerfile.
9. `[DIVERGÊNCIA]` **Variável do nome do banco.** O Javadoc cita `API_SIMPLES_DB_FILENAME` (`DatabaseValidator.java:10-12`; `DatabaseDownloadService.java:28-32`), mas o yml fixa `filename: calculadora-pro.db` sem placeholder (`application-offline.yml:11`). Logo, essa variável não tem efeito.
10. `[DIVERGÊNCIA]` **Exemplo de data no Swagger de atividades.** O exemplo usa `2026-01-01` (`AtividadeSimplesControllerOpenApi.java:70,108`), mas o catálogo só vale a partir de `2027-01-01` (`RR/.../V0049...sql`). Com o exemplo do Swagger, a resposta é `[]`.
11. `[DIVERGÊNCIA]` **Formato do 400 em atividades.** O Javadoc do controller afirma que todos os 400 saem "com `errors[]` e `pointer`" (`AtividadeSimplesController.java:74-83`; `AtividadeSimplesControllerOpenApi.java:27-31`). Os 400 de anexo, `tpDoc` e `cClassTrib` são `ResponseStatusException`, e `ApiExceptionHandler` não tem handler próprio para eles. Os testes verificam apenas `$.status` e `$.detail` (`AtividadeSimplesControllerTest.java`, `deveRetornar400ParaTpDocMalFormado`). Só os 400 de `data` ausente ou mal formada têm `errors[]`.
12. `[DIVERGÊNCIA]` **Comentário de teste desatualizado.** O Javadoc de `SimplesNacionalControllerTest.java:20-27` e o teste da l.268-273 dizem que as atividades `05` e `06` não têm vínculo com documento algum. A carga (V0051) e `ParametrizacaoSimplesNacionalTest.java:318-321` as vinculam a 57/63/67/93 e 62. O teste continua coerente porque só usa os documentos 55, 65 e 91.
13. `[DIVERGÊNCIA]` **`run-offline.sh` e `application.yml`.** Os dois são citados (`application-offline.yml:1-3`; `DatabaseDownloadService.java:76-77`), mas nenhum existe no repo.
14. `[DIVERGÊNCIA]` (menor) **Flyway como dependência.** O README lista "Flyway: Migração e versionamento" entre as dependências (`README.md:48`). A aplicação não executa migrações: o Flyway é só um plugin Maven (`pom.xml:114-117`; ADR009).
15. Observação sobre a ADR004: ela lista apenas os handlers de `MethodArgumentTypeMismatch` e de `Exception`. O código também trata `HttpMessageNotReadable`, `MissingServletRequestParameter` e `MethodArgumentNotValid` (`ApiExceptionHandler.java:71-136`). É uma omissão, não uma contradição.

---

## 8. Lacunas

- `[GAP NA DOCUMENTAÇÃO]` **Não há nenhum exemplo de request/response desta API em `docs/`.** Os únicos exemplos válidos estão nos testes (seção 4.6).
- `[GAP NA DOCUMENTAÇÃO]` **Onde o contador obtém `pIBSSN`/`pCBSSN`.** O código as exige, mas README e docs não explicam a origem. Só o ROADMAP menciona o PGDAS-D e a futura integração "Receita Integra" (`ROADMAP.md:26-30,44-48`).
- `[GAP NA DOCUMENTAÇÃO]` **URL pública hospedada** desta API e **URL de `DB_DOWNLOAD_URL`.** Nenhuma das duas é documentada.
- `[GAP NA DOCUMENTAÇÃO]` **Data mínima de 2027-01-01** para cálculo e catálogo. Só se descobre pelos testes (`SimplesNacionalControllerTest.java:785-788`).
- `[GAP NA DOCUMENTAÇÃO]` **Valores como string.** O README não avisa que todos os valores entram e saem como texto JSON (ex.: `"950.00"`). É relevante para o Python: é preciso enviar strings e converter a resposta com `Decimal`.
- `[GAP NA DOCUMENTAÇÃO]` **Tabela de tpRBSN e matriz de regime.** Estão só no banco e nos testes (seção 4.2), não em `docs/`.
- `[GAP NA DOCUMENTAÇÃO]` **Lista de `cClassTrib` válidos e de quais têm tratamento não implementado** (`VSN-027`). A API não tem endpoint de consulta de classificações. Os exemplos sem implementação aparecem só em teste: 550023, 6200xx, 8000xx etc. (`ParametrizacaoSimplesNacionalTest.java:63-75`).
- `[GAP NA DOCUMENTAÇÃO]` **O link `type` dos erros não inclui porta nem `/api`** (seção 6).
- `[GAP NA DOCUMENTAÇÃO]` **Falta passo a passo de setup para quem não é desenvolvedor.** O README pressupõe Git, JDK e Maven Wrapper, sem orientação para Windows além dos comandos, e omite a cópia da pasta `flyway/` a partir de outro repo.
- `[GAP NA DOCUMENTAÇÃO]` (inferência, não verificada) `application-testes.yml` não define `application.db.download.url`, mas `DatabaseDownloadService.java:54` usa `@Value("${application.db.download.url}")` sem valor padrão. Isso pode impedir o contexto de testes de subir fora da CI. Não executado.
- `[GAP NA DOCUMENTAÇÃO]` **Limites operacionais** (tamanho do lote, número de itens) não são documentados. Existe apenas `spring.http.codecs.max-in-memory-size: 500KB` (`application-offline.yml:54-56`), cujo efeito no Spring MVC não verifiquei.

---

## 9. Casos de uso de maior valor para um escritório com clientes do Simples (só o que o código suporta)

1. **Simular CBS/IBS de uma nota antes da emissão** (CRT=1, data ≥ 2027-01-01). O escritório informa base, `cClassTrib`, `cAtivSN` e as alíquotas efetivas que já tem do PGDAS-D e recebe por item `vIBSSN`, `vCBSSN`, `vBC` e `totalItem`, mais os totais da nota. O item com problema não derruba os outros (seção 4; teste l.451-504). Rende receitas Python do tipo "planilha de itens → API → planilha de resultado".
2. **Escolher o `cAtivSN` certo por documento e conferir o Fator R.** Com `GET /atividades?data=...&tpDoc=91&anexos=III,V`, o escritório vê quais atividades o cliente pode usar na NFS-e, qual anexo se aplica e se a atividade `09` fica `OPCIONAL`, `OBRIGATORIO` ou `INDISPONIVEL`. Com isso evita itens `NAO_CALCULADO` e o erro `VSN-023` (seção 5; `AtividadeSimplesControllerTest.java`).
3. **Triagem e validação em lote de cadastros de produtos e serviços** (`cClassTrib` × documento). Os erros `VSN-021`, `VSN-022` e `VSN-027` indicam classificação inexistente, não admitida no tipo de documento ou ainda sem tratamento. `GET .../erros?codigo=` traduz cada código para o cliente (seção 6).
4. **Comparar cenários de enquadramento.** O mesmo payload pode ser rodado em três regimes e com tpRBSN diferentes (exportação direta, indireta e mista) para ver o que fica **devido** e o que fica **pendente/suspenso**:
   - CRT=1;
   - CRT=2 (excesso de sublimite, sem IBS na saída);
   - CRT=3 + `tpRegimeIBSCBS=2` (tudo pendente/suspenso).

   Base: seção 4.2 e `Teste_SimplesNacionalCalculoService.java`, casos 9 a 13.
5. **Vendas a órgãos públicos** (`tpEnteGov`). Simula o deslocamento de alíquotas entre CBS e IBS ano a ano (fator 0 em 2027–2028 até 1,00 a partir de 2033; União com regra própria) para clientes que vendem ao governo (seção 4.4).

Complementar: `GET /versao` e `GET /versao/status` mostram ao escritório qual versão do banco de regras está instalada (cabeçalho `X-CALC-DB-VERSION`) e se há atualização. Com a ressalva da URL remota descrita na seção 5.
