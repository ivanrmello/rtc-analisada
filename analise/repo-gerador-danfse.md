# Análise: `calculadora-rtc-gerador-danfse` (Gerador de DANFSe, RFB)

Repositório analisado: `fontes/github/calculadora-rtc-gerador-danfse` (análise estática, nada foi executado ou baixado).
Todos os caminhos abaixo são relativos à raiz desse repositório, salvo indicação. Os números de linha batem com os arquivos na data da análise (19/11/2026).

---

## 1. O que é e o que NÃO é

**É:**

- Um serviço HTTP em Go que recebe o XML de uma NFS-e (padrão nacional) e devolve o DANFSe em PDF (`README.md:1-3`; `internal/controller/router.go:97`).
- O mesmo núcleo de geração também compila para WebAssembly, para rodar no navegador (`docs/adr/ADR005-nucleo-compartilhado-entre-http-e-webassembly.md:14-22`; `cmd/danfse-wasm/main.go`).
- Autônomo: a tabela de municípios (código IBGE → nome/UF) vem embutida no binário, sem banco nem rede (`docs/adr/ADR002-catalogo-de-localidades-gerado-e-em-memoria.md:19-24`; `cmd/gen-localidades/data/localidades.json`; `internal/domain/localidade/localidades_generated.go`).
- O PDF é desenhado direto em Go com a biblioteca Folio, sem HTML nem navegador (`docs/adr/ADR003-renderizacao-direta-de-pdf-com-folio.md:18-21`; `go.mod:6`). Sai uma página A4 (`internal/renderer/renderer.go:50,59`). Textos longos são truncados em vez de gerar novas páginas: descrição do serviço com até 1300 caracteres e informações complementares com até 2000 (`internal/service/danfse_preparation.go:19-20,209-211`).
- Aceita os campos da Reforma Tributária (grupo `IBSCBS`) e os mostra no PDF (`internal/domain/models/models.go:38,61,310-391`; `internal/renderer/labels.go:93-122`, ex.: "TRIBUTAÇÃO IBS / CBS").
- Segue a Nota Técnica NT-008 v1.02 do DANFSe, cujo PDF está em `docs/nt-008-se-cgnfse-danfse-20260714-v1-02.pdf` (o código cita essa NT em `internal/service/danfse_preparation.go:214` e `internal/service/danfse_presenter.go:383`).

**NÃO é:**

- **Não emite nem autoriza NFS-e.** Só gera a representação gráfica (`ROADMAP.md`, seção "Observações": "A geração do DANFSE não substitui o processo de emissão e autorização da NFS-e").
- **Não tem versão hospedada documentada.** Nenhum arquivo do repo traz a URL de uma instância pública. A única URL externa no código é a da Consulta Pública, usada no QR code (`internal/service/danfse_preparation.go:27,100-103`). O `ROADMAP.md` só diz que a entrega estava prevista para a "Release 15 da Calculadora de Tributos". **Roda local** (Go ou Docker).
- **Não tem autenticação.** A cadeia de middlewares é: request ID, log, telemetria opcional, recover, CORS e limite de corpo. Não há middleware de autenticação (`internal/controller/router.go:67-86`). O CORS aceita qualquer origem para POST/OPTIONS (`router.go:82-85`).
- **Não valida o XML contra o XSD.** A validação é mínima (ver seção 4) e o próprio ADR006 admite isso (`docs/adr/ADR006-validacao-e-protecao-da-entrada-xml.md:119-120`).
- **Não descobre sozinho se a nota foi cancelada ou substituída.** Quem chama precisa informar `stc` (0/1/2); o valor vira a marca d'água "CANCELADA" ou "SUBSTITUÍDA" (`internal/domain/enums/situacao.go:11-33`; `internal/controller/danfse.go:73-89`).

**Limites de tamanho do XML:**

