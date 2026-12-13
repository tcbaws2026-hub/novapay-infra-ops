# Runbook NovaPay - Infra & Operações

Uma ficha por problema do `ops/INVENTORY.md` (2026-12-13): como notar, confirmar, corrigir, conferir e quem chamar. Só `novapay-*` / `project=novapay`, só `us-east-1`.
**Toda "Correção segura" é para depois e só roda com o OK do aprovador da ficha (POLICY §3: Listar, Explicar, Propor, Esperar o OK).** "Confirmar" e "Conferir" são só leitura e podem rodar sempre.
Comandos no servidor usam o helper `ssm_run` (SSM Run Command, nunca SSH), definido em `.claude/skills/ssm-inventory/SKILL.md` §2; antes, `novapay legacy start` e `$ID` como na §1 da skill.
Nunca mostrar segredos: arquivos com senha/token são citados pelo nome. Dinheiro sempre em centavos inteiros. `novapay reset/destroy/handover` são só do humano e não aparecem aqui.

## Ficha 1 - Disco

**Sintoma:** status page, linha **Legacy server** em amber: "Disk 93% full" / "A debug log keeps growing". O alarme `novapay-legacy-disk-high` só dispara acima de 97% e não avisa ninguém.

**Confirmar:** o disco está cheio por causa de `/var/log/novapay/payouts-debug.log`, sem logrotate, alimentado pelo cron `novapay-debug`.
```bash
ssm_run "df -h"                                                  # / com Use% >= 90%
ssm_run "sudo ls -lah --time-style=long-iso /var/log/novapay/"   # payouts-debug.log com vários GB (5.5G em 2026-12-13)
ssm_run "ls /etc/logrotate.d/; grep -ril novapay /etc/logrotate.d/ || echo 'no logrotate rule mentions novapay'"
ssm_run "cat /etc/cron.d/novapay-debug"                         # */10 ... echo DEBUG ... >> payouts-debug.log
```

**Correção segura:** (só depois do OK; um passo por vez; não apagar arquivos aleatórios)
1. Desligar o cron de debug, guardando o arquivo (não apagar).
   `ssm_run "sudo mkdir -p /root/novapay-disabled && sudo mv /etc/cron.d/novapay-debug /root/novapay-disabled/"`
   Desfazer: `ssm_run "sudo mv /root/novapay-disabled/novapay-debug /etc/cron.d/"`
2. Guardar a prova dos pagamentos (Ficha 2) antes de mexer no log.
   `ssm_run "sudo grep -E 'payouts (start|response|failed)|ERROR' /var/log/novapay/payouts-debug.log | sudo tee /root/novapay-disabled/payouts-evidence-\$(date +%F).log | wc -l"`
   Desfazer: não precisa (é só uma cópia pequena).
3. Guardar o final do log e esvaziar o arquivo (`truncate`, não `rm`: o processo continua escrevendo no mesmo arquivo).
   `ssm_run "sudo tail -c 20M /var/log/novapay/payouts-debug.log | sudo tee /root/novapay-disabled/payouts-debug-tail.log >/dev/null && sudo truncate -s 0 /var/log/novapay/payouts-debug.log"`
   Desfazer: **não tem volta** para o conteúdo antigo; por isso os passos 2 e 3 guardam a prova e os últimos 20 MB. Dizer isso ao aprovador antes do OK.
4. Criar a regra de logrotate (diária, até 100 MB, 7 cópias comprimidas) e testar em modo simulação.
   `ssm_run "printf '%s\n' '/var/log/novapay/*.log {' daily 'maxsize 100M' 'rotate 7' compress missingok notifempty copytruncate '}' | sudo tee /etc/logrotate.d/novapay"`
   `ssm_run "sudo logrotate -d /etc/logrotate.d/novapay 2>&1 | tail -5"`   # -d = só simula, não muda nada
   Desfazer: `ssm_run "sudo rm /etc/logrotate.d/novapay"`
5. (Opcional) Alarme novo `novapay-legacy-disk-85` em 85% com aviso para o tópico SNS da Ficha 5 (mesmo namespace/dimensões de `novapay-legacy-disk-high`, tags `project=novapay`, `managed-by=hand`). Não alterar o alarme existente, que é da plataforma. Desfazer: `aws cloudwatch delete-alarms --region us-east-1 --alarm-names novapay-legacy-disk-85`.

