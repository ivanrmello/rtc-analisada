# Guia do zero: APIs da Reforma Tributária para contadoras e contadores

> Para quem **nunca usou uma API** e tem receio de tecnologia. Você não vai precisar programar nada para chegar ao fim do capítulo 1.

## Antes de tudo: o que é uma API, em uma frase

É um **balcão de atendimento para programas**. Em vez de você clicar numa tela, um programa faz um pedido escrito num formato combinado e recebe a resposta também escrita. É como mandar um formulário preenchido e receber o formulário de volta com o resultado.

## Os dois "balcões" da Receita

| | 🧮 **Calculadoras da Reforma** | 🏛️ **Apuração Assistida da CBS** |
|---|---|---|
| Para quê | **Simular** CBS, IBS e IS de uma nota e consultar tabelas (cClassTrib, CST, NCM…) | Ver o que a Receita **já apurou** do seu cliente: débitos, créditos, pagamentos. E gerar DARF |
| Precisa de login? | **Não** | Sim: gov.br + credencial da empresa |
| Usa dados reais? | Não, só o que você digitar | **Sim** |
| Dá para errar feio? | Não | Gasta a cota do dia; DARF gerado é real |
| Resposta | Na hora | Fica pronta em minutos (até 4 h) |

👉 **Comece pelas calculadoras.** Quando estiver à vontade, vá para a Apuração Assistida.

## A trilha

| Capítulo | Você vai conseguir… | Tempo | Precisa instalar? |
|---|---|---|---|
| [0. Glossário sem medo](00-glossario.md) | entender as 12 palavras que aparecem em tudo | 10 min | nada |
| [1. Primeiro cálculo sem instalar nada](01-primeiro-calculo-sem-instalar.md) | fazer uma consulta e um cálculo de verdade pelo navegador | 15 min | nada |
| [2. Preparar o computador (Python)](02-preparar-o-computador.md) | rodar as receitas prontas do cookbook | 20 min | Python |
| [3. Calculadoras no seu computador](03-calculadoras-no-computador.md) | ter a calculadora rodando localmente (dados de cliente não saem da máquina) | 40–60 min | Java 25 |
| [4. Credencial e token da Apuração Assistida](04-credencial-e-token.md) | gerar o `client_id`/`client_secret` e entender o token | 20 min + burocracia | nada |
| [5. Primeira consulta de débitos de CBS](05-primeira-consulta-de-debitos.md) | baixar e ler o arquivo de débitos do cliente | 15 min + espera da Receita | Python |
| [6. Recolhimento pelo adquirente (RAD)](06-recolhimento-pelo-adquirente.md) | pagar a CBS da nota do fornecedor para garantir o crédito, e conferir que deu certo | 30 min | Python (para a receita 09) |
| [7. Erros em português claro](07-erros-em-portugues.md) | saber o que fazer quando der errado | consulta | — |

## Regras de ouro

1. **Credencial é como a senha do banco do cliente.** O `client_secret` nunca vai para e-mail, WhatsApp, print de tela ou GitHub.
2. **No piloto público, só dados fictícios.**
3. **Antes de apertar "enviar" na Apuração Assistida**, lembre: são só 4 pedidos por dia, por tipo de consulta.
4. **Nada aqui é orientação tributária.** As ferramentas calculam com o que você informa; a classificação correta continua sendo trabalho do profissional.

> Todas as afirmações técnicas deste guia vêm das fontes oficiais listadas em [../analise/00-mapa-geral.md](../analise/00-mapa-geral.md), conferidas em 19/11/2026.