| Item | Valor | Evidência |
|---|---|---|
| Padrão | 5 MiB (5 242 880 bytes) | `internal/service/xml_security.go:10` |
| Teto configurável (HTTP) | 32 MiB (33 554 432 bytes) | `internal/service/xml_security.go:15`; `internal/config/env.go:41-50` |
| Variável | `XML_MAX_SIZE_BYTES` | `internal/config/env.go:41` |
| Onde vale | Limite do corpo HTTP (`router.go:86`) e validação interna, antes e depois de corrigir os `&` | `internal/service/danfse_preparation.go:65-74` |
| WASM | Fixo em 5 MiB, sem configuração | `cmd/danfse-wasm/main.go:95-99` |

---

## 2. Como rodar do zero no Windows

### 2.1 Com Docker (recomendado para leigos)

Pré-requisitos: Docker Desktop instalado e **internet no primeiro build**. O Dockerfile baixa a imagem `golang:1.27.1`, as dependências (`go mod download`) e a ferramenta `swag`, além de rodar `apk update` no Alpine (`Dockerfile:1,6,10,12,16-18`).

No PowerShell, dentro da pasta do repositório:

```powershell
docker build -t danfse-go .
docker run -p 8080:8080 danfse-go:latest
```

(Comandos de `README.md:36,41`.)

- A imagem final é Alpine, com `TZ=America/Sao_Paulo`, expõe a porta 8080 e executa `./danfse-service` (`Dockerfile:16,22,28,30`).
- Para mudar a porta dentro do container, use `docker run -e SERVER_PORT=9090 -p 9090:9090 danfse-go`. O `EXPOSE 8080` é só informativo: o que manda é a variável `SERVER_PORT`, lida em `internal/config/env.go:36` e usada em `cmd/danfse/main.go:104-106`. O mais simples é manter 8080 dentro do container e trocar apenas a porta do host: `-p 9090:8080`.
- Outras variáveis entram com `-e`, por exemplo `-e XML_MAX_SIZE_BYTES=10485760` ou `-e LOG_LEVEL=debug`.
- Também existe `task docker`, que roda `docker build -t danfse-service .` (`Taskfile.yml:80-82`). O nome da imagem é diferente do usado no README.

### 2.2 Sem Docker (Go nativo)

Pré-requisitos: Go 1.27 ou superior (`README.md:7`; `go.mod:3`). O primeiro `go run` ou `go build` baixa os módulos listados em `go.mod`. Task é opcional (`README.md:8`).

No PowerShell (o README só mostra sintaxe bash, como em `README.md:27`):

```powershell
cd <pasta>\calculadora-rtc-gerador-danfse
go run ./cmd/danfse                      # porta 8080
# outra porta:
$env:SERVER_PORT = "8081"; go run ./cmd/danfse
# compilar um .exe:
go build -o danfse-service.exe ./cmd/danfse
.\danfse-service.exe
```

- Com Task: `task run` (`Taskfile.yml:17-19`). Só o Task carrega o arquivo `.env` (`Taskfile.yml:8-9`; `README.md:30-31`). O programa lê apenas variáveis de ambiente do processo, via `os.LookupEnv` (`internal/config/env.go:67`). Com `go run` direto, o `.env` é ignorado.
- `task build` grava `bin/danfse-service` sem a extensão `.exe` (`Taskfile.yml:38-42`). No Windows, use o `go build -o ...exe` acima.
- Ao subir, o servidor registra em log `servidor danfse online` e a URL do Swagger (`cmd/danfse/main.go:154-157`). Antes de anunciar, ele reserva a porta; se a porta estiver ocupada, o processo encerra com erro (`main.go:114-119`).
- Encerramento: Ctrl+C (SIGINT) dispara o graceful shutdown, que espera até 10 s (`main.go:33,121,137-146`).

### 2.3 Variáveis de ambiente (não há flags de linha de comando)

`cmd/danfse/main.go` não usa o pacote `flag`. Toda a configuração vem do ambiente.