**Conferir:**
```bash
ssm_run "df -h /"                                   # Use% bem abaixo de 85% (esperado ~25%)
ssm_run "ls /etc/cron.d/; ls -lah /var/log/novapay/" # sem novapay-debug; payouts-debug.log pequeno
ssm_run "cat /etc/logrotate.d/novapay"              # regra presente
```
Status page: linha **Legacy server** verde (sem "Disk 93% full" nem "debug log keeps growing").

**Chamar:** **Priya Raman, Head of Infra & Operations** (POLICY §6: "The legacy payouts server, alarms, logs, on-call"). Avisar **Mei Chen, Engineering Manager, Payments** antes do passo 3, porque o log é a prova dos pagamentos em dobro (Ficha 2). Se criar o alarme do passo 5: **Rachel Kim, CFO** (custo mensal).

## Ficha 2 - Repasses em dobro

**Sintoma:** status page, linha **Payouts** em RED: "Bean & Bloom was paid twice on 7 evenings" / "two payouts at 18:00 from novapay-payouts, payouts-old". Em 7 dias, 190647 centavos ($1.906,47) saíram a mais.

**Confirmar:** existem dois crons às 18:00 chamando o mesmo `payouts.py`, e o log mostra dois pagamentos no mesmo dia.
```bash
ssm_run "ls -la --time-style=long-iso /etc/cron.d/"     # novapay-payouts E payouts-old
ssm_run "sudo cat /etc/cron.d/novapay-payouts /etc/cron.d/payouts-old"   # as duas com '0 18 * * *'
ssm_run "sudo tail -c 3000000 /var/log/novapay/payouts-debug.log | grep -E 'payouts (start|response|failed)|ERROR' | tail -6"
```
Confirma: dois `payouts start` na mesma data, um com `cron_file=/etc/cron.d/novapay-payouts` e outro com `cron_file=/etc/cron.d/payouts-old`, e duas respostas com o mesmo `amount_cents` e ids diferentes.
Atenção: `/opt/novapay/payouts.py` e `/etc/novapay/payouts.conf` contêm um token (`LEGACY_TOKEN`): não abrir com `cat`.

**Correção segura:** (só depois do OK; fazer antes das 18:00 do servidor)
1. Desativar o cron duplicado `payouts-old`, movendo para fora de `/etc/cron.d` (não apagar). Não mexer em `novapay-payouts` nem em `payouts.py`.
   `ssm_run "sudo mkdir -p /root/novapay-disabled && sudo mv /etc/cron.d/payouts-old /root/novapay-disabled/payouts-old.disabled-\$(date +%F)"`
   Desfazer: `ssm_run "sudo mv /root/novapay-disabled/payouts-old.disabled-<data> /etc/cron.d/payouts-old"`
2. Dinheiro já pago em dobro: **o agente não estorna, não cobra e não "corrige" nada.** Entregar a Payments só a lista de datas, ids de payout (`po_...`) e valores em centavos inteiros tirada do log (sem token). A decisão de recuperar o valor é de Payments.

**Conferir:**
```bash
ssm_run "ls /etc/cron.d/"     # payouts-old não aparece; novapay-payouts continua
# no dia seguinte, depois das 18:00 do servidor:
ssm_run "sudo tail -c 3000000 /var/log/novapay/payouts-debug.log | grep 'payouts start' | tail -2"   # só UM start na data, cron_file=/etc/cron.d/novapay-payouts
```
Status page: linha **Payouts** deixa de mostrar "two payouts at 18:00". Se continuar vermelha pelos dias anteriores, é o dinheiro já pago em dobro: assunto de Payments.

**Chamar:** **Mei Chen, Engineering Manager, Payments** (POLICY §6: "any change that touches money (payments, refunds, payouts, ledger)"), dona da decisão sobre o valor pago em dobro. E **Priya Raman, Head of Infra & Operations** (POLICY §6: "The legacy payouts server..."), porque a mudança é no servidor legado. Precisa do OK dos dois.

## Ficha 3 - Portas abertas

**Sintoma:** status page, linha **Security** em RED: "SSH (port 22) open to the whole internet", "admin page on port 8081 open (default password)", "Receipts bucket is public".

**Confirmar:**
```bash
ssm_run "sudo ss -tlnp"                                                     # 0.0.0.0:22 (sshd) e 0.0.0.0:8081 (python3)
ssm_run "sudo sshd -T | grep -Ei 'permitrootlogin|passwordauthentication'"  # permitrootlogin yes
aws ec2 describe-security-groups --region us-east-1 --group-ids sg-084c68a966c36684d \
  --query 'SecurityGroups[].{Name:GroupName,Tags:Tags,In:IpPermissions[].{P:IpProtocol,From:FromPort,Cidr:IpRanges[].CidrIp}}'
                                                                            # novapay-legacy-sg: 22 e 8081 com 0.0.0.0/0
aws s3api get-bucket-policy-status --bucket novapay-receipts-747181822166 --output text   # POLICYSTATUS True
aws s3api get-public-access-block --bucket novapay-receipts-747181822166 --output json    # BlockPublicPolicy false
```
`/opt/novapay/admin.py` contém uma senha; `payouts.py`, `payouts.conf` e `report.sh` contêm um token. Não abrir com `cat`.

