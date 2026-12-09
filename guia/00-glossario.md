# 0. Glossário sem medo

| Palavra | O que é, no dia a dia do escritório |
|---|---|
| **API** | O balcão de atendimento para programas. Você (ou um programa) entrega um pedido e recebe uma resposta. |
| **Requisição** (*request*) | O pedido que você entrega no balcão. |
| **Resposta** (*response*) | O que o balcão devolve. |
| **Endpoint** / **URL** | O endereço do guichê. Cada guichê atende um assunto: `.../debitos/...` é o guichê de débitos, `.../creditos/...` o de créditos. |
| **GET** e **POST** | Os dois jeitos de pedir. **GET** = "me mostra" (só consulta, como olhar uma tabela). **POST** = "toma este formulário e processa" (você envia dados). |
| **JSON** | Uma planilha escrita em texto. `{"cbs": 9.00}` é uma célula com o título `cbs` e o valor 9,00. Colchetes `[ ]` são listas de linhas. Chaves `{ }` são uma linha com suas colunas. |
| **Cabeçalho** (*header*) | O "envelope" do pedido: informações sobre o pedido, não o conteúdo. É onde vai o crachá (token). |
| **Credencial** (`client_id` + `client_secret`) | O **login e a senha do sistema do escritório** junto à Receita, gerados para uma empresa. O `client_id` é o usuário (pode aparecer); o `client_secret` é a senha (nunca pode). |
| **Token** | Um **crachá de visitante que vence em 1 hora**. Você mostra a credencial na portaria (`/token`), recebe o crachá e usa o crachá nos guichês. A Receita só entrega 2 crachás por hora, então guarde e reaproveite. |
| **Tíquete** (`tiqueteSolicitacao`) | A **senha de atendimento** do banco: o pedido ficou na fila e você acompanha por esse número. |
| **Assíncrono** | "Deixa aí que eu te aviso." O resultado não sai na hora; você volta depois para buscar. |
| **Webhook** | "Me liga quando ficar pronto": um endereço seu que a Receita chama ao terminar. **Opcional**; dá para simplesmente perguntar de tempos em tempos. |
| **`urlAssinada`** | Um **link de download temporário** (48 h) para o arquivo pronto. Quem tiver o link baixa o arquivo, por isso ele é tratado como segredo. |
| **Status HTTP** | O "carimbo" na resposta: **200/201** = deu certo; **4xx** = algo no seu pedido; **5xx** = problema do lado da Receita. Tabela completa no [capítulo 7](07-erros-em-portugues.md). |
| **Swagger** | O **cardápio interativo** de uma API: lista todos os guichês e deixa você testar pelo navegador, clicando. |
| **localhost** | "Este computador." `http://localhost:8080` = um programa rodando na sua própria máquina, na "porta" 8080. |
| **`.env`** | Um arquivo-cofre na sua pasta onde ficam as senhas. Os programas leem dali, então você nunca escreve a senha dentro do código. |

## Termos fiscais que aparecem nos JSONs

| Campo | Significado |
|---|---|
| `cClassTrib` | Código de classificação tributária do IBS/CBS (6 dígitos). Ex.: `000001` = tributação integral |
| `CST` | Código de situação tributária do IBS/CBS (3 dígitos) |
| `pa` | Período de apuração (`MM/AAAA`) |
| `ni`, `niConsumidor` | NI = número de inscrição (CPF/CNPJ). `ni` é o contribuinte consultado; `niConsumidor` é quem fez a consulta (o dono da credencial) |
| `PCONT` / `RAD` | Pagamento pelo **cont**ribuinte (o fornecedor paga o período) / **R**ecolhimento pelo **ad**quirente (o comprador paga a CBS de uma nota de compra; [capítulo 6](06-recolhimento-pelo-adquirente.md)). O RAD **não** é o split payment, em que quem recolhe é o banco ou a maquininha |
| `saldoDevedor` | O que ainda é cobrável do débito |
| `saldoCredor` | Crédito apropriado e ainda não usado |