| Variável | Padrão | Regra | Evidência |
|---|---|---|---|
| `SERVER_PORT` | `8080` | inteiro | `internal/config/env.go:36` |
| `XML_MAX_SIZE_BYTES` | `5242880` | > 0 e ≤ 33554432; valor fora disso impede o servidor de subir | `env.go:41-50` |
| `LOG_LEVEL` | `info` | `debug`, `info`, `warn` ou `error` (sem diferenciar maiúsculas); valor inválido impede o servidor de subir | `env.go:57-61` |
| `OTEL_SDK_DISABLED` e demais `OTEL_*` | `true` (telemetria desligada) | opcional; configuração inválida impede o servidor de subir | `README.md:135-145`; `cmd/danfse/main.go:76-81` |

Logs: JSON no stderr, uma linha `request_completed` por requisição (`README.md:63-114`; `internal/controller/logging.go`).

### 2.4 Versão WebAssembly

- **Não está pronta para uso sem instalar nada.** O repositório não traz `.wasm` compilado, nem página HTML, nem JavaScript de exemplo (a lista de arquivos tem só `cmd/danfse-wasm/main.go`). Quem quiser usar precisa compilar com Go e escrever a própria página.
- Compilação: `task build-wasm` executa `GOOS=js GOARCH=wasm CGO_ENABLED=0 go build ... -o bin/danfse.wasm ./cmd/danfse-wasm` e copia `wasm_exec.js` do GOROOT para `bin/` (`Taskfile.yml:44-69`). No PowerShell, sem Task: `$env:GOOS="js"; $env:GOARCH="wasm"; go build -o bin/danfse.wasm ./cmd/danfse-wasm`, depois copiar `$(go env GOROOT)\lib\wasm\wasm_exec.js`.
- Contrato JavaScript, conforme `cmd/danfse-wasm/main.go`:
  - Depois de carregar, existe o objeto global `danfseWasm = { ready: true, error: "", gerarPdf: fn }` (`main.go:143-147`). Se a inicialização falhar, fica `ready: false` e `error: "<mensagem>"` (`main.go:59-66`).
  - `danfseWasm.gerarPdf(stringJSON)` recebe uma **string JSON**, não um objeto JS, porque o código faz `args[0].String()` seguido de `json.Unmarshal` (`main.go:80`). Formato: `{"xml": "<NFSe...>", "stc": 0, "canhoto": true}`. Aqui `stc` é número (`main.go:21-25`); no HTTP ele é texto na query.
  - Em caso de sucesso, devolve `{pdf: "<base64>", size: <bytes>}` (`main.go:27-31,123-137`).
  - Em caso de erro, devolve `{error: "<texto>"}`. As mensagens possíveis são `missing request JSON argument`, `invalid request JSON: ...`, `xml is required`, `xml exceeds maximum size of 5242880 bytes`, `invalid stc value: N (expected 0, 1, or 2)` e `PDF generation failed: <erro do serviço>` (`main.go:73-121`).
- Dentro do navegador, o processamento é todo local: o catálogo de municípios vai embutido (ADR002) e a telemetria fica de fora (`docs/adr/ADR007-observabilidade-logs-estruturados-health-e-otel-opcional.md:20-22`).

---

## 3. Endpoints

Rotas registradas em `internal/controller/router.go:93-103`. Não existem outras.

