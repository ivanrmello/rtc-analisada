# 3. Calculadoras rodando no seu computador (opcional)

**Por que instalar se existe o piloto?**

1. **Sigilo:** com a calculadora no seu computador, os dados dos clientes **não saem da sua máquina**.
2. **Estabilidade:** o piloto pode mudar ou sair do ar.
3. **Simples Nacional e DANFSe:** a API dessas duas ferramentas só está disponível instalando.
4. **Swagger que funciona:** o "Try it out" funciona localmente.

> ℹ️ Estes passos vêm do README oficial, corrigidos com o que encontramos no código (as notas estão em `analise/`). **Executados em 16/12/2026** no Windows 11, com regime regular 1.7.3, Simples Nacional 1.0.2 e gerador de DANFSe 1.0.0. As ferramentas mudam com frequência; se algo diferir na sua máquina, o README oficial manda.

**Tempo:** 40 a 60 minutos na primeira vez (o computador baixa bastante coisa).
**Precisa de:** internet, uns 2 GB livres e permissão para instalar programas.

---

## 3.1 Pré-requisito: Java 25 (JDK)

As calculadoras são escritas em Java. O "JDK" é o motor que roda o programa.

> ⚠️ **Precisa ser o Java 25 ou superior.** Desde as versões 1.7.3 (regime regular) e 1.0.2 (Simples Nacional), os dois projetos exigem Java 25 (`pom.xml`, `<java.version>25</java.version>`; README oficial: "Java 25 ou superior"). Com o Java 21, a calculadora para ao ligar com o erro `release version 25 not supported`. Curiosidade: o banco de regras (Flyway) ainda gera com o 21; quem falha é a compilação.

