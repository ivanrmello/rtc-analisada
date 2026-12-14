# Fase 0: mapa geral das ferramentas da Reforma Tributária do Consumo

> Fontes acessadas em **19/11/2026**; documentação da Apuração Assistida atualizada em **11/12/2026**. Detalhes e citações arquivo:linha estão nas notas de cada fonte:
>
> - [api-apuracao-cbs.md](api-apuracao-cbs.md): Apuração Assistida da CBS (docs.receitafederal.gov.br) e manual Receita Integra
> - [repo-regime-regular.md](repo-regime-regular.md): `calculadora-rtc-regime-regular` (commit `150cccb`)
> - [repo-simples-nacional.md](repo-simples-nacional.md): `calculadora-rtc-simples-nacional` (commit `c5b0f01`)
> - [repo-gerador-danfse.md](repo-gerador-danfse.md): `calculadora-rtc-gerador-danfse` (commit `8d79e6b`)

## 1. A descoberta mais importante: são duas famílias diferentes

| | **Família A: Apuração Assistida da CBS** | **Família B: Calculadoras RTC** |
|---|---|---|
| O que é | API na nuvem da Receita | Programas de código aberto (e um piloto público) |
| Para que serve | Ver o que a Receita **já apurou** de CBS do contribuinte: débitos, créditos, pagamentos e recolhimentos. Também gera DARF | **Simular** CBS, IBS e IS de uma operação, consultar tabelas (cClassTrib, CST, NCM, NBS, alíquotas) e gerar o PDF da NFS-e |
| Dados | **Reais**, do CNPJ | **Os que você digita**: nada sai do seu computador (instalação local) |
| Login | gov.br + credencial `client_id`/`client_secret` + token OAuth2 | **Nenhum** |
| Limites | 4 solicitações por API por dia; 2 tokens por hora | Nenhum documentado |
| Resposta | **Assíncrona**: tíquete, espera de até 4 h, link temporário | **Imediata** |
| Risco de errar | Gasta cota; DARF gerado é real | Zero |
| Analogia | Pedir um extrato no banco que fica pronto mais tarde | Calculadora de mesa |

**Consequência para o público leigo:** a jornada começa pela família B, onde a pessoa não precisa de credencial e não corre risco. A família A vem depois, quando ela já sabe o que é JSON, requisição e erro.

### Achado extra: o piloto público da calculadora

O código do repositório do Simples aponta para `https://piloto-cbs.tributos.gov.br/servico/calculadora-consumo/api/...` (F4 `application-offline.yml:129`). Em 19/11/2026 verificamos que esse endereço:

- está **no ar e aberto**: sem login, devolve `versaoApp 1.7.1`, banco `V0073` de 09/11/2026 e `ambiente: "apr"`;
- tem **Swagger público** em `.../api/swagger-ui.html` (a especificação foi salva em `fontes/piloto-calculadora/api-docs.json`);
- tem **tela web** em https://piloto-cbs.tributos.gov.br/servico/calculadora-consumo/, com os simuladores "Regime Regular e Simples Nacional" e "Pedágio";
- calcula de verdade. Uma NF-e fictícia de R$ 1.000,00 em 19/11/2026 com `cClassTrib 000001` devolveu CBS de 0,90% (R$ 9,00) e IBS-UF de 0,10% (R$ 1,00), com memória de cálculo em português (`cookbooks/receitas/01`).

`[GAP NA DOCUMENTAÇÃO]` Nenhum README ou doc oficial apresenta o piloto como serviço para o público. Também não há termos de uso, garantia de disponibilidade ou limite publicado. **Use só dados fictícios** nele.

`[DIVERGÊNCIA]` O piloto roda uma **versão mais nova** (1.7.1) que a do repositório público (`pom.xml` 1.6.1) e tem endpoints a mais. Quem instala localmente pode ver um comportamento diferente.

## 2. Mapa de entidades e ações

### Família A: Apuração Assistida da CBS

| Entidade | Ações |
|---|---|
| Token | obter (POST `/token`) |
| Solicitação (tíquete) | abrir para débitos, créditos, pagamentos ou recolhimentos; consultar situação; obter link de download |
| Arquivo de retorno | baixar pela `urlAssinada` (validade de 48 h) |
| DARF | gerar como contribuinte (PCONT, por período) ou como adquirente (RAD, de 1 a 99 DF-e); assíncrono e fora da cota desde 11/12/2026 |

