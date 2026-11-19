# Análise do repositório `calculadora-rtc-regime-regular` (Receita Federal)

- Caminho analisado: `fontes/github/calculadora-rtc-regime-regular` (todas as referências abaixo são relativas a essa pasta).
- Commit analisado: `150cccbe414d4a5edea703e4f7a424af5aa222c7` (22/10/2026).
- Versão do artefato: `1.6.1` (`pom.xml:12`); o `CHANGELOG.md` vai só até `1.6.0` (`CHANGELOG.md:8`).
- Método: análise estática. A aplicação, o Maven e o Flyway **não** foram executados. Nada foi baixado.
- Convenção: `arquivo:linha`. Abreviações de caminho usadas daqui em diante:
  - `ctrl/` = `src/main/java/br/gov/serpro/rtc/api/controller/`
  - `in/` = `src/main/java/br/gov/serpro/rtc/api/model/input/`
  - `out/` = `src/main/java/br/gov/serpro/rtc/api/model/output/`
  - `roc/` = `src/main/java/br/gov/serpro/rtc/api/model/roc/`
  - `svc/` = `src/main/java/br/gov/serpro/rtc/domain/service/`
  - `exh/` = `src/main/java/br/gov/serpro/rtc/api/exceptionhandler/`
  - `cfg/` = `src/main/java/br/gov/serpro/rtc/config/`
  - `yml` = `src/main/resources/application-offline.yml`

---

## 1. O que é e o que NÃO é

**O que é**
- API REST (Spring Boot 3.5.16, Java 21) que calcula CBS, IBS (UF e Município) e Imposto Seletivo do regime geral, consulta as tabelas oficiais usadas no cálculo e gera/valida os grupos de tributação dos DF-e (`README.md:5`; `pom.xml:7,16`).
- Roda **localmente**, com banco SQLite somente leitura em `./calculadora/db/calculadora-pro.db` (`yml:21`, `mode=ro`; ADR004). O banco **não vem pronto**: é gerado a partir dos scripts Flyway em `flyway/sql/` (`README.md:77-99`; `flyway/flyway-pro.conf:4-5`).
- Licença MIT, "Copyright (c) 2026 Receita Federal do Brasil" (`LICENSE:1-3`).
- O pacote Java é `br.gov.serpro.rtc` e vários arquivos têm o cabeçalho "Versão de Homologação/Testes" (ex.: `ctrl/CalculadoraTributoController.java:1-3`, `cfg/security/WebSecurityConfig.java:1-3`). As tags do Swagger dizem "VERSÃO BETA" (`api/openapi/controller/CalculadoraTributoControllerOpenApi.java:27`; `ObservabilidadeControllerOpenApi.java:26`).

**O que NÃO é**
- Não é um serviço com login: **não exige autenticação nem token**. A cadeia de segurança libera todas as rotas (`anyRequest().permitAll()`), desliga form login, HTTP Basic, CSRF e sessão (`cfg/security/WebSecurityConfig.java:31-43`). O auto-configurador de usuário padrão do Spring é excluído (`CalculadoraTributoApplication.java:17`).
- Não grava nada: o banco é aberto com `mode=ro` (`yml:21`). Não há endpoint de escrita de dados de referência.
- Não traz Dockerfile, `docker-compose` nem imagem: a busca por `Dockerfile*`, `docker-compose*` e pela palavra "docker" no repositório não encontrou nada. Não há `.db` versionado.
- Não emite nota fiscal nem transmite nada à SEFAZ/Receita: só calcula, gera o XML do grupo de tributação e valida XML contra XSD locais (`src/main/resources/xml/`).

**Versão hospedada pública?**
- O código referencia uma instância online: `versao.url` aponta para `https://piloto-cbs.tributos.gov.br/servico/calculadora-consumo/api/calculadora/dados-abertos/versao` (`yml:287-288`, sobrescrevível pela variável de ambiente `VERSAO_OFFLINE_URL`). O perfil offline consulta essa URL na inicialização para comparar versões (`svc/offline/VersaoOfflineService.java:43-76`).
- O `ROADMAP.md:10,37` cita "simulador online".
- Não foi verificado (não houve acesso à rede) se essa URL é aberta ao público nem se a API online tem os mesmos endpoints. O README não documenta nenhuma URL pública.

**CORS**
- `.cors(withDefaults())` está ligado (`cfg/security/WebSecurityConfig.java:35`), mas não há `CorsConfigurationSource`, `@CrossOrigin` nem `addCorsMappings` no código (busca por `cors|CrossOrigin|allowedOrigin|WebMvcConfigurer|CorsConfiguration` só acha essa linha). Inferência, não testada: navegador em outra origem (ex.: página web em outro host/porta) não recebe `Access-Control-Allow-Origin`. Chamadas de Python, curl ou Postman não são afetadas por CORS.
- `frameOptions(sameOrigin)` (`WebSecurityConfig.java:33-34`), com comentário sobre embutir o Swagger no portal da RTC.

**Perfis offline/online**
- Só existe **um** arquivo de configuração de execução: `application-offline.yml`, ativado apenas com o perfil `offline` (`yml:17-19`). Não existe `application.yml`. Há também `src/test/resources/application-testes.yml` (perfil `testes`).
- Consequência: sem `offline` ativo, a aplicação não tem datasource, porta, context-path etc. É preciso passar o perfil, como o README faz (`README.md:126,132,143,150`).
- O que só existe no perfil `offline`:
  - `GET /api/versao/status` (`ctrl/VersaoOfflineController.java:15,22`).
  - A verificação de versão na inicialização: 3 tentativas com 2 s entre elas; se falhar, só registra um aviso no log (`svc/offline/VersaoOfflineService.java:32,43-57`; `@EnableRetry` em `cfg/retry/RetryConfig.java:11-12`).
- "Online": não há perfil `online` no repositório. `GET /dados-abertos/versao` devolve `ambiente` = perfis ativos, e troca `local` por `online` (`ctrl/DadosAbertosController.java:324-342`). Isso indica que existem perfis fora deste repositório (o ADR005 cita "perfis principal e de API pública", `docs/adr/ADR005-adocao-spring-boot-3-java-21.md:26-28`).

**Portas e caminhos**
- API: porta `8080`, context-path `/api` (`yml:83-86`). Prefixo dos controllers: `calculadora/...`.
- Actuator na porta `9101`, com `health` e `prometheus`; a métrica fica no caminho `/metrics` (`yml:276-285`).

---

## 2. Como rodar do zero no Windows

Não existe Dockerfile nem imagem pronta (seção 1). O caminho oficial é JDK + Maven Wrapper.

**Passo a passo** (comandos do README, `README.md:59-153`, com as pegadinhas encontradas no código):

1. **Instalar um JDK 21+** e configurar **`JAVA_HOME`**.
   - O `mvnw.cmd` aborta com "Error: JAVA_HOME not found in your environment" se `JAVA_HOME` não existir ou não tiver `bin\java.exe` (`mvnw.cmd:60-75`).
   - O README só pede `java -version` (`README.md:63-68`) e não menciona `JAVA_HOME`.
2. **Obter o código** com `git clone ...` (`README.md:72-75`) e abrir o terminal **na raiz do projeto**.
3. **Gerar o banco** (obrigatório; `README.md:77-99`):
   ```bat
   mkdir calculadora\db
   mvnw.cmd flyway:migrate -Dflyway.configFiles=flyway\flyway-pro.conf --batch-mode --errors
   dir calculadora\db\calculadora-pro.db
   ```
   - Configuração usada (`flyway/flyway-pro.conf:1-6`): `url=jdbc:sqlite:file:./calculadora/db/calculadora-pro.db`, `locations=filesystem:./flyway/sql`, `baselineOnMigrate=true`, `mixed=true`.
   - Scripts aplicados: baseline `flyway/sql/criacao/B0001__sistema_tributario_completo.sql` (cerca de 2,3 MB), 58 migrações `V0002` a `V0059` em `flyway/sql/manutencao/` (cerca de 1,9 MB) e os callbacks `beforeMigrate.sql` e `afterMigrate.sql`. O `afterMigrate` recria tabelas, roda `PRAGMA integrity_check`, `foreign_key_check`, `ANALYZE` e `PRAGMA optimize` (`flyway/sql/criacao/afterMigrate.sql:19-182`).
   - A versão do plugin Flyway não está fixada no `pom.xml`: vem do parent do Spring Boot (`pom.xml:127-130`).
   - Na primeira execução o wrapper baixa o Maven 3.9.5 da internet (`.mvn/wrapper/maven-wrapper.properties:1`; `README.md:44`).
4. **(Opcional) Testes**: `mvnw.cmd clean test jacoco:report` (`README.md:101-119`). Os testes exigem o banco gerado.
5. **Subir a aplicação**, sempre a partir da raiz:
   - Modo desenvolvimento: `mvnw.cmd spring-boot:run "-Dspring-boot.run.profiles=offline"` (`README.md:129-133`).
   - Ou como JAR: `mvnw.cmd clean package` e depois `java "-Dspring.profiles.active=offline" -jar target\api-regime-geral.jar` (`README.md:146-153`). O nome do JAR vem de `<finalName>${project.name}</finalName>` = `api-regime-geral` (`pom.xml:13,116`).
6. **URLs**
   - Base da API: `http://localhost:8080/api/calculadora/...` (`README.md:19`; `yml:84-86`).
   - Swagger UI: `http://localhost:8080/api/swagger-ui.html` (`README.md:19`). Com `use-root-path: true` (`yml:107`), `http://localhost:8080/api/` também abre o Swagger.
   - Especificação OpenAPI em JSON: `http://localhost:8080/api/api-docs` (`yml:98-100`).
   - O Swagger só permite "Try it out" para GET e POST (`yml:108`).
   - Health: `http://localhost:9101/health` (`yml:276-285`).