1. Instale um JDK 25. Por exemplo, o **Eclipse Temurin 25** (https://adoptium.net), opção *Windows x64 .msi*.
   - No instalador, **ative "Set JAVA_HOME variable"**.
   - O script oficial (`mvnw.cmd`) para com o erro `JAVA_HOME not found` se essa variável não existir, e o README oficial não avisa isso.
   - Atalho: o instalador do próprio Windows faz tudo com um comando (pode pedir confirmação de administrador):

     ```powershell
     winget install --id EclipseAdoptium.Temurin.25.JDK -e
     ```

2. Feche e reabra o PowerShell e confira:

```powershell
echo $env:JAVA_HOME
```

```powershell
& "$env:JAVA_HOME\bin\java" -version
```

O primeiro deve mostrar uma pasta do JDK 25; o segundo, a versão 25.

> 💡 **Já tinha outro Java instalado?** Pode deixar. O `java -version` "puro" às vezes continua mostrando a versão antiga, porque o Windows acha primeiro outro Java no PATH. Não tem problema: o `mvnw.cmd` usa o Java que está no `JAVA_HOME`. O que importa é o `JAVA_HOME` apontar para o JDK 25. Se precisar ajustar só para o seu usuário:
>
> ```powershell
> [Environment]::SetEnvironmentVariable('JAVA_HOME', 'C:\caminho\do\jdk-25', 'User')
> ```

Você também precisa do **Git** (https://git-scm.com/download/win): o Simples Nacional precisa de arquivos de outro repositório.

---

## 3.2 Calculadora do regime regular (CBS, IBS e IS)

```powershell
cd $HOME\Documents
```

```powershell
git clone https://github.com/ReceitaFederal/calculadora-rtc-regime-regular.git
```

```powershell
cd calculadora-rtc-regime-regular
```

**Gere o banco de regras.** É obrigatório: sem ele a calculadora não liga. Rode sempre **de dentro da pasta do projeto**.

```powershell
mkdir calculadora\db
```

```powershell
.\mvnw.cmd flyway:migrate "-Dflyway.configFiles=flyway\flyway-pro.conf" --batch-mode --errors
```

> As aspas em `"-Dflyway..."` são necessárias no PowerShell; o README oficial mostra sem aspas porque usa o `cmd`.

Confira se o arquivo foi criado:

```powershell
dir calculadora\db\calculadora-pro.db
```

**Ligue a calculadora.** Deixe esta janela aberta; ela fica "rodando":

```powershell
.\mvnw.cmd spring-boot:run "-Dspring-boot.run.profiles=offline"
```

Quando aparecer `Started ...Application`, abra no navegador:

- Swagger: http://localhost:8080/api/swagger-ui.html
- Teste rápido: http://localhost:8080/api/calculadora/dados-abertos/versao

Para usar as receitas com a sua calculadora local, troque no `.env` do cookbook:

```
CALCULADORA_URL=http://localhost:8080/api/calculadora
```

**Pegadinhas conhecidas:**

- **Ao ligar, a calculadora tenta falar com o piloto da Receita** para comparar versões. Sem internet, ela só mostra um aviso (`WARN`) e segue funcionando.
- `mvnw.cmd clean package` (gerar o `.jar`) **roda os testes**, que exigem o banco já gerado.

---

## 3.3 Calculadora do Simples Nacional

Antes de instalar, saiba o que ela faz e o que não faz:

- ✅ Calcula IBS/CBS de uma nota de optante e lista as atividades (`cAtivSN`) com anexo e situação do Fator R.
- ❌ **Não** calcula RBT12, faixa, folha nem Fator R. Você informa as alíquotas efetivas (vindas do PGDAS-D).
- ❌ Só calcula datas **a partir de 01/01/2027**.

```powershell
cd $HOME\Documents
```

```powershell
git clone https://github.com/ReceitaFederal/calculadora-rtc-simples-nacional.git
```

```powershell
cd calculadora-rtc-simples-nacional
```

⚠️ **Os scripts do banco NÃO estão neste repositório.** O README oficial aponta para o lugar errado. Eles estão no repositório do regime regular (clonado no 3.2). Copie a pasta:

```powershell
Copy-Item -Recurse ..\calculadora-rtc-regime-regular\flyway .\flyway
```

```powershell
mkdir calculadora\db
```

```powershell
.\mvnw.cmd flyway:migrate "-Dflyway.configFiles=flyway\flyway-pro.conf" --batch-mode --errors
```

```powershell
.\mvnw.cmd spring-boot:run "-Dspring-boot.run.profiles=offline"
```

⚠️ A porta é a **8082** (o README cita 8080 em alguns trechos, mas o código usa 8082):

- Swagger: http://localhost:8082/api/swagger-ui.html
- Atividades do Simples em 2027: http://localhost:8082/api/calculadora/simples-nacional/atividades?data=2027-01-01

Se for rodar junto com o regime regular, as portas são diferentes (8080 × 8082), então os dois podem ficar ligados ao mesmo tempo.

---

## 3.4 Gerador do PDF da NFS-e (DANFSe)

Este é em Go e **tem Dockerfile**. O caminho mais simples é o Docker Desktop (https://www.docker.com/products/docker-desktop/).

```powershell
cd $HOME\Documents
```

```powershell
git clone https://github.com/ReceitaFederal/calculadora-rtc-gerador-danfse.git
```

```powershell
cd calculadora-rtc-gerador-danfse
```

```powershell
docker build -t danfse .
```

```powershell
docker run --rm -p 8090:8080 danfse
```

> Usamos a porta **8090** do seu computador para não brigar com a calculadora do regime regular, que usa 8080. No `.env` do cookbook, coloque `DANFSE_URL=http://localhost:8090/api/danfse`.

- Swagger: http://localhost:8090/api/swagger-ui/
- Ele recebe o **XML autorizado** da NFS-e nacional e devolve o **PDF**.
- Limite padrão de 5 MiB por XML.
- Opções: `stc=1` (substituída) ou `stc=2` (cancelada) para marca d'água; `canhoto=false` para tirar o canhoto.

---

➡️ **Próximo:** [4. Credencial e token da Apuração Assistida](04-credencial-e-token.md)