### Família B: Calculadoras

| Calculadora | Ações principais |
|---|---|
| Regime regular (`calculadora-rtc-regime-regular`, porta 8080; ou o piloto) | calcular operação (inteira ou item a item); montar base de cálculo unificada (NF-e, NFC-e, NFS-e); consultar CST, cClassTrib, NCM, NBS, alíquotas de referência e fundamentação legal; gerar e validar o XML do grupo IBS/CBS/IS |
| Simples Nacional (`calculadora-rtc-simples-nacional`, porta 8082) | calcular IBS/CBS de nota de optante (com as alíquotas efetivas informadas); listar atividades `cAtivSN` com anexo e situação do Fator R |
| Gerador de DANFSe (`calculadora-rtc-gerador-danfse`, porta 8080) | XML da NFS-e → PDF (com marca de cancelada ou substituída e canhoto opcional) |

## 3. Modelo de execução e sincronização

- **Família A:** assíncrona, e **o webhook é opcional**:
  - com webhook, a Receita avisa por POST quando terminar;
  - sem webhook, a pessoa consulta a situação de tempos em tempos (pull).

  Para um escritório sem servidor próprio, **pull é o caminho**: é o padrão em todos os cookbooks.
- **Família B:** síncrona (pergunta e resposta na hora). Roda no seu computador (Java 21 ou Go/Docker) ou no piloto.

## 4. Armadilhas operacionais

| # | Armadilha | Família | Fonte |
|---|---|---|---|
| 1 | **Janela incremental de 8 dias**: cada consulta só traz o que mudou desde a última concluída. Quem deixa de consultar por mais de 8 dias perde movimentação | A | F1/faq 13 |
| 2 | **Uma credencial, vários consumidores**: se o ERP do cliente e o escritório consultam com a mesma credencial, um "come" a janela do outro (inferência a partir da regra 1) | A | F1/faq 13 |
| 3 | 4 solicitações por API por dia; 2 tokens por hora, o que obriga a reaproveitar o token | A | F1/faq 12, F2 |
| 4 | CNPJ base (8 dígitos) em todas as APIs, inclusive DARF desde 11/12/2026 | A | F1/debito §4.1, F1/gerar-darf-* §4.1 |
| 5 | Valores zero **somem** do JSON | A | F1/debito §5 |
| 6 | Ambiente de testes (produção restrita) só existe desde 11/12/2026, sem documentação de credencial nem dos dados | A | F1 §4 de cada página |
| 7 | **2026 × 2027:** em 2026 a calculadora usa as alíquotas de teste (CBS 0,9% e IBS 0,1%) sozinha. A partir de 2027, `aliquotasNominais` passa a ser obrigatório (quando o CST exige) e as alíquotas de referência não estão carregadas | B | repo-regime-regular §4; piloto |
| 8 | Na calculadora, **valores voltam como texto** (`"9.00"`); no Simples, também **entram** como texto | B | repo-simples-nacional §4 |
| 9 | Simples: a API **não** calcula RBT12, faixa ou Fator R. A alíquota efetiva vem do PGDAS-D. Só calcula datas a partir de 2027-01-01 | B | repo-simples-nacional §1 |
| 10 | Resposta **HTTP 200 com erro dentro** (endpoints de observabilidade): é preciso olhar `estadoItem` | B | repo-simples-nacional §4.5; piloto |
| 11 | Instalação local: precisa de JDK 21 + `JAVA_HOME`, gerar o banco com Flyway e rodar **na pasta raiz**. Não há Docker para as calculadoras Java | B | repo-regime-regular §2 |
| 12 | Simples: os scripts do banco estão **no repositório do regime regular**, não no do Simples (o README aponta errado) | B | repo-simples-nacional §7 |

## 5. Dados que o escritório precisa ter em mãos

| Operação | Dado | Onde costuma estar |
|---|---|---|
| Calcular uma nota (regime regular) | data do fato gerador, município IBGE e UF, modelo do documento (55, 65, 91…), NCM ou NBS, **CST e cClassTrib** de cada item, base de cálculo | XML da nota, cadastro de produtos do ERP, tabela de cClassTrib (a própria calculadora consulta) |
| Calcular uma nota (Simples) | data ≥ 2027, CRT, `cAtivSN`, cClassTrib, base, **alíquotas efetivas de IBS/CBS** | PGDAS-D, cadastro do cliente |
| Gerar o PDF da NFS-e | XML autorizado da NFS-e nacional | Emissor nacional / portal da NFS-e |
| Apuração Assistida | CNPJ (base e completo), `client_id`/`client_secret` da empresa | Credencial gerada no portal (gov.br + procuração ou e-CNPJ) |
| DARF PCONT | período (MM/AAAA), total ou parcial | Resultado da consulta de débitos |
| DARF RAD | chave de acesso (44 dígitos) de cada DF-e de compra, até 99 por DARF, soma mínima de R$ 10,00 | Arquivo de créditos / XMLs de entrada |

