# 4. Credencial e token da Apuração Assistida da CBS

A partir daqui os dados são **reais**. Vamos devagar.

> Fontes: manual "Receita Integra – Documentação Técnica" v1.4 (17/07/2026), em `fontes/receita-integra/`, e a página de regras comuns da Apuração Assistida.

## 4.1 O que é cada coisa (a analogia do prédio)

| No prédio | Na Receita | Dura |
|---|---|---|
| Cadastro da empresa na portaria | **Credencial**: `client_id` (usuário) + `client_secret` (senha) | até você gerar outra |
| Crachá de visitante | **Token** (`access_token`) | **1 hora** |
| Guichê | Endpoint (débitos, créditos…) | — |

Você mostra a credencial na portaria (`https://api.receitafederal.gov.br/token`), recebe o crachá e apresenta o crachá em cada guichê.

**Regra que pega todo mundo:** só dá para tirar **2 crachás por hora**. Por isso os programas guardam o crachá e o reaproveitam até vencer. As receitas deste repositório já fazem isso: o crachá fica guardado em `cookbooks\.cache\token.json`.

## 4.2 Quem pode gerar a credencial

Segundo o manual, o serviço **"Gerar Credencial de Acesso para API"** está em dois portais:

- Portal de Serviços da Receita Federal: https://servicos.receitafederal.gov.br
- Portal Nacional da Tributação sobre Bens e Serviços: https://consumo.tributos.gov.br

Requisitos:

- estar **logado com a conta gov.br**;
- **sem** certificado e-CNPJ, ser **representante legal ou procurador** da empresa;
- a credencial deve ser **da matriz** (a página de regras comuns exige "credenciais válidas para o estabelecimento matriz").

**Para o escritório contábil:** isso significa ter procuração do cliente que permita esse serviço, ou o cliente gerar a credencial e entregá-la ao escritório por um canal seguro.

> `[GAP NA DOCUMENTAÇÃO]` O manual não mostra as telas do serviço, não diz qual tipo de procuração é exigida, não informa se a credencial expira nem como revogá-la. Confira no portal na hora de gerar.

## 4.3 Guardar a credencial com segurança

1. **Nunca** cole o `client_secret` em e-mail, WhatsApp, planilha compartilhada ou print.
2. Guarde no cofre de senhas do escritório (Bitwarden, 1Password, KeePass…).
3. Para usar nas receitas, abra o `.env` da pasta `cookbooks` (`notepad .env`) e preencha:

   ```
   RTC_MODO=real
   RECEITA_CLIENT_ID=o-client-id-que-voce-recebeu
   RECEITA_CLIENT_SECRET=o-client-secret-que-voce-recebeu
   CNPJ=12.345.678/0001-95
   ```

4. O `.env` está no `.gitignore`: ele **nunca** vai para o GitHub.
5. **Uma credencial por cliente.** Para vários clientes, mantenha uma pasta `cookbooks` (com seu `.env`) para cada um, ou adapte as receitas.

## 4.4 Como o token é pedido (por dentro)

Segundo o diagrama do manual, o pedido do token é um **POST** para `https://api.receitafederal.gov.br/token` com três informações:

- `client_id`
- `client_secret`
- `grant_type=client_credentials`

A resposta traz o `access_token`.

> `[GAP NA DOCUMENTAÇÃO]` O manual não diz o formato exato do envio. As receitas mandam como formulário (`application/x-www-form-urlencoded`), que é o padrão da RFC 6749 citada pelo próprio manual. Se o seu pedido de token falhar com 400 ou 401 mesmo com a credencial certa, esse é o primeiro ponto a investigar. Abra uma issue neste repositório contando o que aconteceu.

Daí em diante, todo pedido leva no cabeçalho:

```
Authorization: Bearer <access_token>
```

➡️ **Próximo:** [5. Primeira consulta de débitos](05-primeira-consulta-de-debitos.md)