**Correção segura:** (só depois do OK; um passo por vez)
1. Guardar as regras atuais do SG (para poder desfazer):
   `aws ec2 describe-security-groups --region us-east-1 --group-ids sg-084c68a966c36684d > sg-084c68a966c36684d-antes.json`
2. Fechar 8081 e 22 para a internet (o SSM não precisa de porta aberta):
   `aws ec2 revoke-security-group-ingress --region us-east-1 --group-id sg-084c68a966c36684d --protocol tcp --port 8081 --cidr 0.0.0.0/0`
   `aws ec2 revoke-security-group-ingress --region us-east-1 --group-id sg-084c68a966c36684d --protocol tcp --port 22 --cidr 0.0.0.0/0`
   Desfazer: o mesmo comando com `authorize-security-group-ingress`.
3. Desligar a página de admin. Primeiro ver como ela sobe (só leitura):
   `ssm_run "ps -ef | grep '[a]dmin.py'; systemctl list-units --all --no-pager | grep -i admin; grep -rl admin.py /etc/cron.d /etc/rc.d/rc.local /etc/systemd/system 2>/dev/null"`
   Se for um serviço `<unidade>`: `ssm_run "sudo systemctl disable --now <unidade>"` (desfazer: `sudo systemctl enable --now <unidade>`).
   Se subir por cron/rc.local: mover esse arquivo para `/root/novapay-disabled/` (desfazer: mover de volta) e `ssm_run "sudo pkill -f /opt/novapay/admin.py"`. Não apagar `admin.py`.
4. Proibir login direto como root no SSH (arquivo à parte, testar antes de recarregar):
   `ssm_run "echo 'PermitRootLogin no' | sudo tee /etc/ssh/sshd_config.d/00-novapay-hardening.conf && sudo sshd -t && sudo systemctl reload sshd"`
   Desfazer: `ssm_run "sudo rm /etc/ssh/sshd_config.d/00-novapay-hardening.conf && sudo systemctl reload sshd"`
5. Trocar (rotacionar) a senha da página de admin e o `LEGACY_TOKEN`: **feito pelo humano**, nunca pelo agente. O token está em `payouts.py`, `payouts.conf`, `report.sh` e na variável `LEGACY_TOKEN` da `novapay-api`; combinar com Payments para não quebrar o repasse das 18:00.
6. Bucket de recibos público: antes, confirmar com Payments se a `novapay-api` (variável `RECEIPTS_BUCKET`) entrega recibos por link público. Depois, ligar o bloqueio de acesso público (não apagar a política):
   `aws s3api get-bucket-policy --bucket novapay-receipts-747181822166 > receipts-policy-antes.json`
   `aws s3api put-public-access-block --bucket novapay-receipts-747181822166 --public-access-block-configuration BlockPublicAcls=true,IgnorePublicAcls=true,BlockPublicPolicy=true,RestrictPublicBuckets=true`
   Desfazer: o mesmo comando com `BlockPublicPolicy=false,RestrictPublicBuckets=false` (valores de antes).

**Conferir:**
```bash
aws ec2 describe-security-groups --region us-east-1 --group-ids sg-084c68a966c36684d --query 'SecurityGroups[].IpPermissions'   # sem 0.0.0.0/0 em 22 e 8081
ssm_run "sudo ss -tlnp | grep -E ':(22|8081) '"            # nada em 8081
ssm_run "sudo sshd -T | grep -i permitrootlogin"          # permitrootlogin no
aws ssm describe-instance-information --filters "Key=InstanceIds,Values=$ID" --query 'InstanceInformationList[0].PingStatus' --output text   # Online (o acesso SSM continua)
aws s3api get-bucket-policy-status --bucket novapay-receipts-747181822166 --output text   # POLICYSTATUS False
```
Status page: linha **Security** verde.

