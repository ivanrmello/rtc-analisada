# 6. Recolhimento pelo adquirente (RAD)

> Para quem já fez o capítulo 5 e quer entender e **operar** o RAD: o comprador paga a CBS da nota do fornecedor direto à Receita, para garantir o próprio crédito.
>
> ⚠️ **Nada aqui é orientação tributária.** O capítulo explica a regra e o caminho na API. Se, quando e quanto recolher continua sendo decisão do profissional.

## 6.0 Em uma frase

É **pagar o imposto do fornecedor no lugar dele**. Você compra, recebe a nota, gera um DARF com a chave dessa nota e paga a CBS direto à Receita. O débito do fornecedor naquela nota fica quitado e o crédito fica do seu lado. Depois, você paga ao fornecedor o preço **sem** a parte do imposto (combinado em contrato, ver 6.4).

> 💡 **Não confunda com o split payment.** No split payment, quem separa e recolhe o imposto é o **banco ou a maquininha**, na hora do pagamento. No RAD, quem recolhe é **o próprio comprador**, com um DARF. A lei trata as duas coisas como modalidades diferentes (LC 214/2025, art. 27, III e IV).

## 6.1 Por que isso existe: o crédito depende do pagamento

Na Reforma, o comprador no regime regular só se credita da CBS de uma compra **quando o débito do fornecedor naquela compra for extinto** (LC 214/2025, art. 47, caput e §2º, I). Extinto quer dizer quitado por alguma das cinco formas do art. 27:

| # | Modalidade (art. 27) | Quem paga | Fica ligada a quê |
|---|---|---|---|
| I | Compensação com créditos | o fornecedor, usando os créditos dele | ao período |
| II | Pagamento pelo contribuinte (**PCONT**) | o fornecedor, com DARF do período | ao período |
| III | Split payment | o banco ou a instituição de pagamento | **à operação** |
| IV | **Recolhimento pelo adquirente (RAD)** | **o comprador**, com DARF da nota | **à operação** |
| V | Pagamento por responsável | quem a lei apontar | à operação (ou ao período) |

A diferença que importa está na última coluna. Nas formas I e II, o pagamento do fornecedor é imputado aos débitos do período **por ordem cronológica** (art. 27, parágrafo único). Ou seja: você não sabe se o pagamento dele "caiu" na sua nota. Com o RAD, o pagamento fica **vinculado à sua nota**. Quem não quer depender da pontualidade do fornecedor para ter o crédito usa o RAD.

> ⚠️ **Enquanto nem o split payment nem o RAD estiverem implementados**, a lei dispensa essa condição: o crédito depende só do destaque correto na nota (art. 48). A Receita liberou a API do RAD em **17/11/2026** (nota do Ministério da Fazenda). **`[GAP NA DOCUMENTAÇÃO]`** Nem a nota nem a documentação da API dizem **a partir de quando** a dispensa do art. 48 deixa de valer. Confira a regulamentação antes de tratar o RAD como necessário para o crédito.

## 6.2 Quem pode usar e quando faz sentido

Pela LC 214/2025, art. 36:

- **Quem:** o adquirente **contribuinte no regime regular** da CBS.
- **Quando:** quando o pagamento ao fornecedor é feito por um meio que **não permite a segregação** do imposto pelo split payment (art. 36, caput, com remissão aos arts. 32 e 33).
  - `[GAP NA DOCUMENTAÇÃO]` A lei não lista quais meios de pagamento são esses.
- **Como:** só existe um jeito de exercer a opção: **recolher** a CBS (art. 36, §1º). Na prática da API, gerando o DARF RAD e pagando.

Faz sentido considerar o RAD quando:

| Situação | Por quê |
|---|---|
| Fornecedor com histórico de atraso ou dívida | O crédito não fica refém do caixa dele |
| Compra grande, com crédito relevante | O valor a garantir compensa o trabalho de gerar o DARF |
| Pagamento por meio sem split payment | É a hipótese prevista no art. 36 |

E **não** resolve:

- **Split payment simplificado não gera crédito pelo valor recolhido** (art. 33, §7º). Se o pagamento já passou pelo procedimento simplificado, o RAD não substitui o que ele não faz.
- **Operação sem débito não gera crédito** (imune, isenta, alíquota zero, diferida ou suspensa: art. 49). Não há o que recolher.
- **IBS:** a API da Receita cobre **só a CBS**. O IBS fica com o Comitê Gestor e nenhuma fonte deste repositório trata de RAD de IBS.

## 6.3 O que acontece com cada lado

| | Comprador (adquirente) | Fornecedor |
|---|---|---|
| Débito da nota | — | Extinto pelo valor recolhido, **só os débitos ainda não extintos** daquela operação (art. 36, §3º, I) |
| Crédito | Apropriado, porque o débito foi extinto (art. 47) | — |
| Pagou a mais? | — | O excesso é **transferido ao fornecedor em até 3 dias úteis** (art. 36, §3º, II) |
| Como fica sabendo | Consulta `/recolhimentos` (6.6) | Consulta `/pagamentos`, que mostra os RAD com `tipo` 1 e o CNPJ do comprador em `niAdquirente` (6.6) |

A lei manda a Receita e o Comitê Gestor criarem um **mecanismo para o fornecedor acompanhar** os recolhimentos feitos pelos compradores (art. 36, §4º). Na API da CBS, esse acompanhamento aparece no arquivo de pagamentos do fornecedor.

## 6.4 Antes da primeira vez: combine com o fornecedor

A API resolve o lado fiscal. O lado comercial, não.

| Ponto | O que as fontes dizem | O que fazer |
|---|---|---|
| Descontar a CBS recolhida do preço | **`[GAP NA DOCUMENTAÇÃO]`** A LC 214 não regula o desconto no preço | Prever em contrato ou pedido de compra |
| Avisar o fornecedor | Ele vê o RAD no arquivo de pagamentos (6.3) | Mandar também o **número do DARF** e a chave da nota |
| Pagar a mais ou em duplicidade | O excesso volta ao **fornecedor**, não a você (art. 36, §3º, II) | Conferir antes de pagar (6.8) |

## 6.5 Os três guichês do RAD

| Guichê | Para quê | Modo | Cota |
|---|---|---|---|
| `POST /rad/{cnpj}` | **Gerar o DARF** do RAD, por chave de nota | síncrono (responde na hora) | `[GAP NA DOCUMENTAÇÃO]` não informada |
| `POST /recolhimentos/{cnpj8}` | Você, comprador: ver **os RAD que você pagou** | assíncrono (igual ao capítulo 5) | 4 por dia |
| `POST /pagamentos/{cnpj8}` | O fornecedor: ver **quem pagou por ele**, inclusive os RAD (`tipo` 1) | assíncrono | 4 por dia |

E o resultado final aparece no guichê de **créditos** (`/creditos`): é onde você confere se o crédito da nota foi apropriado.

Todos usam a mesma credencial e o mesmo token do capítulo 4.

## 6.6 Passo a passo da rotina

```
1. A nota de compra chega       → separe a CHAVE (44 dígitos) e confira que o destinatário é o seu CNPJ
2. Veja se o crédito está preso → arquivo de créditos: a nota tem valor em "aApropriar"?
3. Decida                       → RAD total ou parcial? (6.2 e 6.4)
4. Gere o DARF                  POST /rad/{cnpj}  com a chave da nota
5. Pague o DARF                 → PIX ou código de barras, até "dataMaximaPagamento"
6. Pague o fornecedor           → o preço combinado, sem a CBS recolhida (6.4)
7. Confirme                     POST /recolhimentos/{cnpj8}  → o DARF aparece com a chave da nota
8. Confira o crédito            POST /creditos/{cnpj8}       → o valor passa para "apropriado"
```

**Passo 2, em detalhe.** No arquivo de créditos, `aApropriar` é a parte do crédito que **ainda não está disponível** (documentação oficial de créditos, seção 5). Uma nota com `aApropriar` acima de zero é uma candidata natural ao RAD. Isso é uma leitura das regras, não uma instrução da Receita.