**Pegadinhas visíveis**
- **Diretório de trabalho**: o caminho do banco é relativo (`./calculadora/db/...`, `yml:21`). Rodar o JAR de outra pasta faz a aplicação não achar o banco (`README.md:153`). Com `mode=ro`, o SQLite não cria o arquivo; um banco ausente faz a inicialização falhar (`README.md:81`).
- **Perfil obrigatório**: sem `offline` não há configuração nenhuma (seção 1).
- **`clean package` roda os testes**: a configuração do surefire não exclui nada (`pom.xml:118-126`) e os testes de integração exigem o banco (`README.md:103`). Pular os testes (`-DskipTests`, opção padrão do Maven) não está documentado no repositório.
- **Internet na inicialização**: o perfil offline tenta `piloto-cbs.tributos.gov.br` 3 vezes, com espera de 2 s entre tentativas. Sem rede, só registra `WARN` (`VersaoOfflineService.java:43-57`). O `RestTemplate` é criado sem timeout configurado (`VersaoOfflineService.java:41`).
- **PowerShell × cmd**: os blocos "Windows" do README são `bat` (cmd).
  - No PowerShell é preciso usar `.\mvnw.cmd`.
  - O README já põe aspas em `"-Dspring-boot.run.profiles=offline"`, mas não em `-Dflyway.configFiles=...` (`README.md:96`).
  - Observação de conhecimento geral, não do repositório: o PowerShell pode partir argumentos `-Dx.y=z` sem aspas. No PowerShell, use `"-Dflyway.configFiles=flyway\flyway-pro.conf"`.
- **Tempo**: não medido (nada foi executado). O que o repositório mostra: download do Maven e das dependências na primeira vez, cerca de 4 MB de SQL para aplicar e uma suíte de 157 classes de teste Java (`src/test/java`).
- O CI (Linux) faz exatamente esses passos (`mvn flyway:migrate ...` e depois build com testes) em `.github/workflows/publish-jacoco-report.yml`.

---

## 3. Tabela de TODOS os endpoints

Prefixo real de todos os caminhos: `http://localhost:8080/api`. Datas em query string seguem o formato `yyyy-MM-dd` (padrão dos exemplos em `docs/exemplos.md:150-153` e dos testes).

### 3.1 Cálculo

| Método | Caminho | Serve para | Query/Path | Corpo | Resposta | Código |
|---|---|---|---|---|---|---|
| POST | `/calculadora/regime-geral` | Cálculo de CBS/IBS/IS. Para no primeiro erro. | — | `OperacaoInput` (seção 4), com `@Valid` | `ROCDomain` + headers `X-CALC-APP-VERSION`, `X-CALC-DB-VERSION` e, se aplicável, `x-warning-dados-simulados` | `ctrl/CalculadoraTributoController.java:40-60` |
| POST | `/calculadora/observabilidade/regime-geral` | Mesmo cálculo, com erros por item e sem interromper os demais | — | `OperacaoInput`, **sem** `@Valid` (validação manual) | `ObservabilidadeROCDomain` + mesmos headers | `ctrl/ObservabilidadeController.java:42-60` |
| GET | `/calculadora/observabilidade/erros` | Descreve um código de erro (REG/CAL/VAL) | `codigo` (obrig.) | — | `{codigo, titulo, descricao}`, ou 404 sem corpo | `ctrl/ObservabilidadeController.java:62-67`; `exh/dto/ErroDescricao.java` |
| POST | `/calculadora/pedagio` | CBS/IBS de pedágio, rateado por trecho | — | `PedagioInput`: `dataHoraEmissao`* (OffsetDateTime), `codigoMunicipioOrigem`* (0..9999999), `ufMunicipioOrigem`* (2 letras), `cst`* (3), `cClassTrib`* (6), `baseCalculo`* (≥0, 13,2), `trechos`* (lista: `numero`* ≥1, `municipio`*, `uf`*, `extensao`*) | `PedagioOutput`: `dataHoraEmissao, municipioOrigem, ufMunicipioOrigem, cst, cClassTrib, baseCalculo, extensaoTotal, trechos[], total{cbsTotal, ibsEstadualTotal, ibsMunicipalTotal}` + `x-warning-dados-simulados` opcional | `ctrl/PedagioController.java:34-51`; `in/pedagio/PedagioInput.java:41-75`; `in/pedagio/TrechoPedagioInput.java:30-49`; exemplo em `src/test/resources/entradas/pedagio/entrada.json` |

(*) = obrigatório por anotação de validação.

### 3.2 Base de cálculo

| Método | Caminho | Serve para | Corpo | Resposta | Código |
|---|---|---|---|---|---|
| POST | `/calculadora/base-calculo/base-calculo-unificada` | Calcula as bases RG (CBS/IBS), IS e SN de um item de NF-e/NFC-e | `anoFatoGerador`* (int), `tipoDocumento`* (só 55 ou 65), `natureza`* (`bem`/`servico`, sem diferenciar maiúsculas e minúsculas) e os componentes **no mesmo nível** (`@JsonUnwrapped`): `vProd, vFrete, vSeg, vOutro, vII, vIS, vDesc, vPIS, vCOFINS, vICMS, vICMSUFDest, vFCP, vFCPUFDest, vICMSMono, vISSQN` (todos ≥0, opcionais; nulo vale zero) | `{baseRG, baseIS, baseSN, avisos[]}` | `ctrl/BaseCalculoController.java:49-56`; `in/basecalculo/BaseCalculoUnificadaInput.java:24-38`; `in/basecalculo/ComponentesBaseCalculoInput.java:25-83`; regra de tipo em `svc/basecalculo/BaseCalculoUnificadaService.java:44-46`; vigências por componente em `in/basecalculo/enumeration/ElementoBaseCalculo.java:29-44` |
| POST | `/calculadora/base-calculo/is-mercadorias` | Base do IS de mercadorias | `anoFatoGerador`* (>0) + valores ≥0 (padrão 0): `valorBem, ajusteAcrescimos, juros, multas, encargos, freteCobrado, outrosTributos, demaisImportancias, icms, iss, cosip, ipi, descontoIncondicional, bonificacao, devolucaoVendas` | `{baseCalculo}` | `ctrl/BaseCalculoController.java:59-67`; `in/basecalculo/BaseCalculoISMercadoriasInput.java:29-94` |
| POST | `/calculadora/base-calculo/cbs-ibs-mercadorias` | Base de CBS/IBS de mercadorias | `anoFatoGerador`* (>0) + valores ≥0 (padrão 0): `valorBem, ajusteAcrescimos, juros, multas, encargos, frete, impostoSeletivo, outrosTributos, demaisImportancias, icms, iss, pis, pisImportacao, cofins, cofinsImportacao, cosip, ipi, descontoIncondicional` | `{baseCalculo}` | `ctrl/BaseCalculoController.java:70-77`; `in/basecalculo/BaseCalculoCibsInput.java:29-106` |
| POST | `/calculadora/base-calculo/base-calculo-unificada-nfse` | Bases RG e SN para NFS-e | `anoFatoGerador`*, `opSimpNac`* (1 Não optante, 2 MEI, 3 ME/EPP, 4 Pendente), `situacao`* (`comum`, `salaoParceiro`, `locacao9903`), `vServ, vDescIncond, vISSQN, vPIS, vCOFINS` (nulo vale zero), `regApIBSCBSSN` (1, 2, 3), `documentos[]` {`tpAjusteBC`* ("101" a "105", "199", "9"), `vAjusteAplic`* ≥0, `xTpAjusteBC`}, `locacao` {`pCopropriedade`*, `vTotOper`*, `vDescIncondTot`*, `somaAjustesLocImoveis`*} | `{baseRG, baseSN, avisos[], erros[]}` (HTTP 200 mesmo com erros, conforme `CHANGELOG.md` 1.4.0) | `ctrl/BaseCalculoController.java:80-88`; `in/basecalculo/BaseCalculoUnificadaNfseInput.java:27-72`; enums em `in/basecalculo/enumeration/{OpcaoSimplesNacional.java:17-20, SituacaoOperacaoNfse.java:15-22, RegimeApuracaoIbsCbsSN.java:17-19, TipoAjusteNfse.java:20-26}` |

### 3.3 NFS-e

Nenhum método deste controller usa `@Valid`, então as anotações dos DTOs não são aplicadas automaticamente.