| Método | Caminho | Entrada | Saída | Códigos HTTP | Evidência |
|---|---|---|---|---|---|
| POST | `/api/danfse` | Corpo: XML bruto da NFS-e. O Swagger declara `Content-Type: application/xml`, mas o código não exige esse cabeçalho. Query: `stc` (opcional, `0` válida, `1` substituída, `2` cancelada; padrão 0) e `canhoto` (opcional, `true`/`false` sem diferenciar maiúsculas; padrão true) | 200: `application/pdf` com `Content-Disposition: attachment; filename="danfse.pdf"`. Erro: JSON `{"sucesso":false,"mensagem":"..."}` | 200; 400 (parâmetro inválido, corpo vazio, XML inválido e **qualquer** erro do serviço de geração); 413 (corpo maior que o limite, informado via Content-Length); 500 (panic capturado pelo Recover, com corpo genérico) | `router.go:97`; `internal/controller/danfse.go:33-47,50-104`; `exception_handler.go:18-61`; teste 413 em `internal/controller/router_test.go:159-186` |
| OPTIONS | `/api/danfse` (preflight CORS) | — | Cabeçalhos CORS, `Access-Control-Allow-Origin: *` | Tratado pelo middleware CORS do Echo | `router.go:82-85` |
| GET | `/health/live` | — | `{"status":"ok"}` | 200 | `internal/controller/health.go:12,71-75` |
| GET | `/health/ready` | — | `{"status":"ok"}` ou `{"status":"unavailable"}` | 200; 503 durante o graceful shutdown | `health.go:13,89-96`; `cmd/danfse/main.go:137` |
| GET | `/api/swagger-ui` e `/api/swagger-ui/` | — | Redireciona para `/api/swagger-ui/index.html` | 301 | `router.go:101-102`; `health.go:100-103` |
| GET | `/api/swagger-ui/*` | — | Swagger UI (`index.html`) e a especificação servida pelo echo-swagger | 200 | `router.go:100,103` |
| qualquer outro | — | — | `{"sucesso":false,"mensagem":"Not Found"}` (formato do handler central) | 404 (testado com `/api/danfse/v1/pdf` e rotas desconhecidas) | `router_test.go:50-104`; `logging_test.go:117-124` |

Todas as respostas trazem o cabeçalho `X-Request-ID`, gerado pelo servidor. Se o cliente enviar esse cabeçalho, ele é descartado (`router.go:67-68`; `internal/controller/logging.go:84-89`).

Exemplos:

```bash
curl -X POST "http://localhost:8080/api/danfse?stc=0&canhoto=false" \
  -H "Content-Type: application/xml" --data-binary @nota.xml -o danfse.pdf
```

(Baseado em `README.md:186-205`.) No PowerShell 5.1, use `curl.exe`, não o alias `curl`.

### Especificação OpenAPI (`api/swagger/`)

- Arquivos: `api/swagger/swagger.yaml`, `swagger.json` e `docs.go`, todos gerados pelo `swag` a partir das anotações (`Taskfile.yml:76-78`; o `Dockerfile:12` regenera a especificação durante o build). Formato **Swagger 2.0** (`swagger.yaml:104`), `basePath: /` (`swagger.yaml:1`), título "DANFSe" versão "1.0" (`swagger.yaml:22-26`).
- `/api/danfse` POST: consome `application/xml` e produz `application/pdf`. Parâmetros `stc` (query, string, enum 0/1/2, padrão "0"), `canhoto` (query, boolean, padrão true) e `xml` (body, string, obrigatório). Respostas documentadas: **somente 200 (file) e 400 (`controller.ErroResponse`)** (`swagger.yaml:28-70`).
- `/health/live` GET documenta 200; `/health/ready` GET documenta 200 e 503, ambos com `controller.HealthStatus` (`swagger.yaml:71-103`).
- Modelos: `ErroResponse {sucesso: bool, mensagem: string, content: any}` e `HealthStatus {status: string}` (`swagger.yaml:2-21`).

---

## 4. XML de entrada aceito

**Leiaute:** o XML da NFS-e **autorizada**, com elemento raiz `NFSe` contendo `infNFSe`, que por sua vez contém `DPS/infDPS`, `emit`, `valores` e, opcionalmente, `IBSCBS` (`internal/domain/models/models.go:5-62`). O Swagger diz "XML completo da NFS-e nacional (elemento raiz NFSe)" (`swagger.yaml:50-51`). Uma DPS solta, sem a nota autorizada que a envolve, não é aceita.