**Passo 4, em detalhe.** O DARF só é gerado para nota **encontrada e ainda não extinta** (definição de `DARF_GERADO`). Se o fornecedor já pagou, não há o que recolher.

**Passo 7.** Lembre a regra do capítulo 5: o arquivo traz só o que mudou desde a última consulta concluída, no máximo **8 dias**. Se a rotina diária (receita 04) já consulta com a mesma credencial, ela "consome" essa janela.

## 6.7 O pedido e a resposta do DARF

O pedido é uma **lista**: um item por nota.

```json
[
  { "chaveDFE": "35260912345678000123550010000000011000000012", "opcaoPagamento": "PAGAMENTO_TOTAL" },
  { "chaveDFE": "35260912345678000123550010000000011000000011", "opcaoPagamento": "PAGAMENTO_PARCIAL", "valorDarfParcial": 500.00 }
]
```

| Campo | O que pôr |
|---|---|
| `chaveDFE` | a chave da nota de compra |
| `opcaoPagamento` | `PAGAMENTO_TOTAL` (todo o débito ainda aberto da nota) ou `PAGAMENTO_PARCIAL` |
| `valorDarfParcial` | só no parcial; não pode passar do valor da nota (senão: `VALOR_PARCIAL_SUPERIOR_DFE`) |

Resposta de sucesso (exemplo oficial):

```json
{
  "cdRetorno": "DARF_GERADO",
  "darf": {
    "chavePIX": "1111…",
    "codigoBarras": "8587…",
    "linkDarfPDF": "https://api.receitafederal.gov.br/darf/….pdf"
  },
  "informacoesPagamento": {
    "dataMaximaPagamento": "2026-08-13",
    "valorDarfPrincipal": 115.55,
    "valorDarfTotal": 115.55
  }
}
```

| `cdRetorno` | Em português claro |
|---|---|
| `DARF_GERADO` | Pronto. Pague até `dataMaximaPagamento` |
| `DFE_NAO_ENCONTRADO` | Nota não encontrada ou não ligada ao seu CNPJ |
| `CNPJ_NAO_ADQUIRENTE` | Seu CNPJ não é o comprador dessa nota |
| `VALOR_PARCIAL_SUPERIOR_DFE` | O valor parcial passa do valor da nota |
| `DADOS_DE_ENTRADA_INVALIDOS` | Algum campo errado; veja a lista `dadosInvalidos` |

## 6.7.1 Fazendo pela receita 09 do cookbook

A [receita 09](../cookbooks/receitas/09-rad-recolhimento-adquirente/) faz os passos 2, 4 e 7 da rotina. Ensaie com `RTC_MODO=demo` no `.env`: nada vai para a Receita.

```powershell
python receitas\09-rad-recolhimento-adquirente\rad.py candidatas
```

Lista as notas com crédito **a apropriar** e grava `saida\rad_candidatas.csv`. Se a receita 04 já roda no escritório, usa o histórico dela e não gasta cota.

```powershell
python receitas\09-rad-recolhimento-adquirente\rad.py gerar 35260898765432000199550010000001231234567890
```