| Método | Caminho | Serve para | Query / Corpo | Resposta | Código |
|---|---|---|---|---|---|
| POST | `/calculadora/nfse/base-calculo` | Base de CBS/IBS da NFS-e | `anoFatoGerador`, `valorServico`, `descontoIncondicional`, `vCalcReeRepRes`, `vCalcDedRedIBSCBS`, `iss`, `pis`, `cofins` | `{baseCalculo}` | `ctrl/NfseController.java:61-69`; `in/nfse/NfseBaseCalculoInput.java:27-59`; regra em `svc/nfse/NfseService.java:62-94` |
| POST | `/calculadora/nfse/indicador-operacao/validate` | Valida a combinação NBS × cClassTrib × cIndOp (× cTribNac) | `cTribNac` (4 ou 6 dígitos), `cIndOp` (6), `cClassTrib` (6), `nbs` (9), `dataOcorrenciaFatoGerador` (yyyy-MM-dd) | `{cTribNac, cIndOp, cClassTrib, nbs, dataOcorrenciaFatoGerador, valido}` | `ctrl/NfseController.java:71-80`; `in/nfse/NfseValidacaoIndicadorOperacaoInput.java:28-52`; `svc/nfse/NfseService.java:120-140` |
| GET | `/calculadora/nfse/local-operacao` | Local de fornecimento e de incidência de um cIndOp | `cIndOp`*, `dataOcorrenciaFatoGerador`* | `{cIndOp, dataOcorrenciaFatoGerador, codigoLocalFornecimento, localFornecimento, codigoLocalIncidencia, localIncidencia}` | `ctrl/NfseController.java:82-91` |
| GET | `/calculadora/nfse/indicador-operacao` | Lista indicadores de operação | `dataOcorrenciaFatoGerador`*, `nbs` (opc.) | lista de `{cIndOp, tipoOperacao, localFornecimento, codigoLocalIncidencia, localIncidencia}` | `ctrl/NfseController.java:93-99`; `out/nfse/NfseIndicadorOperacaoOutput.java` |
| GET | `/calculadora/nfse/locais-fornecimento` | Tabela de locais de fornecimento | `codigo` (opc.) | `[{codigo, descricao}]` | `ctrl/NfseController.java:101-106` |
| GET | `/calculadora/nfse/locais-incidencia` | Tabela de locais de incidência | `codigo` (opc.) | `[{codigo, descricao}]` | `ctrl/NfseController.java:108-113` |
| GET | `/calculadora/nfse/situacoes-classificacoes-tributarias` | CST e cClassTrib possíveis para uma NBS | `nbs`*, `data`* | `[{codigoSituacaoTributaria, descricaoSituacaoTributaria, codigoClassificacaoTributaria, descricaoClassificacaoTributaria}]` | `ctrl/NfseController.java:115-128` |

### 3.4 XML

| Método | Caminho | Serve para | Query / Corpo | Resposta | Código |
|---|---|---|---|---|---|
| POST | `/calculadora/xml/generate` | Gera o XML do grupo de tributação a partir da **resposta** de `/regime-geral` | `tipo`* ∈ `nfe, nfce, cte, cte-simplificado, bpe, bpe-tm, nf3e`; corpo JSON = `ROCDomain` | `application/xml` (texto) + headers de versão | `ctrl/XMLController.java:41-56` |
| GET | `/calculadora/xml/generate` | Lista os tipos aceitos na geração | — | `[{nome, mnemonico, versaoNotaTecnica}]` | `ctrl/XMLController.java:58-62` |
| POST | `/calculadora/xml/validate` | Valida XML contra o XSD | `tipo`* (inclui `nfse`), `subtipo`* ∈ `grupo`, `nota`; corpo `application/xml` | `true`, ou 422 | `ctrl/XMLController.java:64-74` |
| GET | `/calculadora/xml/validate` | Lista os tipos aceitos na validação | — | idem | `ctrl/XMLController.java:76-80` |

### 3.5 Dados abertos

Base: `/calculadora/dados-abertos`, `produces=application/json` (`ctrl/DadosAbertosController.java:58-63`). O detalhamento está na seção 5.

| Método | Caminho | Query/Path | Resposta | Linha |
|---|---|---|---|---|
| GET | `/ufs` | — | `[{sigla, nome, codigo}]` | 74-80 |
| GET | `/ufs/municipios` | `siglaUf`* | `[{codigo, nome}]` | 82-89 |
| GET | `/situacoes-tributarias/cbs-ibs` | `data`*, `siglaDfe` (opc.) | `[{id, codigo, descricao, classificacoesTributarias[]}]` | 91-98 |
| GET | `/situacoes-tributarias/is` | `data`*, `siglaDfe` (opc.) | idem, para IS | 306-313 |
| GET | `/situacoes-tributarias/imposto-seletivo` | `data`* | `[{id, codigo, descricao}]` | 194-198 |
| GET | `/classificacoes-tributarias/{idSituacaoTributaria}` | path `idSituacaoTributaria` (Long), `data`* | lista de classificações. **Obsoleto** (`@Deprecated(since="2026-01-13", forRemoval=true)`) | 109-115 |
| GET | `/classificacoes-tributarias/cbs-ibs` | `data`* | lista de classificações CBS/IBS | 158-163 |
| GET | `/classificacoes-tributarias/cbs-ibs/{cst}` | path `cst`, `data`* | lista | 128-135 |
| GET | `/classificacoes-tributarias/cbs-ibs/class-trib/{cClassTrib}` | path, `data`* | uma classificação | 138-145 |
| GET | `/classificacoes-tributarias/cbs-ibs/{siglaDfe}/{cClassTrib}` | path ×2, `data`* | `{siglaDfeInformado, validoParaSiglaDfeInformado, nomenclatura, exigeGrupoTributacaoRegular, permiteDiferimento, possibilidadeCreditoPresumido, exigeGrupoIbsCbs}` | 299-304 |
| GET | `/classificacoes-tributarias/cbs-ibs/por-atores` | `data`*, `fornecedor`, `adquirente` (Long, opc.), `siglaDfe` (opc.) | lista | 166-175 |
| GET | `/classificacoes-tributarias/imposto-seletivo` | `data`* | lista (+ `x-warning-dados-simulados`) | 178-183 |
| GET | `/classificacoes-tributarias/imposto-seletivo/{cst}` | path `cst`, `data`* | lista | 118-125 |
| GET | `/classificacoes-tributarias/is/class-trib/{cClassTrib}` | path, `data`* | uma classificação | 148-155 |
| GET | `/classificacoes-tributarias/nbs` | `nbs`*, `data`* | `["cClassTrib", ...]` | 186-191 |
| GET | `/classificacoes-tributarias/nbs-aplicavel` | `cClassTrib`*, `nbs`*, `dataOcorrenciaFatoGerador`* | `{cClassTrib, nbs, dataOcorrenciaFatoGerador, valido}` | 413-421 |
| GET | `/classificacoes-tributarias/ncm-aplicavel` | `cClassTrib`*, `ncm`*, `dataOcorrenciaFatoGerador`* | `{cClassTrib, ncm, dataOcorrenciaFatoGerador, valido}` | 424-432 |
| GET | `/ncm` | `ncm`*, `data`* | `{tributadoPeloImpostoSeletivo, temAliquotaAdValorem, temAliquotaAdRem, aliquotaAdValorem, aliquotaAdRem, capitulo, posicao, subposicao, item, subitem, unidade}` | 201-208 |
| GET | `/ncm/vigentes` | `data`* | `[{ncm, descricao}]` (só NCM de 8 dígitos) | 210-241 |
| GET | `/nbs` | `nbs`*, `data`* | `{tributadoPeloImpostoSeletivo, temAliquotaAdValorem, aliquotaAdValorem, capitulo, posicao, subposicao1, subposicao2, item}` | 244-251 |
| GET | `/nbs/lista` | `data`* | `[{codigo, descricao}]` | 254-258 |
| GET | `/nbs-aplicaveis` | `cClassTrib`*, `data`* | `[{codigo, descricao}]` | 261-265 |
| GET | `/fundamentacoes-legais` | `data`* | `[{codigoClassificacaoTributaria, descricaoClassificacaoTributaria, codigoSituacaoTributaria, descricaoSituacaoTributaria, conjuntoTributo, texto, textoCurto, referenciaNormativa}]` | 268-272 |
| GET | `/aliquota-uniao` | `data`* | `{aliquotaReferencia, aliquotaPropria, formaAplicacao}` | 275-280 |
| GET | `/aliquota-uf` | `codigoUf`* (Long, código IBGE da UF), `data`* | idem | 283-288 |
| GET | `/aliquota-municipio` | `codigoMunicipio`* (Long, IBGE), `data`* | idem | 291-296 |
| GET | `/dfe/grupos` | `data` (opc.) | `[{id, titulo, ordem, tipos[{codigo, titulo, descricao, modelo, ordem}]}]` | 315-321 |
| GET | `/ator/grupos` | `data`*, `papel` (opc.: `FORNECEDOR`/`ADQUIRENTE`) | `[{id, descricao, ordem, atores[{id, descricao, ordem}]}]` | 378-386 |
| GET | `/nomenclatura/{siglaDfe}/{cClassTrib}` | path ×2, `data`* | `{siglaDfe, cClassTrib, data, nomenclatura, obrigatorio, ncmOpcional, nbsOpcional}` | 369-375 |
| GET | `/versao` | — | `{versaoApp, descricaoVersaoApp, versaoDb, descricaoVersaoDb, dataVersaoDb, ambiente}` | 324-342 |
| GET | `/redutores-compra-governamental` | — | `[{valor, inicioVigencia, fimVigencia}]` | 345-350 |
| GET | `/transferencias-cbs` | — | idem | 353-358 |
| GET | `/transferencias-ibs` | — | idem | 361-366 |

A classificação de CBS/IBS ou IS (`out/dadosabertos/ClassificacaoTributariaDadosAbertosOutput.java`) tem estes campos: `codigo, descricao, tipoAliquota, nomenclatura, descricaoTratamentoTributario, incompativelComSuspensao, exigeGrupoDesoneracao, possuiPercentualReducao, indicaApropriacaoCreditoAdquirenteCbs/Ibs, indicaCreditoPresumidoFornecedor/Adquirente, creditoOperacaoAntecedente, percentualReducaoCbs/IbsUf/IbsMun, tipoReceitaBrutaSimplesNacional, tiposDfeClassificacao[{tipo, sigla, descricao}], dataAtualizacao`.

### 3.6 Fora do prefixo `/calculadora` e ocultos

