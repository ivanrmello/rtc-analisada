# 2. Preparar o computador para rodar as receitas (Windows)

**Você vai precisar de:** um computador com Windows 10/11 e internet. Não precisa de permissão especial: o Python instala só para o seu usuário.
**Tempo:** cerca de 20 minutos.

## 2.1 Instalar o Python

1. Abra https://www.python.org/downloads/ e baixe a versão mais recente para Windows.
2. Rode o instalador e **marque a caixinha "Add python.exe to PATH"** antes de clicar em *Install Now*.
   - Essa caixinha é o erro nº 1 de quem começa. Sem ela, o Windows não "acha" o Python.
3. Para conferir, abra o **PowerShell** (tecla Windows, digite `PowerShell`, Enter) e digite:

```powershell
python --version
```

Deve aparecer algo como `Python 3.13.x`. Se aparecer "não reconhecido", reinstale marcando a caixinha.

## 2.2 Baixar este repositório

- **Sem Git:** no GitHub, clique em **Code → Download ZIP** e descompacte, por exemplo, em `Documentos\rtc-analisada`.
- **Com Git:** `git clone <endereço do repositório>`.

## 2.3 Preparar a pasta de receitas (uma vez só)

No PowerShell, entre na pasta `cookbooks`:

```powershell
cd $HOME\Documents\rtc-analisada\cookbooks
```

Crie um "ambiente" isolado. É uma caixinha onde ficam as bibliotecas deste projeto, sem bagunçar o resto do computador:

```powershell
python -m venv .venv
```

Ative a caixinha. O começo da linha do PowerShell passa a mostrar `(.venv)`:

```powershell
.\.venv\Scripts\Activate.ps1
```

> Se aparecer um erro vermelho falando de "execução de scripts desabilitada", rode este comando uma vez e tente de novo. Ele só vale para o seu usuário:
>
> ```powershell
> Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
> ```

Instale as duas bibliotecas usadas (`requests`, para conversar com APIs, e `python-dotenv`, para ler o cofre de senhas):

```powershell
pip install -r requirements.txt
```

Crie o seu arquivo-cofre a partir do modelo:

```powershell
Copy-Item .env.example .env
```

Abra o `.env` no Bloco de Notas: `notepad .env`. Por enquanto **não mude nada**:

- `RTC_MODO=demo` faz as receitas da Apuração Assistida usarem os exemplos oficiais, sem chamar a Receita;
- `CALCULADORA_URL` aponta para o piloto público.

## 2.4 Rodar a primeira receita

```powershell
python receitas\01-primeiro-calculo-cbs-ibs\primeiro_calculo.py
```

Resultado esperado:

```
Item 1  (base de cálculo R$ 1000.00)
  CBS  ........   0.90%  =  R$ 9.00
  IBS estadual    0.10%  =  R$ 1.00
  ...
TOTAL da nota: CBS R$ 9.00 | IBS R$ 1.00
```

Agora uma planilha inteira (4 itens em 2 notas):

```powershell
python receitas\06-calculo-em-lote-planilha\lote.py
```

Abra no Excel o arquivo `saida\itens_exemplo_calculado.csv`. Dois itens calculam e dois voltam com erro **de propósito**, para você ver como os erros aparecem:

- `REG-005`: cClassTrib `999999` não existe;
- `REG-013`: o NCM 2203 (cerveja) exige informar o Imposto Seletivo.

## Toda vez que voltar a usar

Abra o PowerShell, entre na pasta e ative a caixinha:

```powershell
cd $HOME\Documents\rtc-analisada\cookbooks
```

```powershell
.\.venv\Scripts\Activate.ps1
```

➡️ **Próximo:** [3. Calculadoras no seu computador](03-calculadoras-no-computador.md) (opcional: para trabalhar com dados reais de clientes sem que eles saiam da sua máquina) ou direto para o [4. Credencial e token](04-credencial-e-token.md).