⚠️ Em modo real, **gera um DARF de verdade** para uma nota só. Para confirmar, você digita os 6 últimos dígitos da chave. Para pagamento parcial, acrescente o valor no fim (ex.: `500,00`). O DARF fica guardado em `saida\rad\`, e a receita **se recusa a gerar outro para a mesma nota**.

```powershell
python receitas\09-rad-recolhimento-adquirente\rad.py conferir
```

Mostra os RAD que a Receita já processou, com multa e juros quando houver, e avisa quais DARFs gerados pela receita ainda não aparecem.

## 6.8 Lendo o arquivo de recolhimentos

Exemplo oficial (página de recolhimentos, seção 7), resumido:

```json
"pagamentos": [{
  "numeroDARF": "20260827000000001",
  "tipo": 1,
  "composicao": [{
    "pa": "08/2026",
    "vencimento": "2026-09-20",
    "niFornecedor": "98765432000199",
    "chaveDFE": "35260898765432000199550010000001231234567890",
    "principal": 100.00,
    "multa": 10.00,
    "juros": 5.00,
    "total": 115.00
  }]
}]
```

| Campo | Em português claro |
|---|---|
| `numeroDARF` | o DARF que você pagou; é o que se manda ao fornecedor |
| `tipo` | sempre `1` = RAD neste arquivo |
| `pa` / `vencimento` | o período e o vencimento **do débito do fornecedor** |
| `niFornecedor` / `chaveDFE` | de quem e de qual nota era o débito |
| `principal`, `multa`, `juros`, `total` | quanto do pagamento foi imposto e quanto foi acréscimo |

> ⚠️ **Repare na multa e nos juros.** No exemplo, 100 de imposto viraram 115. O RAD paga o débito do fornecedor **com os acréscimos de atraso** que ele tiver. Gerar e pagar perto do vencimento evita a surpresa.

O cookbook já sabe transformar esse arquivo em planilha: a função `planilha.linhas_pagamentos(...)` serve para pagamentos e recolhimentos.

## 6.9 Armadilhas

| Armadilha | Detalhe |
|---|---|
| **Gerar o DARF é um ato real** | Emite documento de arrecadação com PIX e código de barras. Não existe ambiente de testes |
| **Chamar duas vezes** | `[GAP NA DOCUMENTAÇÃO]` A doc não diz se gera dois DARFs. Guarde o DARF gerado e não repita o pedido |
| **Vários itens, um DARF?** | `[GAP NA DOCUMENTAÇÃO]` O pedido aceita uma lista de notas, mas o exemplo de resposta mostra um único DARF. A doc não diz se é um DARF por nota ou um para todas. Comece com **uma nota por pedido** |
| **Multa e juros no DARF** | `[GAP NA DOCUMENTAÇÃO]` A resposta do `/rad` só lista principal e total, mas o arquivo de recolhimentos traz multa e juros. Confira o `valorDarfTotal` antes de pagar |
| **CNPJ com 8 ou 14 dígitos** | `[INCONSISTÊNCIA NA DOC]` A tabela pede 14 dígitos; o exemplo usa 8. Os guichês assíncronos usam sempre 8 |
| **Devolução e cancelamento** | Nos arquivos de créditos e débitos aparecem origens próprias do RAD: `21` = devolução por RAD, `31` = cancelamento de RAD, `53` = devolução por perecimento no transporte CIF por RAD. A doc não explica o efeito de cada uma no dinheiro pago |
| **Mesma credencial no ERP** | A consulta de recolhimentos tem a mesma janela incremental do capítulo 5: quem consulta primeiro "leva" os registros |

## 6.10 Checklist do escritório

- [ ] Contrato ou pedido de compra prevê o desconto da CBS recolhida pelo comprador
- [ ] Lista de notas candidatas tirada do arquivo de créditos (`aApropriar` > 0)
- [ ] Uma pessoa responsável por gerar o DARF, e só ela (evita duplicidade)
- [ ] DARF pago até `dataMaximaPagamento` e guardado com a chave da nota
- [ ] Fornecedor avisado com número do DARF e chave
- [ ] Consulta de recolhimentos e de créditos depois do pagamento, para confirmar

## Perguntas em aberto

Nada disto está nas fontes oficiais lidas para este guia. Vale acompanhar:

- Quando a dispensa do art. 48 da LC 214 deixa de valer para a CBS.
- Se o RAD vale para compras de fornecedores do **Simples Nacional** e como o valor recolhido aparece para eles. (Há relatos não oficiais de que sim; não confirmado.)
- O equivalente do RAD para o IBS.

> **Fontes deste capítulo:** LC 214/2025 (arts. 27, 33, 36, 47, 48 e 49), texto do Planalto lido em 08/12/2026; documentação da Apuração Assistida (páginas `gerar-darf-ad`, `recolhimentos`, `pagamentos` e `credito`, cópia em [../fontes/docs-apuracao-cbs/](../fontes/docs-apuracao-cbs/)); nota do Ministério da Fazenda "Receita Federal disponibiliza API para emissão do Recolhimento como Adquirente (RAD)", de 17/11/2026.

➡️ **Quando der erro:** [7. Erros em português claro](07-erros-em-portugues.md)