| Método | Caminho | Observação | Código |
|---|---|---|---|
| GET | `/api/versao/status` | Só no perfil `offline`. Compara a versão local com a remota. Resposta: `{aplicacaoAtualizada, dbAtualizada, dataDbAtualizada, versaoAplicacaoLocal, versaoAplicacaoRemota, versaoDbLocal, versaoDbRemota, dataDbLocal, dataDbRemota}`. Depende de internet. | `ctrl/VersaoOfflineController.java:15-25`; `out/versaooffline/VersaoOfflineOutput.java` |
| GET | `/api/calculadora/download/url` | `@Hidden` (não aparece no Swagger). `platform`*. Devolve `{downloadUrl}` ou 204. Precisa de `application.download.platforms`, que não está no `yml` do repositório. | `ctrl/DownloadController.java:25-55`; `cfg/download/DownloadPlatformProperties.java:23-43` |
| GET | `:9101/health`, `:9101/metrics` | Actuator e Prometheus | `yml:276-285` |

---

## 4. `POST /calculadora/regime-geral` e `POST /calculadora/observabilidade/regime-geral`

As duas rotas recebem o **mesmo** DTO, `OperacaoInput`. Diferenças:
- `/regime-geral` valida com `@Valid` (`ctrl/CalculadoraTributoController.java:45`). Erro de anotação dá **400**; erro de regra de negócio dá 422/404 e derruba a operação inteira.
- `/observabilidade` não usa `@Valid` (`ctrl/ObservabilidadeController.java:44`). Ela valida os campos globais manualmente e, se houver erro, responde 422 com a lista (`svc/ObservabilidadeService.java:57-61,186-208`). UF, município e tpDoc com erro também dão 422 (`:65-83`). Cada item é validado e calculado à parte, em threads virtuais (`:88-104,139-184`).

### 4.1 Entrada: operação (`in/OperacaoInput.java`)

O JSON é lido pelo nome do campo Java (`@JsonAutoDetect(fieldVisibility=ANY)` em `api/model/SerializationVisibility.java:12`). Por isso `cClassTrib`, `gCompraGov` etc. são escritos exatamente assim.

| Campo | Tipo | Obrigatório (código) | Regras | Significado fiscal | Linha |
|---|---|---|---|---|---|
| `id` | string | **Sim** (`@NotNull`) | — | Identificador do ROC (Registro de Operação de Consumo); livre | 34-36 |
| `versao` | string | **Sim** (`@NotNull`) | — | Versão do ROC; livre | 38-40 |
| `dhFatoGerador` | data-hora | **Sim, na prática.** Sem anotação, mas sem ele (e sem `dataHoraEmissao`) ocorre `DataFatoGeradorNaoInformadaException` (REG-021, HTTP 400) | Formato obrigatório `yyyy-MM-dd'T'HH:mm:ssXXX`, com offset (`-03:00`) ou `Z`. Sem milissegundos. | Data do fato gerador. Define vigências, alíquotas e o ano (antes de 2027 ou a partir de 2027) | 42-43, 80-87; formato em `cfg/serializer/OffsetDateTimeCustomDeserializer.java:120-122` |
| `dataHoraEmissao` | data-hora | Não (obsoleto, `forRemoval`) | Mesmo formato | Usado só quando `dhFatoGerador` é nulo | 48-50, 83-85 |
| `municipio` | inteiro | **Sim** (`@NotNull`) | `@Min(0) @Max(9999999)` | Código IBGE do município (7 dígitos). Precisa existir na tabela `MUNICIPIO` (REG-019) | 52-56 |
| `uf` | string | Não | `@Size(2,2)` | Sigla da UF. Se ausente, é **deduzida do município**. Se informada e divergente, dá REG-018 | 58-60; `svc/CalculadoraService.java:40-44` |
| `tpDoc` | inteiro | Não | `@Min(1) @Max(999)` | Modelo do DF-e (55 NF-e, 65 NFC-e...). Se informado: precisa existir e estar vigente (REG-028), o cClassTrib precisa ter vínculo com o documento (REG-029) e a exigência de NCM/NBS passa a seguir o documento (REG-030/031/033). Tipos sem tratamento (ex.: NFe ABI 77, DERE 94) dão CAL-007 | 62-65; `svc/TipoDfeService.java:40-54`; `CHANGELOG.md` 1.5.0 |
| `gCompraGov` | objeto | Não | `@Valid` | Compra governamental (redutor) | 67-69 |
| `gCompraGov.tpEnteGov` | inteiro | **Sim** se houver o grupo (`@NotNull`) | 1 União, 2 Estado, 3 DF, 4 Município, 5 Consórcio Público, 6 Comitê Gestor do IBS | Tipo de ente comprador | `in/CompraGovernamentalInput.java:22-23`; `in/calculadora/enumeration/TipoEnteGovernamental.java:30-65` |
| `gCompraGov.tpOperGov` | inteiro | Não (o `@NotNull` está comentado) | 1 a 5 (ver o enum) | Tipo de operação com o ente | `in/CompraGovernamentalInput.java:25-26`; `.../TipoOperacaoGovernamental.java:28-32` |
| `itens` | lista | **Sim** (`@NotEmpty`) | `@Valid` | Itens da operação | 71-74 |

### 4.2 Entrada: item (`in/ItemOperacaoInput.java`)

| Campo | Tipo | Obrigatório | Regras | Significado fiscal | Linha |
|---|---|---|---|---|---|
| `numero` | inteiro | **Sim** | 1..9999999 | Número do item (vira `nObj` na resposta) | 38-43 |
| `ncm` | string | Não (esquema) | Não pode vir junto com `nbs` (REG-001). Precisa existir na data (REG-002). A incidência de IS só é consultada com 8 dígitos | NCM do bem | 45-46; `svc/ProcessamentoItemService.java:606-620,493` |
| `nbs` | string | Não (esquema) | Precisa existir na data (REG-003). IS só é consultado com 9 dígitos | NBS do serviço | 48-49; `ProcessamentoItemService.java:497` |
| `cst` | string | **Sim** | 3 dígitos numéricos | CST de IBS/CBS. Precisa existir para a CBS na data (REG-004) | 51-55; `ProcessamentoItemService.java:122` |
| `cClassTrib` | string | **Sim** | 6 dígitos numéricos | Classificação tributária (tabela cClassTrib). Precisa existir (REG-005) e ser compatível com o CST (REG-006, ver ressalva na seção 9) e com o NCM/NBS dos anexos (REG-011/012) | 57-61; `ProcessamentoItemService.java:160-223` |
| `baseCalculo` | decimal | **Condicional** | ≥0, até 13 inteiros e 2 decimais | Base de CBS/IBS. Obrigatória se não houver `impostoSeletivo` nem `gComponentesBC` (REG-025). Com IS: se ausente, é derivada como `BC(IS) + impostoInformado`; se presente, precisa bater com essa soma (REG-026) ou não pode ser menor que BC(IS) (REG-027) | 63-70; `ProcessamentoItemService.java:394-425` |
| `quantidade` | decimal | Não | até 11 inteiros e 4 decimais; se informada, precisa ser >0 | Se ausente, vira **1** | 72-74; `ProcessamentoItemService.java:98,444-446` |
| `unidade` | string | Não | — | Se ausente, vira **"UN"** | 76-77; `ProcessamentoItemService.java:99` |
| `impostoSeletivo` | objeto | Condicional | `@Valid` | Obrigatório quando o NCM/NBS tem alíquota de IS (REG-013). Se o NCM/NBS não tem IS, o grupo é **ignorado** (a exceção REG-014 está comentada) | 79-81; `ProcessamentoItemService.java:255-271` |
| `impostoSeletivo.cst` | string | **Sim** no grupo | 3 dígitos | CST do IS (tributo id 1) | `in/ImpostoSeletivoInput.java:36-40` |
| `impostoSeletivo.cClassTrib` | string | **Sim** no grupo | 6 dígitos | cClassTrib do IS | `in/ImpostoSeletivoInput.java:42-46` |
| `impostoSeletivo.baseCalculo` | decimal | **Sim** no grupo (com `gComponentesBC` pode ser calculada) | ≥0, 13,2 | Base do IS | `in/ImpostoSeletivoInput.java:48-52` |
| `impostoSeletivo.quantidade` / `.unidade` | decimal / string | Obrigatórios quando há alíquota ad rem (REG-023) | quantidade >0 | Quantidade tributável e unidade do IS | `in/ImpostoSeletivoInput.java:54-60`; `ProcessamentoItemService.java:429-438,515-518` |
| `impostoSeletivo.impostoInformado` | decimal | Não | ≥0, 13,2; se ausente, vale 0 | IS informado pelo contribuinte (entra na base de CBS/IBS) | `in/ImpostoSeletivoInput.java:62-70` |
| `tributacaoRegular` | objeto `{cst*, cClassTrib*}` | Condicional | 3 e 6 dígitos | Exigido quando o tratamento do cClassTrib "exige grupo de desoneração" (REG-009). O cálculo regular usa então esse CST/cClassTrib. Se o cClassTrib regular for incompatível com suspensão, dá REG-010 | 83-85; `in/TributacaoRegularInput.java:27-37`; `ProcessamentoItemService.java:170-199` |
| `gComponentesBC` | objeto | Não | mesmos campos de `ComponentesBaseCalculoInput` (seção 3.2) | Calcula a BC a partir de vProd, frete etc. ou confere a BC declarada (REG-034). **Exige `tpDoc` 55 ou 65** na operação (senão REG-024 / HTTP 400) | 87-89; `ProcessamentoItemService.java:106-117,338-377`; `BaseCalculoUnificadaService.java:44-46` |
| `aliquotasNominais` | objeto | Condicional | `cbs`, `ibsEstadual`, `ibsMunicipal` (≥0, ≤100, 3 inteiros e 4 decimais), `impostoSeletivo{adValorem (≤100), adRem (≥0)}` | **Proibido** se o fato gerador é antes de 2027 (REG-036). **Obrigatório** (cbs + ibsEstadual + ibsMunicipal) a partir de 2027 **se o CST exige o grupo IBS/CBS** (REG-037). As alíquotas de IS só valem se o grupo `impostoSeletivo` foi enviado | 91-93; `in/AliquotasNominaisInput.java:19-39`; `in/AliquotasNominaisImpostoSeletivo.java:19-27`; `ProcessamentoItemService.java:455-485,567-577` |

