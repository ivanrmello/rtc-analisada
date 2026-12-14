# 5. Primeira consulta de débitos de CBS

## 5.0 Ensaie antes, sem gastar nada

Com `RTC_MODO=demo` no `.env`, a receita usa o **exemplo oficial da documentação** e não chama a Receita. Rode uma vez para ver como fica:

```powershell
python receitas\02-debitos-cbs-do-mes\debitos.py
```

**Segundo ensaio, já com a Receita, mas em ambiente de testes.** Desde 11/12/2026 existe a "produção restrita", um ambiente de testes da Apuração Assistida. Com `RTC_MODO=real` e `RTC_AMBIENTE=restrita` no `.env`, a receita fala com a Receita de verdade, mas no ambiente de testes. Assim você confere credencial e token sem mexer no ambiente de produção.

> A documentação ainda não diz se a produção restrita usa a mesma credencial da produção, nem se mostra dados reais ou de teste. Se a credencial for recusada ali, esse é o motivo provável.

## 5.1 Como funciona o pedido: a senha do banco

A consulta **não responde na hora**. É como pedir um extrato no banco:

```
1. Você pede              POST /debitos/12345678         → recebe uma SENHA (tíquete)
                                                            e um tempo estimado (tEASegundos)
2. Você pergunta "já?"    GET  /situacao/{tíquete}       → PENDENTE / EM_PROCESSAMENTO / CONCLUIDA
3. Ficou pronto           GET  /download/{tíquete}       → um LINK temporário (urlAssinada)
4. Você baixa             GET  {link}                    → o arquivo JSON com os débitos
```

As receitas fazem os 4 passos sozinhas. No passo 2, elas perguntam com intervalos cada vez maiores (1 min, 2, 4… até 15 min), porque o processamento pode levar **até 4 horas**.

## 5.2 ⚠️ Antes de rodar de verdade, saiba que

| Regra | Consequência |
|---|---|
| **4 pedidos por dia** por tipo de consulta e por credencial (zera à meia-noite) | Não fique testando à toa |
| Cada consulta só traz **o que mudou desde a última consulta concluída**, e nunca mais que os **últimos 8 dias** | Ver 5.4 |
| Se ninguém consultou nos últimos 3 meses, a primeira consulta começa no **dia 1º do mês atual** | A primeira consulta não traz meses anteriores |
| O arquivo fica disponível por **48 horas** | Baixe logo; a receita já baixa e guarda |
| A consulta usa o **CNPJ base** (8 primeiros dígitos) | Pode escrever o CNPJ completo no `.env`; a receita corta |

## 5.3 Rodar de verdade

1. No `.env`: `RTC_MODO=real`, com credencial e CNPJ preenchidos (capítulo 4).
2. Rode:

   ```powershell
   python receitas\02-debitos-cbs-do-mes\debitos.py
   ```

3. A receita pergunta `Continuar? (s/n)`. Digite `s`.
4. Aguarde. A tela mostra a situação a cada consulta. Pode deixar a janela aberta e ir fazer outra coisa.

Ao terminar, você recebe:

- um resumo por período na tela;
- `saida\debitos.csv` (abre no Excel), com uma linha por documento;
- o arquivo original em `saida\brutos\`.

## 5.4 Lendo o resultado: o que cada coluna quer dizer

Exemplo oficial (página de débitos, seção 7), uma NF-e de junho/2026:

```json
"cbs": {
  "excedente": 10,
  "apurado": 70,
  "inexigivel": 5,
  "suspenso": 15,
  "extinto": 10,
  "saldoDevedor": 40
}
```

| Coluna | Em português claro |
|---|---|
| `apurado` | Quanto de CBS a Receita calculou a partir do documento |
| `excedente` | Valor não processado por inconsistência com um documento vinculado |
| `inexigivel` | Parte que deixou de ser cobrável por evento posterior |
| `suspenso` | Parte com exigibilidade suspensa por causa do cClassTrib |
| `pgtoAntecipado` | Parte já paga antecipadamente (nota de débito vinculada) |
| `extinto` | Parte já quitada (compensada com crédito ou paga) |
| **`saldoDevedor`** | **O que ainda é cobrável.** Neste exemplo, 70 − 5 − 15 − 10 = **40** |

> 💡 **Campos com valor zero não aparecem no arquivo.** Se `suspenso` não está lá, é zero. A receita já trata isso.

**Por que você precisa da receita 04 (rotina diária):** o arquivo é um **"o que mudou"**, não um extrato completo. Se o escritório consulta só no fim do mês, perde tudo o que aconteceu antes dos últimos 8 dias. A [receita 04](../cookbooks/receitas/04-rotina-diaria-livro-cbs/) consulta todo dia e monta um "livro" completo, juntando os arquivos.

> ⚠️ **Se o ERP do cliente também consulta com a mesma credencial**, cada consulta "consome" a janela da outra: o escritório só recebe o que mudou depois da consulta do ERP. Combine com o cliente quem consulta, ou use credenciais separadas se o portal permitir. `[GAP NA DOCUMENTAÇÃO]`: a doc não trata desse caso.

➡️ **Próximo:** [6. Recolhimento pelo adquirente (RAD)](06-recolhimento-pelo-adquirente.md)

➡️ **Quando der erro:** [7. Erros em português claro](07-erros-em-portugues.md)
