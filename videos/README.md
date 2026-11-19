# Série "Baby Steps": APIs da Reforma Tributária para contadores

**Público:** contadoras e contadores experientes em tributação, com pouca ou nenhuma intimidade com tecnologia.
**Promessa da série:** "Em 8 episódios curtos, você sai do *nunca vi uma API* para uma rotina automática que confere a CBS dos seus clientes, sem virar programador."

## Princípios de roteiro

1. **Um medo por episódio.** Cada vídeo nomeia um medo ("vou quebrar alguma coisa", "vou vazar dado do cliente") e termina com ele resolvido.
2. **Analogia antes do termo.** Primeiro "crachá de visitante", depois "token".
3. **Ganho visível em até 3 minutos.** Algo aparece na tela funcionando logo no começo.
4. **Risco zero até o episódio 5.** Os episódios 1 a 4 usam só o piloto público e o modo demonstração. Dado real e credencial só no 6.
5. **Mesmo cenário em toda a série.** Cliente fictício "Padaria Pão de Ló Ltda.", CNPJ 12.345.678/0001-95, São Paulo/SP. NF-e de R$ 1.000,00 com cClassTrib 000001. A repetição dá segurança.

## Mapa da série

| Ep. | Título | Medo que resolve | Ao final, a pessoa… | Duração |
|---|---|---|---|---|
| 1 | [API não morde: sua primeira consulta em 2 minutos](episodios.md#ep-1) | "Isso é coisa de programador" | fez um GET pelo navegador e leu um JSON | 6 min |
| 2 | [A tela e o bastidor: um cálculo de CBS e IBS pela calculadora da Receita](episodios.md#ep-2) | "Não sei o que acontece por trás" | simulou uma nota e viu o JSON que a tela envia | 8 min |
| 3 | [Instalando o Python sem trauma](episodios.md#ep-3) | "Vou estragar meu computador" | rodou a receita 01 | 9 min |
| 4 | [Da planilha à API: revisando o cadastro fiscal de um cliente](episodios.md#ep-4) | "Vou ter que digitar tudo de novo" | rodou um CSV inteiro e achou erros de cClassTrib | 8 min |
| 5 | [Apuração Assistida explicada: a senha do banco e o crachá de visitante](episodios.md#ep-5) | "Não entendo esse tal de token" | entendeu credencial, token, tíquete e janela de 8 dias, em modo demo | 9 min |
| 6 | [Credencial na mão: a primeira consulta real de débitos de CBS](episodios.md#ep-6) | "Vou vazar a senha do cliente" | gerou a credencial, guardou no `.env` e baixou o arquivo real | 10 min |
| 7 | [O funil do crédito: por que o crédito das notas não é o crédito disponível](episodios.md#ep-7) | "Não sei explicar isso ao cliente" | leu o funil apurado → apropriado → utilizado → saldo | 7 min |
| 8 | [Piloto automático: a rotina diária que não perde nenhum débito](episodios.md#ep-8) | "Vou esquecer de consultar" | agendou a receita 04 no Windows | 9 min |

Bônus (opcionais): **B1** "Simples Nacional na calculadora: cAtivSN e Fator R" e **B2** "Gerando o DARF de CBS com segurança".

Roteiros completos em [episodios.md](episodios.md).

## Checklist geral de gravação (vale para todos)

- [ ] Usar um **perfil limpo** do navegador (sem favoritos, histórico ou abas de clientes)
- [ ] Usar um **usuário do Windows de gravação** ou pasta `C:\gravacao` (o caminho não mostra o nome real)
- [ ] Aumentar a fonte do PowerShell (Ctrl + roda do mouse) e do navegador (zoom de 125–150%)
- [ ] Desligar notificações (Windows: "Não perturbe"; fechar Outlook, Teams e WhatsApp Web)
- [ ] Deixar o `.env` com `RTC_MODO=demo` (exceto no ep. 6, com os cuidados do ep. 6)
- [ ] **Nunca** mostrar: `client_secret`, token (`eyJ...`), `urlAssinada`, CNPJ ou chave de nota de cliente real
- [ ] Ao fim de cada gravação, rever o vídeo procurando segredos antes de publicar
