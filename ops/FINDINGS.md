# NovaPay - O que encontramos (resumo para Priya Raman)

**2026-12-13.** Olhamos o servidor antigo de repasses (que paga os comerciantes às 18:00) e a `novapay-api` (o checkout). Só leitura: nada foi mudado.
Provas em `ops/INVENTORY.md`, correções em `ops/RUNBOOK.md`. Toda correção espera um OK antes de rodar.

Ordem por risco: primeiro o que pode desviar dinheiro hoje, depois o que já paga errado, depois o que pode parar ou perder os repasses.

## 1. Portas abertas
- **O que está errado:** o servidor de repasses aceita conexões de qualquer lugar da internet. A página de admin antiga (porta 8081) usa uma senha padrão e tem um botão para trocar a conta bancária dos repasses. O SSH (acesso remoto ao servidor) aceita login direto como root (usuário com poder total). O bucket (pasta na nuvem) dos recibos está público.
- **Dinheiro e clientes:** alguém de fora pode trocar a conta bancária e desviar o repasse do Bean & Bloom. Os recibos dos clientes podem ser lidos por qualquer pessoa. A senha da admin e o `LEGACY_TOKEN` (uma chave de acesso) ficaram expostos: devem ser tratados como vazados e trocados.
- **Status page:** Security, vermelho.
- **Runbook:** Ficha 3 - Portas abertas. Aprova: Sam Okafor (Segurança) e Priya Raman (servidor); Mei Chen (Payments) para a troca do token e para os recibos.

## 2. Repasses em dobro
- **O que está errado:** o repasse das 18:00 está agendado duas vezes (uma cópia esquecida da mudança de 2021). Cada noite o mesmo valor sai duas vezes.
- **Dinheiro e clientes:** 190647 centavos ($1.906,47) pagos a mais ao Bean & Bloom em 7 noites. Repete toda noite às 18:00 até ser corrigido. O que fazer com o dinheiro já pago é decisão de Payments; nós só entregamos a lista.
- **Status page:** Payouts, vermelho.
- **Runbook:** Ficha 2 - Repasses em dobro. Aprovam: Mei Chen (mexe com dinheiro) e Priya Raman (servidor).

## 3. Backups
- **O que está errado:** não há backup há 42 dias (o último é de 2026-10-31, e só dentro do próprio servidor). A rotina noturna roda, mas copia uma pasta que não existe e esconde o erro. O bucket de backups está vazio.
- **Dinheiro e clientes:** se o servidor ou o disco falhar, perdemos o histórico de repasses. Sem ele, fica difícil provar o que foi pago a cada comerciante.
- **Status page:** Data, vermelho.
- **Runbook:** Ficha 4 - Backups. Aprova: Priya Raman (Sam Okafor se faltar permissão; Rachel Kim se virar custo mensal).

## 4. Disco
- **O que está errado:** o disco do servidor está 93% cheio. Quase tudo é um único log de depuração (registro de testes) que cresce sem parar. O alarme só toca em 97% e não avisa ninguém.
- **Dinheiro e clientes:** quando o disco encher, o repasse das 18:00 para e os comerciantes não recebem.
- **Status page:** Legacy server, amarelo.
- **Runbook:** Ficha 1 - Disco. Aprova: Priya Raman. Avisar Mei Chen antes de limpar o log, porque ele é a prova dos repasses em dobro (salvar a prova primeiro).

## 5. Alarme da API
- **O que está errado:** a `novapay-api` está saudável (zero erros em 7 dias), mas nenhum alarme olha para ela e nenhum alarme avisa uma pessoa.
- **Dinheiro e clientes:** se o checkout quebrar, os clientes não conseguem pagar e só saberemos quando um comerciante reclamar.
- **Status page:** Checkout, amarelo.
- **Runbook:** Ficha 5 - Alarme da API. Aprova: Priya Raman; Rachel Kim pelo custo mensal (pequeno).

## O que pedimos à Priya
- OK para começar hoje, antes das 18:00 (hora do servidor), pela Ficha 3 e pela Ficha 2.
- Chamar Sam Okafor (Segurança) e Mei Chen (Payments), que também precisam aprovar.
- Definir com Sam Okafor um prazo para trocar a senha da admin e o `LEGACY_TOKEN`.
- Decidir qual pasta do servidor é a certa para o backup (Ficha 4, passo 1).