- **Versão do leiaute:** o atributo `versao` é lido (`models.go:6`) mas **não é verificado** em nenhum ponto do código de produção (busca por `Versao`/`versao` fora dos testes encontra apenas `models.go:6`). As fixtures de teste usam `versao="1.00"` (`internal/service/danfse_preparation_test.go:18` e seguintes) e `versao="1.01"` com `xmlns="http://www.sped.fazenda.gov.br/nfse"` (`internal/service/xml_security_test.go:39`). O namespace também não é verificado: a tag `xml:"NFSe"` não fixa namespace (`models.go:14`), e o teste `xml_security_test.go:55` confirma que XML com namespace é aceito.
- **Ambiente:** com `tpAmb=2` (homologação), o PDF ganha o aviso vermelho "NFS-e SEM VALIDADE JURÍDICA" (`internal/renderer/renderer.go:99-100`; `internal/renderer/labels.go:11`; `internal/domain/presentation/danfse_format.go:114-117`).

**Etapas de validação e proteção (ADR006), na ordem do código** (`internal/service/danfse_preparation.go:45-110`):

1. Valida o limite configurado (`:51-57`).
2. Rejeita corpo vazio, com a mensagem `input XML is empty` (`:60-62`). No HTTP essa checagem vem antes: `Xml não informado.` (`internal/controller/danfse.go:66-68`).
3. Rejeita XML acima do limite (`:65-67`).
4. Corrige `&` soltos, trocando por `&amp;` quando o `&` não inicia uma entidade XML válida (`amp`, `lt`, `gt`, `quot`, `apos`, `#nn`, `#xhh`) (`:69`; `internal/domain/utils/utils_string/utils_strings.go:9-30`).
5. Verifica o limite de novo, já com o texto corrigido (`:72-74`).
6. Rejeita `DOCTYPE` e `ENTITY` sem diferenciar maiúsculas, com a mensagem `XML contains DTD or entity declaration` (`:79-81`; `internal/service/xml_security.go:21-45`).
7. Faz o parse com `encoding/xml`; erro de sintaxe devolve a mensagem do parser do Go (`:83-85`).
8. Exige a raiz `NFSe` (`:88-90`).
9. Exige o atributo `infNFSe/@Id` preenchido, com a mensagem `infNFSe Id is empty` (`:93-95`).
10. Monta o QR code a partir de `https://www.nfse.gov.br/ConsultaPublica/?tpc=1&chave=<Id sem "NFS">` (`:100-103`).

Depois disso, preenche nome e UF dos municípios pelo código IBGE. Um código desconhecido não gera erro: apenas registra em log e deixa o campo vazio (`:112-180`).

**XMLs de exemplo no repositório:** **não há nenhum arquivo `.xml`** (nem pasta `testdata/`). Existem apenas XMLs mínimos escritos dentro dos testes Go. Servem para fumaça e testes de erro, não representam uma nota real e nenhum traz o grupo `IBSCBS` (a busca por `<IBSCBS` nos testes não encontra nada):

- `internal/service/danfse_preparation_test.go` (cerca de 20 fixtures `<NFSe versao="1.00">`; a mais completa está nas linhas 18-49).
- `internal/service/xml_security_test.go:39,55` (XML válido mínimo com namespace) e os casos de DTD/ENTITY nas linhas 8-36.
- `internal/controller/router_test.go:32` (`<NFSe><Id></Id></NFSe>`, usado só com serviço mock).

Para as receitas do cookbook será preciso buscar XMLs reais de NFS-e em outra fonte.

---

## 5. Tratamento de erros

- **HTTP:** um handler central (`internal/controller/exception_handler.go:18-61`; ADR004) devolve sempre JSON:
  ```json
  {"sucesso": false, "mensagem": "<texto>"}
  ```
  A struct está em `internal/controller/error_response.go:4-8`. O campo `content` existe mas o handler nunca o preenche.
- **4xx:** a mensagem original vai no corpo (`exception_handler.go:39-40`). Para o POST, as mensagens possíveis são:
  - `parâmetro stc inválido: deve ser 0, 1 ou 2` (`danfse.go:78,83`)
  - `parâmetro canhoto inválido: deve ser true ou false` (`danfse.go:103`)
  - `Xml não informado.` (`danfse.go:67`)
  - mensagens do serviço, **em inglês** e repassadas como vieram, todas com status **400** (`danfse.go:42-44`): `input XML is empty`, `input exceeds maximum size of N bytes`, `XML contains DTD or entity declaration`, erros de sintaxe do `encoding/xml`, `XML root element is "X", expected NFSe`, `infNFSe Id is empty` e erros do renderizador (`danfse_preparation.go:55-95`).