**Observações**
- Campos desconhecidos no JSON são **ignorados em silêncio** (`fail-on-unknown-properties: false`, `yml:50`). Um nome de campo digitado errado não gera erro: o campo simplesmente some.
- Percentuais (`aliquotasNominais.*`) são números em %: `8.8` significa 8,8% (`in/AliquotasNominaisInput.java:22`).

### 4.3 Saída

**`POST /regime-geral`** devolve `ROCDomain` (`roc/ROCDomain.java:24-30`):
```
{ "oper": { "gCompraGov": {tpEnteGov, pRedutor, tpOperGov} }?,          // roc/OperacaoConsumoDomain, CompraGovernamentalDomain:26-35
  "objetos": [ { "nObj", "tribCalc": { "IS"?, "IBSCBS"? }, "calculoSimulado": bool } ],   // roc/ObjetoDomain.java:29-38
  "total": { "tribCalc": { "ISTot"?: {vIS}, "IBSCBSTot": {...} } } }   // roc/ValoresTotaisDomain, TributosTotaisDomain:22-29
```
- `IBSCBS` (`roc/IBSCBSDomain.java:32-66`): `CST, cClassTrib, indDoacao?, gIBSCBS, gIBSCBSMono?, gTransfCred?, gAjusteCompet?, gEstornoCred?, gCredPresOper?, gCredPresIBSZFM?`.
- `gIBSCBS` (`roc/GrupoIBSCBSDomain.java:30-54`): `vBC, gIBSUF, gIBSMun, vIBS, gCBS, gTribRegular?, gTribCompraGov?`.
  - `gIBSUF` = `{pIBSUF, gDif?, gDevTrib?, gRed?{pRedAliq, pAliqEfet}, vIBSUF, memoriaCalculo}`. `gIBSMun` e `gCBS` têm o mesmo formato com `pIBSMun/vIBSMun` e `pCBS/vCBS` (`roc/IBSUFDomain.java:27`, `IBSMunDomain.java:27`, `CBSDomain.java:28`).
  - `gTribRegular` = `{CSTReg, cClassTribReg, pAliqEfetRegIBSUF, vTribRegIBSUF, pAliqEfetRegIBSMun, vTribRegIBSMun, pAliqEfetRegCBS, vTribRegCBS}` (`roc/TributacaoRegularDomain.java:30-69`).
- `IS` (`roc/ImpostoSeletivoDomain.java:34-75`): `CSTIS, cClassTribIS, vBCIS, pIS, pISEspec (obsoleto), adRemIS, uTrib, qTrib, vIS, memoriaCalculo`.
- `IBSCBSTot` (`roc/IBSCBSTotalDomain.java:28-45`): `vBCIBSCBS`, `gIBS{gIBSUF{vDif, vDevTrib, vIBSUF}, gIBSMun{...}, vIBS, vCredPres, vCredPresCondSus}`, `gCBS{vDif, vDevTrib, vCBS, vCredPres, vCredPresCondSus}`, `gMono`, `gEstornoCred?`.
- **Valores monetários e percentuais saem como STRING** (ex.: `"200.00"`), via serializers `gen.writeString(...)` (`cfg/serializer/BigDecimalTDec1302Serializer.java:29`, `BigDecimalTDec0302_04Serializer.java:28`, `BigDecimalTDec1104OpRTCSerializer.java:35`). Em Python, converta com `Decimal(...)`.
- `memoriaCalculo` é um texto explicativo, ligado por `application.memoriacalculo.enabled: true` (`yml:11-12`; `svc/MemoriaCalculoService.java:37`).
- Nulos são omitidos (`default-property-inclusion: NON_NULL`, `yml:52`).
- Headers de resposta:
  - `X-CALC-APP-VERSION` e `X-CALC-DB-VERSION` (`svc/VersaoAplicacaoService.java:27-31`).
  - `x-warning-dados-simulados`: código 1 a 6 (`domain/model/enumeration/TipoWarningDadosSimulados.java:19-24`). Os significados estão em `api/openapi/controller/CalculadoraTributoControllerOpenApi.java:34-43`. Ver a seção 8 sobre quais valores de fato saem.

**`POST /observabilidade/regime-geral`** devolve `ObservabilidadeROCDomain` (`roc/ObservabilidadeROCDomain.java:24-30`). Formato igual ao anterior, com estas diferenças:
- Cada objeto é `{nObj, estadoItem, tribCalc?, erros?[]}` (`roc/ObservabilidadeItemDomain.java:25-31`).
- `estadoItem` ∈ `CALCULADO, NAO_IMPLEMENTADO, INCONSISTENCIA_ENTRADA, FALHA_TECNICA, CALCULO_SIMULADO` (`domain/model/enumeration/EstadoItemEnum.java:36-42`). É `CALCULO_SIMULADO` quando o item trouxe `aliquotasNominais` (`svc/ObservabilidadeService.java:172`).
- Cada erro é `{type, title, code, pointer, detail}` (`exh/dto/ErroDetalhe.java`).
- O `total` soma os itens `CALCULADO` **e** `CALCULO_SIMULADO`. Se nenhum item for calculado, o `total` é nulo (`ObservabilidadeService.java:106-115`).
- Não existe o campo `calculoSimulado` por item: ele só existe em `ObjetoDomain`.

### 4.4 Exemplo real 1: `/regime-geral` com request e response validados por teste (2027, compra governamental)

Request: `src/test/resources/entradas/calculoscorretos/compras-governamentais/testes/cenario_01_uniao_input.json`
```json
{
  "id": "6194602ea71cbf9431c236de4409d920",
  "versao": "0.0.1",
  "dhFatoGerador": "2027-01-01T09:50:05-03:00",
  "municipio": 4314902,
  "uf": "RS",
  "gCompraGov": {
    "tpEnteGov": 1,
    "tpOperGov": 1
  },
  "itens": [
    {
      "numero": 1,
      "ncm": "10063011",
      "cst": "000",
      "cClassTrib": "000001",
      "baseCalculo": 200,
      "quantidade": 1,
      "unidade": "LT",
      "aliquotasNominais": {
        "cbs": 8.4,
        "ibsEstadual": 0.05,
        "ibsMunicipal": 0.05
      }
    }
  ]
}
```
Response esperada: `.../cenario_01_uniao_output_regime_geral.json`, comparada com `content().json(...)`, que é uma comparação não estrita (`src/test/java/br/gov/serpro/rtc/testesintegracao/calculoscorretos/comprasgovernamentais/CompraGovControllerArquivoTest.java:28,34-45,61`). Cópia literal:
```json
{
  "oper" : { "gCompraGov" : { "tpEnteGov" : 1, "pRedutor" : "0.00", "tpOperGov" : 1 } },
  "objetos" : [ {
    "nObj" : 1,
    "tribCalc" : {
      "IBSCBS" : {
        "CST" : "000",
        "cClassTrib" : "000001",
        "gIBSCBS" : {
          "vBC" : "200.00",
          "gIBSUF" : { "pIBSUF" : "0.05", "gRed" : { "pRedAliq" : "0.00", "pAliqEfet" : "0.00" }, "vIBSUF" : "0.00",
            "memoriaCalculo" : "Operação de consumo com enquadramento legal em LC 214/2025, tributada conforme Tributação integral. A base de cálculo utilizada é de R$ 200.00000000, com alíquota de 0.050000%." },
          "gIBSMun" : { "pIBSMun" : "0.05", "gRed" : { "pRedAliq" : "0.00", "pAliqEfet" : "0.00" }, "vIBSMun" : "0.00",
            "memoriaCalculo" : "Operação de consumo com enquadramento legal em LC 214/2025, tributada conforme Tributação integral. A base de cálculo utilizada é de R$ 200.00000000, com alíquota de 0.050000%." },
          "vIBS" : "0.00",
          "gCBS" : { "pCBS" : "8.40", "gRed" : { "pRedAliq" : "0.00", "pAliqEfet" : "8.50" }, "vCBS" : "17.00",
            "memoriaCalculo" : "Operação de consumo com enquadramento legal em LC 214/2025, tributada conforme Tributação integral. A base de cálculo utilizada é de R$ 200.00000000, com alíquota de 8.400000%." },
          "gTribCompraGov" : { "pAliqIBSUF" : "0.05", "vTribIBSUF" : "0.10", "pAliqIBSMun" : "0.05", "vTribIBSMun" : "0.10", "pAliqCBS" : "8.40", "vTribCBS" : "16.80" }
        }
      }
    },
    "calculoSimulado" : true
  } ],
  "total" : {
    "tribCalc" : {
      "IBSCBSTot" : {
        "vBCIBSCBS" : "200.00",
        "gIBS" : {
          "gIBSUF" : { "vDif" : "0.00", "vDevTrib" : "0.00", "vIBSUF" : "0.00" },
          "gIBSMun" : { "vDif" : "0.00", "vDevTrib" : "0.00", "vIBSMun" : "0.00" },
          "vIBS" : "0.00", "vCredPres" : "0.00", "vCredPresCondSus" : "0.00"
        },
        "gCBS" : { "vDif" : "0.00", "vDevTrib" : "0.00", "vCBS" : "17.00", "vCredPres" : "0.00", "vCredPresCondSus" : "0.00" },
        "gMono" : { "vIBSMono" : "0.00", "vCBSMono" : "0.00", "vIBSMonoReten" : "0.00", "vCBSMonoReten" : "0.00", "vIBSMonoRet" : "0.00", "vCBSMonoRet" : "0.00" }
      }
    }
  }
}
```
(Só a indentação foi compactada.) Nota factual: neste cenário da União, o efeito da compra governamental aparece como IBS zerado e CBS com alíquota efetiva de 8,50% (`pAliqEfet`), enquanto `gTribCompraGov` traz os valores da tributação "cheia". `pRedutor` sai `0.00`.