## 6. Top 5 casos de uso de alto valor para escritórios contábeis

1. **"Quanto meu cliente deve e tem de crédito de CBS, de verdade?"** (A)
   - **Por quê:** a Receita passa a apurar a CBS a partir dos documentos eletrônicos. Conferir débitos (`saldoDevedor`) e o funil de créditos (apurado → apropriado → utilizado → saldo) passa a ser a nova rotina de fechamento.
   - Receitas 02 e 03.
2. **Rotina diária que não perde nada** (A)
   - **Por quê:** a regra dos 8 dias faz a consulta esporádica perder dados.
   - Um agendamento diário guarda os arquivos e monta o "livro" consolidado de débitos, créditos, pagamentos e recolhimentos.
   - Receita 04.
3. **Simular CBS/IBS antes de emitir ou para revisar cadastro** (B)
   - **Por quê:** erros de CST/cClassTrib/NCM são a nova fonte de autuação e rejeição.
   - Rodar a planilha de produtos do cliente pela calculadora aponta, item a item, o que está inconsistente (por exemplo: NCM de bebida sem Imposto Seletivo devolve `REG-013`).
   - Receitas 01 e 06.
4. **Clientes do Simples: conferir atividade, anexo e efeito do IBS/CBS** (B)
   - **Por quê:** o optante passa a destacar IBS/CBS no documento (ou optar pelo regime regular). Escolher o `cAtivSN` certo e entender o que fica pendente ou suspenso evita erro na nota.
   - Receita 07.
5. **Emitir o DARF de CBS e arquivar o PDF das NFS-e** (A + B)
   - **Por quê:** o fechamento termina no pagamento (DARF PCONT/RAD) e no arquivo do documento (DANFSe em lote).
   - Receitas 05 e 08.

## 7. Lista consolidada de lacunas e divergências (as que afetam o usuário leigo)

| Tipo | Item | Onde |
|---|---|---|
| `[GAP]` | Formato exato do pedido de token (formulário × Basic) e resposta completa | F2 |
| `[GAP]` | Produção restrita (11/12/2026): credencial e natureza dos dados não documentadas | F1 |
| `[GAP]` | Idempotência da geração de DARF | F1 |
| `[GAP]` | Comportamento com filiais e com múltiplos consumidores da mesma credencial | F1 |
| `[GAP]` | Piloto público da calculadora não é apresentado em lugar nenhum | F3/F4 |
| `[GAP]` | Calculadora: alíquotas de referência só para 2026 | F3 |
| `[GAP]` | Simples: de onde vêm `pIBSSN`/`pCBSSN`; data mínima de 2027; nenhum exemplo em `docs/` | F4 |
| `[GAP]` | DANFSe: nenhum XML de exemplo; WASM sem página pronta; sem instruções para Windows | F5 |
| `[INCONSISTÊNCIA NA DOC]` | Header `Authorization` ausente na tabela de créditos, pagamentos e recolhimentos | F1 |
| `[INCONSISTÊNCIA NA DOC]` | CNPJ nos DARFs: corrigido em 11/12/2026 (8 dígitos); resta um exemplo do `/pcont` com 14 | F1 |
| `[INCONSISTÊNCIA NA DOC]` | Tabela de `cdRetorno` do PCONT copiada do RAD | F1 |
| `[DIVERGÊNCIA]` | Simples: `docs/exemplos.md` descreve a API do regime geral; porta 8082 (não 8080); nome do JAR; origem do Flyway | F4 |
| `[DIVERGÊNCIA]` | Regime geral: ADR diz 422 para dados inválidos, o código dá 400; links `type` dos erros sem porta | F3 |
| `[DIVERGÊNCIA]` | DANFSe: Swagger lista só 200/400; o código também dá 404/413/500 | F5 |
| `[DIVERGÊNCIA]` | Piloto (1.7.1) mais novo que o repositório (1.6.1) | F3 × piloto |