- **5xx:** corpo genérico (`Internal Server Error`), sem detalhes (`exception_handler.go:35-38,51-55`). Na prática só ocorre em panic (Recover, `router.go:81`), porque todo erro do serviço vira 400. O README reconhece isso (`README.md:171-179`).
- **413:** acontece quando o `Content-Length` passa do limite (testado em `router_test.go:159-186`). Se o corpo vier em `Transfer-Encoding: chunked`, o teste (`router_test.go:188-205`) só verifica que a resposta não é 200. Pelo código, o erro de leitura cai em `danfse.go:61-64` e sai como **400** (inferência do código, não testada explicitamente).
- **Health:** usa outro formato, `{"status":"ok"|"unavailable"}` (`health.go:22-26`).
- **WASM:** não lança exceção; devolve um objeto `{error: "..."}` (seção 2.4).

---

## 6. Divergências

- **[DIVERGÊNCIA] O Swagger documenta só 200 e 400 no POST, mas o código também produz 413, 404, 500 e CORS/OPTIONS.** Evidência: `swagger.yaml:59-67` e as anotações em `internal/controller/danfse.go:30-31` versus `router.go:81` (Recover → 500), `router.go:86` (BodyLimit → 413, teste `router_test.go:183`) e o handler central `exception_handler.go:18-61`.
- **[DIVERGÊNCIA] `Content-Type: application/xml` aparece como requisito (`swagger.yaml:30-33`; `README.md:188`), mas o código não verifica o cabeçalho:** o handler lê o corpo bruto com `io.ReadAll` (`danfse.go:61`). Um POST com `text/plain` ou sem `Content-Type` é processado do mesmo jeito.
- **[DIVERGÊNCIA] O README (`README.md:173-174`) diz que o endpoint "retorna 400 com mensagem voltada ao cliente", mas as mensagens do serviço são técnicas e em inglês** (`danfse_preparation.go:55-95`; `xml_security.go:45`). Só as validações do controller estão em português (`danfse.go:67,78,103`).
- **[DIVERGÊNCIA] O ADR006 fala em uma "política comum de validação ... nos dois ambientes" (`ADR006...md:20-23`), mas há pequenas diferenças:** o WASM mede o tamanho **depois** de `strings.TrimSpace` (`cmd/danfse-wasm/main.go:86,95`) e não aceita configurar o limite. O HTTP mede o corpo bruto com limite configurável (`env.go:41-50`; `router.go:86`). O README avisa sobre o limite fixo do WASM (`README.md:209`); o ADR não.
- **[DIVERGÊNCIA] (interna ao código) O comentário em `internal/service/danfse_tax_totals.go:9-12` diz que, sem totais, a linha de tributos mostra "três hífens".** O código retorna `Federais: R$ 0,00; Estaduais: R$ 0,00; Municipais: R$ 0,00;` (`danfse_tax_totals.go:42`).
- **[DIVERGÊNCIA] (nomenclatura) O README usa a imagem `danfse-go` (`README.md:36,41`); o Taskfile usa `danfse-service` (`Taskfile.yml:6,82`).** Não muda o funcionamento, mas confunde um roteiro passo a passo.

---

## 7. Lacunas