### 4.5 Exemplo real 2: cálculo em 2026 (alíquotas do banco, sem `aliquotasNominais`)

Request: `src/test/resources/entradas/calculoscorretos/Teste_000001_1.json`. Este exemplo usa o campo obsoleto `dataHoraEmissao`; em material novo, troque por `dhFatoGerador`.
```json
{ "id": "6194602ea71cbf9431c236de4409d920", "versao": "0.0.1",
  "dataHoraEmissao": "2026-01-01T09:50:05-03:00", "municipio": 4314902, "uf": "RS",
  "itens": [ { "numero": 1, "ncm": "24021000", "cst": "000", "cClassTrib": "000001",
               "baseCalculo": 200, "quantidade": 1, "unidade": "VN" } ] }
```
O teste confere os seguintes valores (não há arquivo de resposta) em `src/test/java/br/gov/serpro/rtc/testesintegracao/calculoscorretos/cbsibs/cclasstrib_000001/Teste_000001_1.java:53-75`:

| Tributo | Alíquota | Valor |
|---|---|---|
| Base de CBS/IBS | — | 200.00 |
| CBS | 0.90% | 1.80 |
| IBS UF | 0.10% | 0.20 |
| IBS Município | 0 | 0 |

Esses números batem com as alíquotas de referência de 2026 do baseline (`flyway/sql/criacao/B0001__sistema_tributario_completo.sql:36269-36290`: 0,90 / 0,10 / 0,00).

### 4.6 Exemplo de observabilidade

O exemplo completo (4 itens, um deles com erro REG-011) está em `docs/exemplos.md:9-89`. A resposta documentada ali é **resumida** (`"...": "..."`).

Testes com pares request/response completos da observabilidade:
- `.../compras-governamentais/testes/cenario_0X_*_output_observabilidade.json`, usados por `CompraGovControllerComObservabilidadeArquivoTest.java`.
- `src/test/resources/entradas/calculoscorretos/observabilidade/entrada*.json`.

---

## 5. Dados de referência (`/dados-abertos/...`)

Todos leem o SQLite gerado pelo Flyway. Tabelas, conforme as entidades `@Table` em `domain/model/entity/*.java` e as consultas em `domain/repository/*.java`:

| Endpoint | O que devolve | Parâmetros | Tabelas de origem |
|---|---|---|---|
| `/ufs`, `/ufs/municipios` | UFs (sigla, nome, código IBGE) e municípios (código IBGE, nome) | `siglaUf` | `UF`, `MUNICIPIO` |
| `/situacoes-tributarias/cbs-ibs`, `/situacoes-tributarias/is` | CSTs com as classificações aninhadas, filtráveis por DF-e | `data`, `siglaDfe` | `SITUACAO_TRIBUTARIA`, `TRIBUTO_SITUACAO_TRIBUTARIA`, `CLASSIFICACAO_TRIBUTARIA`, `TIPO_DFE`, `TIPO_DFE_CLASSIFICACAO` (`TipoDfeClassificacaoRepository`; `svc/dadosabertos/DadosAbertosService.java:606-622`) |
| `/situacoes-tributarias/imposto-seletivo` | CSTs do IS (tributo id 1) | `data` | `SITUACAO_TRIBUTARIA` (`DadosAbertosService.java:145`; `ctrl/DadosAbertosController.java:197`) |
| `/classificacoes-tributarias/...` | cClassTrib com indicadores (redução, crédito presumido, apropriação de crédito, exige tributação regular, tipos de DF-e etc.) | `data`, `cst`, `cClassTrib`, `siglaDfe`, `fornecedor`/`adquirente` | `CLASSIFICACAO_TRIBUTARIA`, `TRATAMENTO_CLASSIFICACAO`, `TRATAMENTO_TRIBUTARIO`, `PERCENTUAL_REDUCAO`, `TIPO_DFE_CLASSIFICACAO`, `ATOR_CLASSIFICACAO` (`ClassificacaoTributariaRepository`) |
| `/classificacoes-tributarias/ncm-aplicavel` e `/nbs-aplicavel` | Se um NCM/NBS está no anexo da cClassTrib (`valido`) | `cClassTrib`, `ncm`/`nbs`, `dataOcorrenciaFatoGerador` | `NCM_APLICAVEL`, `EXCECAO_NCM_APLICAVEL`, `NBS_APLICAVEL`, `EXCECAO_NBS_APLICAVEL` (`DadosAbertosService.java:756-800`) |
| `/classificacoes-tributarias/nbs`, `/nbs-aplicaveis` | cClassTribs aplicáveis a uma NBS e NBSs aplicáveis a uma cClassTrib | idem | `NBS_APLICAVEL`, `NBS` (`DadosAbertosService.java:708-745`) |
| `/ncm` | Hierarquia descritiva do NCM (capítulo a subitem) e incidência/alíquota de IS | `ncm`, `data` | `NCM`, `ALIQUOTA_AD_VALOREM(_PRODUTO)`, `ALIQUOTA_AD_REM(_PRODUTO)` (`DadosAbertosService.java:216-240`) |
| `/ncm/vigentes` | NCMs de 8 dígitos vigentes | `data` | `NCM` |
| `/nbs`, `/nbs/lista` | Hierarquia da NBS e incidência de IS; lista de NBS | `nbs`, `data` | `NBS`, `ALIQUOTA_AD_VALOREM_SERVICO` (`DadosAbertosService.java:263-302`) |
| `/fundamentacoes-legais` | Texto legal por cClassTrib e CST | `data` | `FUNDAMENTACAO_CLASSIFICACAO`, `FUNDAMENTACAO_LEGAL` |
| `/aliquota-uniao`, `/aliquota-uf`, `/aliquota-municipio` | `aliquotaReferencia`, `aliquotaPropria`, `formaAplicacao` para CBS (tributo 2), IBS UF (3) e IBS Mun (4) | `data`; `codigoUf` ou `codigoMunicipio` (IBGE) | `ALIQUOTA_PADRAO`, `ALIQUOTA_REFERENCIA` (`DadosAbertosService.java:521-529`; `ctrl/DadosAbertosController.java:278,286,294`). **Só há dados para 2026**: a migração `V0053` apaga as alíquotas de referência e ad valorem de CBS/IBS com início após 31/12/2026 (`flyway/sql/manutencao/V0053__ajustes_aliquotas.sql`). A partir de 2027 a consulta dá 404 (`AliquotaNaoEncontradaException`, `svc/AliquotaPadraoService.java:28`; `docs/exemplos.md:156`) |
| `/dfe/grupos` | Tipos de DF-e agrupados (código/modelo, título) | `data` (opc.) | `GRUPO_DFE`, `TIPO_DFE` |
| `/ator/grupos` | Grupos de atores (fornecedor/adquirente) | `data`, `papel` | `GRUPO_ATOR`, `ATOR`, `ATOR_CLASSIFICACAO` |
| `/nomenclatura/{siglaDfe}/{cClassTrib}` | Se o DF-e exige NCM, NBS ou nenhum para a cClassTrib | `data` | `NomenclaturaService` (`DadosAbertosService.java:862`) |
| `/redutores-compra-governamental` | Percentuais de redutor com vigência | — | `REDUTOR_COMPRA_GOVERNAMENTAL` |
| `/transferencias-cbs` | Percentuais com vigência | — | `TRANSFERENCIA_CBS_ENTE_GOV` |
| `/transferencias-ibs` | **Valores fixos no código**, não vêm do banco: 0 em 2026 e 100 a partir de 01/01/2027 | — | `DadosAbertosService.java:690-706` |
| `/versao` | Versão da app e do banco (última linha de `VERSAO_BASE_DADO`; a última migração é `V0059`) | — | `VERSAO_BASE_DADO`; `flyway/sql/manutencao/V0059__habilitacao_820.sql:10-13` |

Detalhes de cache e headers:
- Vários desses endpoints devolvem `Cache-Control: public, max-age=3600` (`ctrl/DadosAbertosController.java:65,392-394,419,430`).
- `/ncm`, `/nbs` (quando há IS), `/classificacoes-tributarias/imposto-seletivo` e `/aliquota-*` podem trazer `x-warning-dados-simulados: 1` para datas a partir de 2027 (`DadosAbertosController.java:403-410`; `DadosAbertosService.java:746-754`).
- No servidor, os dados ficam em cache Caffeine por 1 dia (`yml:113-274`). Trocar o `.db` exige reiniciar a aplicação (ADR008).

---

## 6. Geração e validação de XML

- **Tipos** (`api/model/xml/enumeration/TipoDocumento.java:20-27`):

| `tipo` | Nome | Versão da NT | Gera | Valida |
|---|---|---|---|---|
| `nfe` | NFe | v1.36 | sim | sim |
| `nfce` | NFCe | v1.36 | sim | sim |
| `nfse` | NFSe | v1.01.03 - NT004 | **não** | sim |
| `cte` | CTe | v1.14a | sim | sim |
| `cte-simplificado` | CTe Simplificado | v1.14a | sim | sim |
| `bpe` | BPe | v1.14a | sim | sim |
| `bpe-tm` | BPeTM | v1.14a | sim | sim |
| `nf3e` | NF3E | v1.14a | sim | sim |

