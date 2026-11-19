# rtc-analisada

Análise das ferramentas oficiais da **Reforma Tributária do Consumo** (CBS, IBS e IS: EC 132/2023, LC 214/2025) publicadas pela Receita Federal, traduzidas para **contadoras e contadores** que têm receio de tecnologia.

## O que tem aqui

| Pasta | Para quem | O que é |
|---|---|---|
| [`guia/`](guia/) | quem nunca usou uma API | **Entregável 1:** do zero à primeira consulta, em 7 capítulos curtos |
| [`cookbooks/`](cookbooks/) | quem quer automatizar | **Entregável 2:** 8 receitas em Python comentadas, com modo demonstração |
| [`videos/`](videos/) | quem vai gravar | **Entregável 3:** série "Baby Steps" com 8 episódios e 2 bônus roteirizados |
| [`analise/`](analise/) | quem quer conferir | **Fase 0:** dissecação técnica com citação arquivo:linha, lacunas e divergências |
| [`fontes/`](fontes/) | auditoria | cópias datadas das fontes oficiais |
| [`PROMPT.md`](PROMPT.md) | quem vai repetir a análise | o prompt de trabalho revisado |

## Em 30 segundos

A Receita publicou **dois tipos** de ferramenta, e misturar os dois é a principal fonte de confusão:

1. **Calculadoras RTC** (3 repositórios no GitHub, mais um **piloto público online**)
   - **simulam** CBS/IBS/IS e consultam tabelas (cClassTrib, CST, NCM, NBS);
   - não pedem login e não usam dado real;
   - é por elas que se começa.
2. **Apuração Assistida da CBS** (docs.receitafederal.gov.br)
   - API na nuvem que mostra o que a Receita **já apurou** do contribuinte (débitos, créditos, pagamentos, recolhimentos) e gera DARF;
   - exige credencial gov.br e OAuth2, responde de forma assíncrona e permite 4 pedidos por dia;
   - **cada consulta só traz o que mudou nos últimos 8 dias**, por isso é preciso uma rotina diária.

Detalhes, armadilhas e lacunas: [`analise/00-mapa-geral.md`](analise/00-mapa-geral.md).

## Comece por aqui

1. Leia [`guia/README.md`](guia/README.md).
2. Faça o [capítulo 1](guia/01-primeiro-calculo-sem-instalar.md): só com o navegador, em 15 minutos.

> Nada neste repositório é orientação tributária. As ferramentas calculam com o que você informa.