- **[GAP NA DOCUMENTAÇÃO]** Nenhuma URL de versão hospedada (pública ou da RFB). Não fica claro se existe instância oficial; o `ROADMAP.md` só menciona a "Release 15 da Calculadora de Tributos".
- **[GAP NA DOCUMENTAÇÃO]** A API JavaScript do WASM não está documentada no README: objeto global `danfseWasm`, `gerarPdf(stringJSON)`, formato de retorno e o fato de `stc` ser número. Também falta uma página HTML ou JS de exemplo. Tudo isso só se descobre lendo `cmd/danfse-wasm/main.go`.
- **[GAP NA DOCUMENTAÇÃO]** As versões de leiaute aceitas não estão documentadas, e o código não verifica `versao` (seção 4).
- **[GAP NA DOCUMENTAÇÃO]** Não há XML de exemplo realista (com e sem `IBSCBS`) nem PDF de exemplo no repositório.
- **[GAP NA DOCUMENTAÇÃO]** O README não tem instruções para Windows: os exemplos usam sintaxe bash (`SERVER_PORT=8081 go run`, `README.md:27,55`), e `task build` gera binário sem `.exe` (`Taskfile.yml:41`).
- **[GAP NA DOCUMENTAÇÃO]** Não está documentado que o `.env` só é carregado quando se usa Task (`Taskfile.yml:8-9`), e não por `go run` nem pelo binário (`internal/config/env.go:67`). O README (`README.md:30-31`) chega perto, mas não deixa explícito.
- **[GAP NA DOCUMENTAÇÃO]** Não há aviso de que o `docker build` precisa de internet, porque baixa a imagem base, os módulos e o `swag@v1.16.6` (`Dockerfile:1,6,10`), nem de que `alpine:latest` não tem versão fixada (`Dockerfile:16`).
- **[GAP NA DOCUMENTAÇÃO]** Falta a lista completa de mensagens de erro e de quais códigos HTTP o cliente deve esperar (seção 5).
- **[GAP NA DOCUMENTAÇÃO]** Não está documentado que municípios ausentes do catálogo resultam em nome/UF em branco, sem erro (`danfse_preparation.go:157-180`), nem como atualizar o catálogo (só existe a tarefa `generate-localidades`, `Taskfile.yml:71-74`).
- **[GAP NA DOCUMENTAÇÃO]** O comportamento com texto muito longo (truncamento com reticências, sem segunda página) aparece só no código e na NT-008 (`danfse_preparation.go:19-20,214-239`).
- **[GAP NA DOCUMENTAÇÃO]** O `CHANGELOG.md` está vazio (só `[Unreleased]`) e não há tags ou versões publicadas citadas.

---

## 8. Casos de uso de maior valor para um escritório de contabilidade

1. **Gerar em lote o PDF de NFS-e recebidas ou emitidas a partir dos XMLs.** O escritório recebe XMLs de clientes, do portal nacional ou de ERPs e precisa do DANFSe para arquivo, envio ao tomador ou conferência. Uma receita Python simples resolve: percorrer uma pasta, fazer `POST /api/danfse` em cada XML e salvar `<chave>.pdf`. Tudo roda localmente, sem autenticação e sem enviar dados fiscais a terceiros (`router.go:97`; seção 1). O `GET /health/ready` serve para o script esperar o serviço subir.
2. **Emitir o PDF com a situação correta (cancelada ou substituída) e sem canhoto.** Para dossiês, auditoria ou resposta a fiscalização, basta usar `?stc=2` (marca d'água "CANCELADA") ou `?stc=1` ("SUBSTITUÍDA"), e `?canhoto=false` para economizar espaço (`danfse.go:73-104`; `enums/situacao.go:24-33`). A planilha do cookbook pode trazer uma coluna "situação" que alimenta o `stc`.
3. **Conferir visualmente IBS/CBS em notas da Reforma Tributária, inclusive em homologação.** O DANFSe mostra os blocos "TRIBUTAÇÃO IBS / CBS" e "VALOR LÍQUIDO DA NFS-e + IBS/CBS" (`internal/renderer/labels.go:93-122`), e notas de homologação saem marcadas "NFS-e SEM VALIDADE JURÍDICA" (`renderer.go:99-100`). Isso permite treinar a equipe e validar o leiaute com notas de teste. A versão WASM pode virar uma página interna de "arraste o XML e veja o PDF", mas exige compilação e uma página escrita pelo escritório (seção 2.4).