- O mnemônico é aceito sem diferenciar maiúsculas e minúsculas (`TipoDocumento.java:41-51`; conversor em `api/model/xml/converter/TipoDocumentoConverter.java`).
- **Subtipos de validação** (`api/model/xml/enumeration/TipoXml.java:84-85`; conversor `TipoXmlConverter.java:141-145`):
  - `grupo` usa `grupo.xsd` e valida só os grupos de tributação.
  - `nota` usa `nota.xsd` e valida o documento completo.
  - Os XSD ficam em `src/main/resources/xml/<tipo>/{grupo.xsd, nota.xsd, originais/}`.
- **Geração**: o corpo é o JSON `ROCDomain`, ou seja, a resposta de `/regime-geral` e não a da observabilidade (`docs/exemplos.md:164`). Cada tipo tem um serviço próprio (`svc/xml/*XmlService.java`). Pedir um tipo sem geração dá `IllegalArgumentException` (`svc/xml/XmlService.java:66-83`).
- **Validação**: devolve `true` se o XML é válido. Se não, `ErroXmlException` com "Erro na linha X, coluna Y: ..." e HTTP 422 (`svc/xml/XmlService.java:43-63`; `ErroXmlException extends ValidacaoException`).
- Exemplos de XML válidos: `src/test/resources/xml/<tipo>/valido/{grupo,nota}/*.xml`. A entrada JSON para geração está em `src/test/resources/entradas/xml/entrada.json`.

---

## 7. Tratamento de erros

**Formato do corpo**: `ProblemDetail` (RFC 7807/9457) com `type, title, status, detail, instance, timestamp` (`exh/ApiExceptionHandler.java:166-173`). Na observabilidade, um erro global vem com `title: "Erros no processamento do cálculo"` e a propriedade `errors: [{type, title, code, pointer, detail}]` (`exh/ObservabilidadeExceptionHandler.java:29-44`).

**Códigos HTTP** (`exh/ApiExceptionHandler.java` + hierarquia das exceções):

| HTTP | Quando | Linha |
|---|---|---|
| 400 | JSON malformado ou data em formato inválido (a mensagem traz o formato esperado) | `ApiExceptionHandler.java:64-71`; `cfg/serializer/GenericCustomDeserializer.java:190-207` |
| 400 | Falha de `@Valid` (`MethodArgumentNotValidException`), com `title "Campos inválidos."` | `ApiExceptionHandler.java:81-99` |
| 400 | Parâmetro de query com tipo errado (ex.: `data=01/01/2027`, `tipo=xyz`) | `ApiExceptionHandler.java:73-79` |
| 400 | `CampoInvalidoException`: inclui fato gerador ausente (REG-021) e `tpDoc` diferente de 55/65 com `gComponentesBC` | `:119-124` |
| 400 | `EstruturaInconsistenteException` | `:142-152` |
| 404 | `EntidadeNaoEncontradaException`: NCM/NBS/CST/cClassTrib/município/UF/alíquota não encontrados | `:126-132` |
| 422 | `ValidacaoException`: regras de negócio (REG-001, 006, 009 a 016, 018, 022 a 037, CAL-005 a 008, erro de XML) | `:101-106` |
| 422 | Observabilidade: erro global (campos da operação, UF, município, tpDoc) | `ObservabilidadeExceptionHandler.java:31` |
| 200 | Observabilidade com itens em erro (ver `estadoItem`) | `docs/exemplos.md:91` |
| 500 | Qualquer outra exceção | `:154-164` |

**Catálogo de códigos**: `exh/enumeration/ProblemType.java:80-357` (REG e CAL) e `exh/enumeration/CodigoValidacao.java:18-65` (VAL). Pode ser consultado em `GET /calculadora/observabilidade/erros?codigo=...` (`svc/ErroService.java:89-102`).

| Código | Título (resumo) | Estado na observabilidade |
|---|---|---|
| REG-001 | NCM e NBS informadas ao mesmo tempo | INCONSISTENCIA_ENTRADA |
| REG-002 / 003 | NCM / NBS não encontrada na data | idem |
| REG-004 | CST não encontrado | idem |
| REG-005 | cClassTrib não encontrada | idem |
| REG-006 | cClassTrib não vinculada ao CST | idem |
| REG-007 | Erro de nomenclatura | idem |
| REG-008 | Tratamento de classificação não encontrado | idem |
| REG-009 / 010 | Grupo de tributação regular não informado / incompatível com suspensão | idem |
| REG-011 / 012 | NCM / NBS não vinculada à cClassTrib | idem |
| REG-013 / 014 | Dados de IS não informados / informados indevidamente | idem |
| REG-015 / 016 | NCM / NBS incompleta | idem |
| REG-018 / 019 / 020 | Município fora da UF / município não encontrado / UF não encontrada | idem |
| REG-021 | Data do fato gerador não informada | idem |
| REG-022 | Grupo de tributação regular informado indevidamente | idem |
| REG-023 | Erro genérico de validação (ex.: quantidade/unidade de IS ad rem) | idem |
| REG-024 | Campo inválido | idem |
| REG-025 / 026 / 027 | Base de cálculo não informada / inconsistente com BC(IS)+IS / menor que BC(IS) | idem |
| REG-028 a 033 | tpDoc: não encontrado / cClassTrib sem vínculo / nomenclatura incompatível / não permitida / IS não admitido / nomenclatura obrigatória | idem |
| REG-034 | BC diferente da calculada pelos componentes | idem |
| REG-035 | Alíquota de IS não definida e não informada | idem |
| REG-036 / 037 | `aliquotasNominais` indevidas antes de 2027 / ausentes a partir de 2027 | idem |
| CAL-001 a 004 | Alíquota (padrão, referência, ad rem) não encontrada | FALHA_TECNICA |
| CAL-005, 006, 008 a 012 | Alíquota negativa, tipo desconhecido, erro na expressão, tratamento / percentual / fundamentação / tributo-CST não encontrado | FALHA_TECNICA |
| CAL-007 | "Classificação tributária em desenvolvimento" (cClassTrib com ajuste, tpDoc sem tratamento) | NAO_IMPLEMENTADO |
| CAL-999 | Erro interno, ou exceção sem código | FALHA_TECNICA |
| VAL-000 a 015 | Falhas de Bean Validation (NotNull=001, NotEmpty=003, Size=004, Min=005, Max=006, DecimalMin=007, DecimalMax=008, Pattern=009, Digits=010, PositiveOrZero=013 etc.) | INCONSISTENCIA_ENTRADA |

Notas sobre o catálogo:
- **REG-017 não existe** no catálogo: a numeração pula de 016 para 018.
- Na observabilidade, o `pointer` é um JSON Pointer relativo à lista de itens (ex.: `#/itens/3/ncm`). O índice começa em 0 (`svc/collector/ItemCollector.java:62-67`).

---

## 8. Divergências entre README/docs e código (o código manda)

- **[DIVERGÊNCIA] Prefixo das rotas.** O README diz: "Todos os caminhos começam com `http://localhost:8080/api/calculadora`" (`README.md:19`). No código, `GET /api/versao/status` fica fora de `/calculadora` (`ctrl/VersaoOfflineController.java:22`, sem `@RequestMapping` de classe).
- **[DIVERGÊNCIA] HTTP de erro de validação.** O ADR007 diz "Erros de validação de entrada → 422" e "Inconsistências estruturais e erros internos → 500" (`docs/adr/ADR007-estrategia-de-tratamento-de-erros.md:26-28`). No código:
  - falha de `@Valid` responde **400** (`exh/ApiExceptionHandler.java:84`);
  - `EstruturaInconsistenteException` responde **400** (`:145`);
  - só regras de negócio (`ValidacaoException`) dão 422.
- **[DIVERGÊNCIA] Totalização da observabilidade.** O ADR010 diz "Apenas itens com estado `CALCULADO` participam da totalização" (`docs/adr/ADR010-estrategia-de-observabilidade.md:38`). O código soma `CALCULADO` **e** `CALCULO_SIMULADO` (`svc/ObservabilidadeService.java:106-108`). `docs/exemplos.md:92` fala em "itens calculados", sem precisar.
- **[DIVERGÊNCIA] Obrigatoriedade de `aliquotasNominais`.** O texto dos docs diz "A partir de 2027, `aliquotasNominais` é obrigatório" (`docs/exemplos.md:94`; Schema em `in/ItemOperacaoInput.java:92`). O código só exige quando o CST do item tem `inGrupoIbsCbs = true`, e só exige `cbs`, `ibsEstadual` e `ibsMunicipal` (`svc/ProcessamentoItemService.java:463-474`).
- **[DIVERGÊNCIA] Valores de `x-warning-dados-simulados`.** O OpenAPI documenta os valores 1 a 6 (`CalculadoraTributoControllerOpenApi.java:36-43`). Em `AvisoDadosSimuladosService`:
  - qualquer data depois de 31/12/2026 retorna **6** logo no início (`svc/AvisoDadosSimuladosService.java:27-30`);
  - antes de 2027 retorna 5 (CST 010/220/221) ou nada (`:49-55`).
  - Assim, os ramos 1 a 4 (`:57-69`) não são alcançáveis em `/regime-geral`, `/observabilidade` e `/pedagio`.
  - Já os dados abertos devolvem **1** para datas a partir de 2027 (`svc/dadosabertos/DadosAbertosService.java:746-754`).
