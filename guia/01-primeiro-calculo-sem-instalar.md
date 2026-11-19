# 1. Primeiro cálculo sem instalar nada

**Você vai precisar de:** um navegador (Chrome, Edge ou Firefox). Só isso.
**Risco:** zero. Nada aqui usa dados de cliente, login ou cota.

A Receita mantém um **piloto público** da Calculadora da Reforma em
`https://piloto-cbs.tributos.gov.br/servico/calculadora-consumo/`.

- É a mesma calculadora do repositório oficial `calculadora-rtc-regime-regular`, em versão mais nova.
- O endereço aparece no próprio código-fonte oficial.
- Em 19/11/2026 estava no ar, sem login.

> ⚠️ É um ambiente **piloto**: pode mudar ou sair do ar, e não tem termos próprios publicados. **Use apenas dados fictícios.**

---

## Passo 1: o seu primeiro GET, pela barra de endereço (2 min)

Um **GET** é um pedido do tipo "me mostra". O navegador faz GET toda vez que você abre um site, então você já faz isso todo dia.

1. Copie este endereço e cole na barra do navegador:

   ```
   https://piloto-cbs.tributos.gov.br/servico/calculadora-consumo/api/calculadora/dados-abertos/versao
   ```

2. Aperte Enter. Vai aparecer algo assim (os valores mudam com o tempo):

   ```json
   {"ambiente":"apr","dataVersaoDb":"2026-11-09","descricaoVersaoDb":"Nova tabela de Classificações Tributárias (IT 2025.002 v.1.71), publicada em 30/10/2026.","versaoApp":"1.7.1-2beedf45","versaoDb":"V0073"}
   ```

🎉 **Você acabou de chamar uma API.** Isso é um JSON. Leia como uma planilha de uma linha:

| ambiente | dataVersaoDb | descricaoVersaoDb | versaoApp | versaoDb |
|---|---|---|---|---|
| apr | 2026-11-09 | Nova tabela de Classificações… | 1.7.1-… | V0073 |

**Por que isso importa:** `dataVersaoDb` diz **de quando é a tabela de regras** que a calculadora está usando. Antes de confiar num cálculo, confira se a tabela de cClassTrib é a mais recente.

## Passo 2: um GET com pergunta (3 min)

Agora uma consulta que responde a uma pergunta fiscal: *"o que significa o cClassTrib 000001 hoje?"*

```
https://piloto-cbs.tributos.gov.br/servico/calculadora-consumo/api/calculadora/dados-abertos/classificacoes-tributarias/cbs-ibs/class-trib/000001?data=2026-11-19
```

Repare na anatomia do endereço:

```
https://piloto-cbs...gov.br/.../dados-abertos/classificacoes-tributarias/cbs-ibs/class-trib/000001 ? data=2026-11-19
└──────── o balcão ────────┘└────────────── o guichê ──────────────────────────┘└ o código ┘ └ a pergunta ┘
```

Na resposta, procure:

- `"descricao": "Situações tributadas integralmente pelo IBS e CBS."`
- `"percentualReducaoCbs": 0.0` (sem redução)
- `"indicaApropriacaoCreditoAdquirenteCbs": true` (o comprador pode se creditar)

**Experimente:** troque `000001` por outro cClassTrib que você usa no escritório.

E mais uma, a alíquota de referência da CBS (União) numa data:

```
https://piloto-cbs.tributos.gov.br/servico/calculadora-consumo/api/calculadora/dados-abertos/aliquota-uniao?data=2026-11-19
```

A resposta é `{"aliquotaReferencia":0.9}`, a alíquota de teste da CBS em 2026.

> 💡 Se você trocar a data para 2027, a resposta é um erro "Alíquota não encontrada". **Não é defeito seu.** A tabela do piloto só tem alíquotas de referência para 2026. A partir de 2027, o cálculo exige que você informe as alíquotas (campo `aliquotasNominais`).

## Passo 3: um cálculo completo pela tela (10 min)

O piloto tem uma tela de simulação, sem código nenhum.

1. Abra https://piloto-cbs.tributos.gov.br/servico/calculadora-consumo/calculadora
2. No cartão **"Regime Regular e Simples Nacional"**, clique em **Acessar**.
3. Em **Dados da Operação**, preencha:
   - Data do Fato Gerador: hoje;
   - UF e Município: os do seu escritório;
   - Tipo de Documento Fiscal: NF-e.
4. Em **Item da Operação**, preencha:
   - CST `000`;
   - cClassTrib `000001`;
   - Base de Cálculo do Regime Regular `1000`.
5. Clique em **Incluir** e veja o **Resultado Total**.
6. 🔑 **O pulo do gato:** clique na aba **"Chamadas de API"**, no topo. Ali aparece **o JSON exato que a tela mandou para a API** e o que voltou.
   - É o mesmo pedido que os scripts deste repositório fazem.
   - Você acabou de ver por dentro como uma tela "conversa" com uma API.

Para uma NF-e de R$ 1.000,00 em novembro de 2026 com cClassTrib 000001, o resultado é:

| Tributo | Alíquota | Valor |
|---|---|---|
| CBS | 0,90% | R$ 9,00 |
| IBS estadual | 0,10% | R$ 1,00 |
| IBS municipal | 0,00% | R$ 0,00 |

E a calculadora explica o porquê, em português ("memória de cálculo"):

> Operação de consumo com enquadramento legal em LC 214/2025, tributada conforme Tributação integral. A base de cálculo utilizada é de R$ 1.000,00, com alíquota de 0,90%.

## E o Swagger?

O "cardápio" técnico da API está em
https://piloto-cbs.tributos.gov.br/servico/calculadora-consumo/api/swagger-ui.html

Ele é ótimo para **ler** quais guichês existem e quais campos cada um aceita.

> ⚠️ **Pegadinha verificada em 19/11/2026:** o botão "Try it out" do Swagger **do piloto** não funciona. Ele tenta chamar uma porta interna do servidor (ex.: `:15029`) que não responde de fora.
> - Use o Swagger do piloto só para consulta.
> - Para testar POSTs, use a aba "Chamadas de API" da tela, a receita 01 do cookbook ou a calculadora instalada no seu computador (capítulo 3), onde o "Try it out" funciona.

---

✅ **Você aprendeu:** o que é GET, como ler um JSON, como uma URL carrega uma pergunta e como uma tela usa uma API por baixo.

➡️ **Próximo:** [2. Preparar o computador](02-preparar-o-computador.md), para rodar cálculos em lote a partir de uma planilha.