**Chamar:** **Sam Okafor, Head of Security** (POLICY §6: "Security exceptions, access, anything public"), para portas, root, admin e bucket público. **Priya Raman, Head of Infra & Operations** (POLICY §6: "The legacy payouts server..."), porque mexe no servidor. **Mei Chen, Engineering Manager, Payments** (POLICY §6: "any change that touches money"), para a rotação do `LEGACY_TOKEN` (usado no repasse) e se os recibos dos clientes dependem do bucket público.

## Ficha 4 - Backups

**Sintoma:** status page, linha **Data** em RED: "Last payouts backup 42 days ago" / "backups bucket is empty".

**Confirmar:** o script copia uma pasta que não existe e envia para um bucket que não existe, escondendo os erros.
```bash
ssm_run "sudo cat /opt/novapay/backup.sh"     # cd /var/lib/novapay-payouts-db ... || exit 0 ; s3://novapay-backups-old/ 2>/dev/null
ssm_run "cat /etc/cron.d/novapay-backup"      # ... >/dev/null 2>&1
ssm_run "sudo ls -la --time-style=long-iso /var/lib/novapay-payouts-db; sudo ls -la --time-style=long-iso /var/backups/novapay"
                                              # pasta não existe; backup local mais novo antigo
aws s3 ls s3://novapay-backups-747181822166/ --recursive | wc -l   # 0
```

**Correção segura:** (só depois do OK; um passo por vez)
1. Descobrir a pasta certa dos dados de pagamento (só leitura; o `payouts.conf` contém um token, então mostrar só os nomes):
   `ssm_run "sudo tar tzf /var/backups/novapay/payouts-2026-10-31.tar.gz | head"`
   `ssm_run "sudo cut -d= -f1 /etc/novapay/payouts.conf; sudo ls -la /var/lib/ | grep -i novapay"`
   Combinar a `<PASTA_CERTA>` com a Priya antes de seguir.
2. Guardar uma cópia do script e do cron:
   `ssm_run "sudo cp -p /opt/novapay/backup.sh /root/novapay-disabled/backup.sh.antes && sudo cp -p /etc/cron.d/novapay-backup /root/novapay-disabled/novapay-backup.antes"`
   Desfazer (vale para os passos 3 e 4): `ssm_run "sudo cp -p /root/novapay-disabled/backup.sh.antes /opt/novapay/backup.sh && sudo cp -p /root/novapay-disabled/novapay-backup.antes /etc/cron.d/novapay-backup"`
3. Corrigir origem e destino, e parar de esconder erros:
   `ssm_run "sudo sed -i 's#/var/lib/novapay-payouts-db#<PASTA_CERTA>#' /opt/novapay/backup.sh"`
   `ssm_run "sudo sed -i 's#s3://novapay-backups-old/#s3://novapay-backups-747181822166/legacy/#' /opt/novapay/backup.sh"`
   `ssm_run "sudo sed -i 's# 2>/dev/null##g; s#|| exit 0#|| exit 1#' /opt/novapay/backup.sh"`
4. Mandar a saída do cron para um log (coberto pelo logrotate da Ficha 1) em vez de `/dev/null`:
   `ssm_run "sudo sed -i 's#>/dev/null 2>&1#>> /var/log/novapay/backup.log 2>\&1#' /etc/cron.d/novapay-backup"`
   `ssm_run "sudo cat /opt/novapay/backup.sh /etc/cron.d/novapay-backup"`   # revisar o resultado
5. Rodar um backup agora e ver o código de saída:
   `ssm_run "sudo /opt/novapay/backup.sh; echo exit=\$?"`   # esperado exit=0
   Se der AccessDenied no S3: parar. O agente não mexe em permissões (role/IAM); chamar a Segurança.
   Desfazer: o objeto no S3 é inofensivo; apagar só com OK.

**Conferir:**
```bash
aws s3 ls s3://novapay-backups-747181822166/legacy/   # payouts-<data de hoje>.tar.gz, tamanho > 0
ssm_run "sudo tar tzf /var/backups/novapay/payouts-\$(date +%F).tar.gz | head"   # lista os arquivos de dados (o backup abre)
ssm_run "sudo tail -5 /var/log/novapay/backup.log"   # no dia seguinte, depois das 02:00: sem erro, e novo objeto no S3
```
Status page: linha **Data** verde (backup recente, bucket não vazio).

**Chamar:** **Priya Raman, Head of Infra & Operations** (POLICY §6: "The legacy payouts server..."). Se faltar permissão de S3 no servidor: **Sam Okafor, Head of Security** (POLICY §6: "access"). Se o armazenamento no S3 virar custo mensal relevante: **Rachel Kim, CFO** (POLICY §6: "Anything that adds cost every month").

## Ficha 5 - Alarme da API

