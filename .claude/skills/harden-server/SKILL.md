---
name: harden-server
description: Use para conferir o servidor antigo de repasses da NovaPay (novapay-payouts-legacy) e a função novapay-api contra o specs/security-rules.md (regras do Sam Okafor) e para corrigir as brechas encontradas, uma de cada vez e só com o OK da pessoa. Use quando pedirem uma conferência de segurança, um hardening, ou "o servidor ainda quebra alguma regra?".
---

# Hardening do servidor antigo e da novapay-api

Todos os comandos rodam da pasta do repositório `novapay-infra-ops`, com `export PATH="$HOME/.local/bin:$PATH"`
(o `aws` e o `novapay` ficam lá). Identidade `novapay-agent`, só `us-east-1`. Servidor `i-0f4c328e0183c580d`,
security group `sg-084c68a966c36684d` (`novapay-legacy-sg`). Nunca mostrar segredos (POLICY §2).

## 1. Ler as regras

- `cat -n specs/security-rules.md`: regras 1 a 5 e 7 são conferidas aqui; a regra 6 (plano, OK e nota) é como trabalhamos.
- Ler também `POLICY.md` e `CLAUDE.md` ("Regras de segurança (Sam Okafor)").
- Hora do servidor: `TZ=America/Chicago date`. Não mexer no servidor entre 17:30 e 18:30 (repasse das 18:00).

## 2. Conferir, só leitura

1. Estado do servidor: `aws ec2 describe-instances --instance-ids i-0f4c328e0183c580d --query 'Reservations[0].Instances[0].State.Name' --output text`.
   Se estiver `stopped`: `novapay legacy start` (ele se desliga sozinho depois de 30 minutos parado).
2. Chamar o agente **security-reviewer** (só leitura; esperar a resposta completa), pedindo uma linha por conferência:

| Conferência | Regra | Comando (só leitura) | OK quando |
|---|---|---|---|
| SSH | 1 | `aws ec2 describe-security-groups --group-ids sg-084c68a966c36684d --query 'SecurityGroups[0].IpPermissions'` + `aws ssm describe-instance-information --filters Key=InstanceIds,Values=i-0f4c328e0183c580d --query 'InstanceInformationList[0].PingStatus' --output text` | nenhuma regra da 22 vinda de `0.0.0.0/0` ou `::/0`, e SSM `Online` |
| Login de root | 2 | SSM: `sudo sshd -T \| grep -i permitrootlogin` | `permitrootlogin no` |
| Página de admin | 3 | o mesmo `describe-security-groups` (porta 8081) + SSM `sudo ss -tlnp \| grep 8081` | nenhuma regra da 8081 vinda da internet |
| Retenção dos logs | 4 | `aws logs describe-log-groups --log-group-name-pattern novapay --query 'logGroups[].[logGroupName,retentionInDays]' --output text` | `/aws/lambda/novapay-api` com `30` |
| Alarme da API | 5 | `aws cloudwatch describe-alarms --query 'MetricAlarms[?Namespace==\`AWS/Lambda\` && MetricName==\`Errors\`].[AlarmName,Dimensions[0].Value,StateValue]' --output text` | um alarme em `Errors` com `FunctionName=novapay-api` |
| Alarme do status | 7 | `aws cloudwatch describe-alarms --alarm-names novapay-status-errors --query 'MetricAlarms[].[AlarmName,Namespace,MetricName,Dimensions[0].Value,StateValue]' --output text` | o alarme `novapay-status-errors` existe, em `AWS/Lambda` `Errors` com `FunctionName=novapay-status` |

Comandos no servidor só pelo SSM Run Command (`AWS-RunShellScript`, helper `ssm_run` da skill `ssm-inventory`), nunca SSH.

## 3. Planejar

Uma mudança por brecha, cada uma com o comando, a **Conferência** e o **Desfazer**:

| Brecha | Mudança | Conferência | Desfazer |
|---|---|---|---|
| SSH | antes, salvar o SG: `describe-security-groups ... > $HOME/novapay-evidence/sg-084c68a966c36684d-antes.json` (`mkdir -p -m 700`, `chmod 600`); depois `aws ec2 revoke-security-group-ingress --group-id sg-084c68a966c36684d --protocol tcp --port 22 --cidr 0.0.0.0/0` | SG sem regra da 22; SSM `Online` e um comando `hostname` com `Success`; de fora, `timeout 6 bash -c "</dev/tcp/<IP>/22"` não conecta | só com OK do Sam, e de preferência um `/32`; nunca reabrir para `0.0.0.0/0` sem o OK escrito dele (o JSON salvo tem o estado de antes) |
| Login de root | pelo SSM: copiar `/etc/ssh/sshd_config.d/00-legacy.conf` para `/root/novapay-disabled/` (`install -d -m 700`), escrever `PermitRootLogin no`, `sshd -t` e só então `systemctl restart sshd` (se o teste falhar, restaurar a cópia) | `sshd -T \| grep -i permitrootlogin` → `no` | restaurar a cópia de `/root/novapay-disabled/` e reiniciar o sshd |
| Página de admin | `aws ec2 revoke-security-group-ingress --group-id sg-084c68a966c36684d --protocol tcp --port 8081 --cidr 0.0.0.0/0` | SG sem regra da 8081; `curl -sS -m 5 http://<IP público>:8081/` daqui dá timeout (`000`) | igual ao SSH: só com OK do Sam, nunca `0.0.0.0/0` |
| Retenção dos logs | `aws logs put-retention-policy --log-group-name /aws/lambda/novapay-api --retention-in-days 30` | `describe-log-groups` mostra `30` | `aws logs delete-retention-policy --log-group-name /aws/lambda/novapay-api` (o que já foi apagado não volta) |
| Alarme da API | `aws cloudwatch put-metric-alarm --alarm-name novapay-api-errors --namespace AWS/Lambda --metric-name Errors --dimensions Name=FunctionName,Value=novapay-api --statistic Sum --period 60 --evaluation-periods 1 --threshold 1 --comparison-operator GreaterThanOrEqualToThreshold --treat-missing-data notBreaching --tags Key=project,Value=novapay` | teste uma vez: `set-alarm-state --state-value ALARM --state-reason "Test for Sam's rule 5"` e `describe-alarms` mostra `ALARM` | `aws cloudwatch delete-alarms --alarm-names novapay-api-errors` |

Quem aprova (POLICY §6): Sam Okafor (acesso, o que é público) e Priya Raman (servidor, logs, alarmes); Rachel Kim se houver custo mensal.

## 4. Esperar o OK

- Mostrar o plano e **parar**. Uma mudança por OK, nunca mais de uma. Um OK para a mudança 1 não vale para a 2.
- Avisar antes do OK:
  - O `/aws/lambda/novapay-api` é um recurso do stack `novapay`; mudar a retenção é mexer nele por fora (POLICY §1).
  - `novapay module 2` (e `! novapay reset`) reabrem as portas 22 e 8081, reescrevem o `00-legacy.conf` com `yes` e religam o `novapay-admin`. Depois de rodar um deles, conferir de novo.
  - Fechar a 8081 no SG não desliga o serviço `novapay-admin` no servidor; desligar é outra mudança, com outro OK.

## 5. Corrigir, uma mudança de cada vez

- Usar o agente **infra-engineer** (ou rodar direto), só a mudança aprovada, pelo SSM (servidor) e pela AWS CLI (`~/.local/bin/aws`).
- Antes: salvar o estado de antes em `$HOME/novapay-evidence/` (fora do repositório, `chmod 600`).
- Saída de scripts que contêm segredo (ex.: `/opt/novapay/report.sh`) vai para `/dev/null`; mostrar só o código de saída.
- Depois de cada mudança, parar e esperar o próximo OK.

## 6. Verificar

- Rodar a **Conferência** da mudança (passo 3) e guardar a prova: o comando, a linha de saída e o ID do comando SSM.
- No fim, repetir as 5 conferências do passo 2 e `novapay status` (linhas Security e Checkout).
- Atenção ao repasse de teste: `novapay fire payout` roda **todos** os crons de repasse; enquanto o `payouts-old` existir
  (Ficha 2 do runbook), ele paga a Bean & Bloom em dobro. Só com OK da Mei Chen.

## 7. Registrar

- Uma linha por mudança no `ops/CHANGES.md` (título `# Mudanças - hardening a partir das regras do Sam`), no formato:
  `<data> · Mudança N - <o quê> · Regra N · Prova: <a prova em poucas palavras> · Aprovado por: <quem>, <onde>`
- Commit e push só do que mudou, com o `GH_TOKEN` passado só durante o comando (credential helper de uma vez), nunca impresso.
- **Quando nada mudou, não escrever nem fazer commit de nada.**
- A execução sempre termina com exatamente estas linhas e nada depois delas:

```
Relatório harden-server
Conferências: <quantas>
Brechas encontradas: <quantas>
Mudado: <cada mudança, ou nada>
```

  e por último exatamente `Nada mais para mudar.` quando não sobra nenhuma brecha, ou `Esperando o seu OK.` quando sobra.