- **[DIVERGÊNCIA] Versões no ADR005.** O ADR005 cita "Spring Boot 3.5.13" e "perfis principal e de API pública" com threads virtuais (`docs/adr/ADR005-adocao-spring-boot-3-java-21.md:26-35`). O `pom.xml:7` usa 3.5.16 (o README também diz 3.5.16) e só existe o perfil `offline` no repositório.
- **[DIVERGÊNCIA] Versão publicada.** `pom.xml:12` = 1.6.1; o `CHANGELOG.md` termina em 1.6.0 (`CHANGELOG.md:8`).
- **[DIVERGÊNCIA] Links `type` dos erros não são clicáveis no ambiente local.**
  - `HttpUtils.getBaseURL()` monta só `esquema://host`, **sem a porta** (`api/util/HttpUtils.java:19-25`).
  - Nos erros por item, o `type` vira `http://localhost/api/calculadora/observabilidade/erros?codigo=...` (`svc/collector/ItemCollector.java:58-60`). Falta `:8080`.
  - Nos erros globais de validação, o `type` vira `http://localhost/calculadora/observabilidade/erros?...`, sem a porta e **sem `/api`** (`svc/ObservabilidadeService.java:201`).
  - No `ProblemDetail` comum, `type` = `http://localhost/errors/<slug>` (`exh/enumeration/ProblemType.java:377-379`). Não existe endpoint `/errors`.
- **[DIVERGÊNCIA] O 404 não é só "erro na URL".** O OpenAPI descreve o 404 como "Erro na URL da requisição" (`CalculadoraTributoControllerOpenApi.java:48-49`). No cálculo, NCM, NBS, CST, cClassTrib, município ou UF inexistentes também retornam 404 (`EntidadeNaoEncontradaException` → `exh/ApiExceptionHandler.java:126-132`).
- **[DIVERGÊNCIA] Descrição de `dhFatoGerador`.** O Schema diz "no formato UTC" (`in/OperacaoInput.java:42`). O código aceita qualquer offset `±HH:MM` ou `Z` (`cfg/serializer/OffsetDateTimeCustomDeserializer.java:120`).

---

## 9. Lacunas de documentação

- **[GAP NA DOCUMENTAÇÃO] `JAVA_HOME` é obrigatório** para o `mvnw.cmd` (`mvnw.cmd:60-75`). O README não fala disso.
- **[GAP NA DOCUMENTAÇÃO] O README lista só parte dos endpoints.** Ficam de fora: `/pedagio`, todo o `/nfse/*`, `/base-calculo/is-mercadorias` e `/cbs-ibs-mercadorias`, `/dados-abertos/ufs`, `/ufs/municipios`, `/ncm/vigentes`, `/nbs/lista`, `/dfe/grupos`, `/ator/grupos`, `/nomenclatura/...`, `/versao`, `/redutores-...`, `/transferencias-...`, `ncm-aplicavel`, `nbs-aplicavel`, `/api/versao/status` e o actuator na porta 9101 (compare `README.md:21-33` com a seção 3).
- **[GAP NA DOCUMENTAÇÃO] A inicialização acessa a internet** (`piloto-cbs.tributos.gov.br`), e existe a variável `VERSAO_OFFLINE_URL` (`yml:288`; `VersaoOfflineService.java:43-76`).
- **[GAP NA DOCUMENTAÇÃO] Valores numéricos da resposta saem como string** (`"200.00"`) (`cfg/serializer/*Serializer.java`). Isso afeta qualquer script Python.
- **[GAP NA DOCUMENTAÇÃO] Campos desconhecidos no JSON são ignorados em silêncio** (`yml:50`). Erro de digitação em nome de campo não gera erro.
- **[GAP NA DOCUMENTAÇÃO] A compatibilidade CST × cClassTrib (REG-006) só é verificada quando o item tem NCM ou NBS.** O método retorna antes se os dois estiverem vazios (`svc/ProcessamentoItemService.java:583-598`, retorno em `:586-588`).
- **[GAP NA DOCUMENTAÇÃO] NCM/NBS não são obrigatórios no esquema.** A crítica "nenhum informado" está comentada (`ProcessamentoItemService.java:607-610`). A exigência depende dos anexos da cClassTrib (`:209-212`) ou, com `tpDoc`, do DF-e. A incidência de IS só é verificada com NCM de 8 dígitos ou NBS de 9 (`:493-499,530-547`).
- **[GAP NA DOCUMENTAÇÃO] Valores padrão:** sem `quantidade`, vale 1; sem `unidade`, vale "UN" (`ProcessamentoItemService.java:98-99`). Sem `uf`, ela é deduzida do município (`svc/CalculadoraService.java:40-42`).
- **[GAP NA DOCUMENTAÇÃO] `gComponentesBC` no cálculo exige `tpDoc` 55 ou 65** (`svc/basecalculo/BaseCalculoUnificadaService.java:44-46`), mas `tpDoc` é opcional no esquema.
- **[GAP NA DOCUMENTAÇÃO] O grupo `impostoSeletivo` é ignorado em silêncio** se o NCM/NBS não tem IS (`ProcessamentoItemService.java:269-271`). As alíquotas de IS em `aliquotasNominais` também são ignoradas sem o grupo (`:567-573`).
- **[GAP NA DOCUMENTAÇÃO] Formato exato de data e hora:** segundos obrigatórios, offset obrigatório, sem milissegundos. Datas em query string são `yyyy-MM-dd` (`OffsetDateTimeCustomDeserializer.java:120-122`; `LocalDateCustomDeserializer.java:65-67`).
- **[GAP NA DOCUMENTAÇÃO] Os endpoints de NFS-e não aplicam as validações dos DTOs** (`ctrl/NfseController.java:66,76`, sem `@Valid`). Campos obrigatórios ausentes podem resultar em erro 500 em vez de 400. Inferência, não testada.
- **[GAP NA DOCUMENTAÇÃO] `papel` em `/ator/grupos`** precisa ser `FORNECEDOR` ou `ADQUIRENTE` em maiúsculas (não há conversor dedicado; é o que os testes usam: `.../dadosabertos/Teste_dadosabertos_15_atoresAgrupados.java:54,65`).
- **[GAP NA DOCUMENTAÇÃO] CORS e uso a partir de navegador** não são discutidos (seção 1).
- **[GAP NA DOCUMENTAÇÃO] Como atualizar o banco** quando sai uma nova migração: o ADR009 descreve o processo, mas o README não diz se é preciso apagar o `.db` ou rodar `flyway:migrate` de novo. É preciso reiniciar por causa do cache (ADR008).
- **[GAP NA DOCUMENTAÇÃO] Tempo de geração do banco e de build** não é informado. Não há Docker nem binário pronto.
- **[GAP NA DOCUMENTAÇÃO] REG-017 ausente** do catálogo, sem explicação (`exh/enumeration/ProblemType.java:159-172`).
- **[GAP NA DOCUMENTAÇÃO] Quais cClassTrib dão CAL-007 "em desenvolvimento":** são as que têm tratamento com ajuste, em `svc/calculotributo/CalculoCbsIbsService.java:135-139`. A lista depende do banco e não está documentada.

---

## 10. Casos de uso de maior valor para um escritório de contabilidade

Todos usam só o que o código suporta.

1. **Conferir a tributação CBS/IBS/IS de uma nota ou de um lote de itens antes de emitir.**
   - Use `POST /calculadora/observabilidade/regime-geral` com os itens da nota (NCM ou NBS, CST, cClassTrib, base, município IBGE e `dhFatoGerador`).
   - A rota devolve, item a item, valores, alíquota efetiva, redução e memória de cálculo. Também aponta os itens com erro (ex.: REG-011, NCM fora do anexo da cClassTrib) sem derrubar o lote.
   - Em 2026 a API usa as alíquotas de referência do banco. A partir de 2027 é preciso informar `aliquotasNominais`, e o resultado é marcado como `CALCULO_SIMULADO` (seção 4).
2. **Escolher e validar o par CST/cClassTrib e o enquadramento do produto ou serviço.**
   - Consultas: `GET /dados-abertos/situacoes-tributarias/cbs-ibs?data=...` (CSTs com as classificações), `/classificacoes-tributarias/cbs-ibs/class-trib/{cClassTrib}` (indicadores e percentuais de redução), `/classificacoes-tributarias/ncm-aplicavel` e `/nbs-aplicavel` (o NCM/NBS cabe no anexo?), `/fundamentacoes-legais` (base legal) e `/classificacoes-tributarias/cbs-ibs/{siglaDfe}/{cClassTrib}` (vale para NF-e? exige tributação regular? permite diferimento?).
3. **Montar a base de cálculo a partir dos valores da nota.**
   - Use `POST /base-calculo/base-calculo-unificada` (NF-e/NFC-e) ou `/base-calculo-unificada-nfse` (NFS-e, com Simples Nacional, documentos de ajuste e locação 99.03).
   - A rota devolve as bases RG, IS e SN e avisa quais componentes deixam de valer no ano (ex.: PIS/COFINS só em 2026; ICMS/ISS até 2032) (`ElementoBaseCalculo.java:29-44`; `docs/exemplos.md:97-142`).
4. **Simular compras governamentais e pedágio.**
   - Compras governamentais: `gCompraGov` com `tpEnteGov` e `tpOperGov` em `/regime-geral` (exemplo validado na seção 4.4). Os redutores podem ser consultados em `/dados-abertos/redutores-compra-governamental`.
   - Pedágio: `POST /pedagio` faz o rateio por trechos e municípios (`src/test/resources/entradas/pedagio/entrada.json`).
5. **Gerar e validar o XML do grupo IBSCBS para conferir o leiaute do ERP.**
   - Passe a resposta de `/regime-geral` para `POST /xml/generate?tipo=nfe` (ou `nfce`, `cte`, `bpe`, `nf3e`...).
   - Valide o XML do ERP com `POST /xml/validate?tipo=...&subtipo=grupo|nota`. A resposta é `true`, ou 422 com linha e coluna do erro (seção 6).
