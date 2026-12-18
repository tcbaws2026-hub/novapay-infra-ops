# Conferência de segurança - antes

Data: 2026-12-18 · Conta 747181822166 · us-east-1 · Servidor `i-0f4c328e0183c580d` (novapay-payouts-legacy) · SG `sg-084c68a966c36684d` (novapay-legacy-sg)
Regras: `specs/security-rules.md` (Sam Okafor), regras 1 a 5; a regra 6 ficou de fora (é sobre como a gente trabalha).
Feita só com leitura pelo agente `security-reviewer` (describe/get/list e SSM Run Command com comandos de leitura). Nada foi mudado.

| Conferência | Regra | BRECHA ou OK | Prova (o comando e a linha de saída, sem segredos) |
|---|---|---|---|
| SSH | 1 | BRECHA | `aws ec2 describe-security-groups --group-ids sg-084c68a966c36684d` → `tcp 22-22, CidrIp 0.0.0.0/0, Description "ssh"` (o SSM continua respondendo: `PingStatus Online`, comando `Success`) |
| Login de root | 2 | BRECHA | SSM `sudo sshd -T \| grep -i permitrootlogin` → `permitrootlogin yes` (de `/etc/ssh/sshd_config.d/00-legacy.conf:1: PermitRootLogin yes`) |
| Página de admin | 3 | BRECHA | `aws ec2 describe-security-groups --group-ids sg-084c68a966c36684d` → `tcp 8081-8081, CidrIp 0.0.0.0/0, Description "admin"`; SSM `sudo ss -tlnp \| grep 8081` → `LISTEN 0.0.0.0:8081 users:(("python3",pid=1832))` |
| Retenção dos logs | 4 | BRECHA | `aws logs describe-log-groups --log-group-name-pattern novapay` → `/aws/lambda/novapay-api`, `/aws/lambda/novapay-platform` e `/aws/lambda/novapay-status` com retenção `None` (nunca expira; a regra pede 30 dias na API) |
| Alarme da API | 5 | BRECHA | `aws cloudwatch describe-alarms` → 8 alarmes, nenhum com `AWS/Lambda` `Errors` `FunctionName=novapay-api` |

**Brechas: 5 de 5.**

Notas:
- Regra 3, bucket de recibos `novapay-receipts-747181822166`: hoje um link de recibo **não abre sem login** (`HTTP 403`; `get-public-access-block` com as 4 opções `true`), mas a política do bucket ainda tem a instrução `PublicReceipts` (`Principal "*"`, `s3:GetObject` em `receipts/*`; `get-bucket-policy-status` → `IsPublic: true`). Uma mudança no bloqueio a deixaria pública de novo.
- Regra 2: o script de boot `/var/lib/cloud/instance/scripts/part-001` cita `00-legacy.conf` e pode reescrevê-lo a cada boot; ler antes de corrigir.
- Regra 4: `novapay-platform` é a função da própria plataforma, que agentes não mudam (POLICY §1); a retenção dela é decisão do humano.
- Regra 5: os outros 7 alarmes não têm ação de aviso; mesmo quando disparam, ninguém é avisado.
- Negado pela AWS (sem tentar outro caminho): `s3control get-public-access-block` (bloqueio da conta inteira).