**Sintoma:** status page, linha **Checkout** em amber: "No alarm on the API (novapay-api)". Nenhum alarme em `AWS/Lambda`, nenhum tópico SNS, log group sem retenção.

**Confirmar:**
```bash
aws cloudwatch describe-alarms --region us-east-1 --query 'length(MetricAlarms[?Namespace==`AWS/Lambda`])'   # 0
aws sns list-topics --region us-east-1 --query 'Topics[].TopicArn' --output text                            # vazio
aws logs describe-log-groups --region us-east-1 --log-group-name-prefix /aws/lambda/novapay-api \
  --query 'logGroups[].[logGroupName,retentionInDays]' --output text                                       # None = para sempre
```

**Correção segura:** (só depois do OK; tudo com tags `project=novapay` e `managed-by=hand`, só `us-east-1`)
1. Criar o tópico do on-call:
   `TOPIC=$(aws sns create-topic --region us-east-1 --name novapay-oncall --tags Key=project,Value=novapay Key=managed-by,Value=hand --query TopicArn --output text)`
   Desfazer: `aws sns delete-topic --region us-east-1 --topic-arn "$TOPIC"`
2. Inscrever o e-mail do on-call (o humano escolhe o e-mail e clica no link de confirmação):
   `aws sns subscribe --region us-east-1 --topic-arn "$TOPIC" --protocol email --notification-endpoint <email-do-on-call>`
   Desfazer: `aws sns unsubscribe --region us-east-1 --subscription-arn <arn-da-inscricao>`
3. Alarme de erros (qualquer erro em 5 min avisa):
   `aws cloudwatch put-metric-alarm --region us-east-1 --alarm-name novapay-api-errors --namespace AWS/Lambda --metric-name Errors --dimensions Name=FunctionName,Value=novapay-api --statistic Sum --period 300 --evaluation-periods 1 --threshold 0 --comparison-operator GreaterThanThreshold --treat-missing-data notBreaching --alarm-actions "$TOPIC" --tags Key=project,Value=novapay Key=managed-by,Value=hand`
4. Alarme de lentidão (máximo acima de 12 s, perto do timeout de 15 s):
   `aws cloudwatch put-metric-alarm --region us-east-1 --alarm-name novapay-api-duration --namespace AWS/Lambda --metric-name Duration --dimensions Name=FunctionName,Value=novapay-api --statistic Maximum --period 300 --evaluation-periods 1 --threshold 12000 --comparison-operator GreaterThanThreshold --treat-missing-data notBreaching --alarm-actions "$TOPIC" --tags Key=project,Value=novapay Key=managed-by,Value=hand`
   Desfazer 3 e 4: `aws cloudwatch delete-alarms --region us-east-1 --alarm-names novapay-api-errors novapay-api-duration`
5. (Opcional) Retenção do log da API em 30 dias. Atenção: logs com mais de 30 dias são apagados e não voltam.
   `aws logs put-retention-policy --region us-east-1 --log-group-name /aws/lambda/novapay-api --retention-in-days 30`
   Desfazer: `aws logs delete-retention-policy --region us-east-1 --log-group-name /aws/lambda/novapay-api` (não traz de volta o que já foi apagado).
6. Não alterar os 8 alarmes existentes (são da plataforma); se quiser aviso neles, criar alarmes novos `novapay-*` (ex.: Ficha 1, passo 5).

**Conferir:**
```bash
aws cloudwatch describe-alarms --region us-east-1 --alarm-names novapay-api-errors novapay-api-duration \
  --query 'MetricAlarms[].[AlarmName,StateValue,AlarmActions[0]]' --output text        # 2 linhas, OK, ARN do novapay-oncall
aws sns list-subscriptions-by-topic --region us-east-1 --topic-arn "$TOPIC" \
  --query 'Subscriptions[].SubscriptionArn' --output text                              # um ARN (não "PendingConfirmation")
# Teste de ponta a ponta (também precisa do OK): o on-call deve receber o e-mail; o alarme volta a OK sozinho
aws cloudwatch set-alarm-state --region us-east-1 --alarm-name novapay-api-errors --state-value ALARM --state-reason "teste do runbook"
```
Status page: linha **Checkout** verde.

**Chamar:** **Priya Raman, Head of Infra & Operations** (POLICY §6: "The legacy payouts server, alarms, logs, on-call"), para alarmes, SNS do on-call e retenção de logs. **Rachel Kim, CFO** (POLICY §6: "Anything that adds cost every month"), porque alarmes do CloudWatch têm custo mensal (pequeno).
