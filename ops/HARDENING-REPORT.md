# Relatório de hardening para o Sam

2026-12-18 · Servidor antigo de repasses `i-0f4c328e0183c580d` (SG `sg-084c68a966c36684d`) e função `novapay-api` · Regras 1 a 5 de `specs/security-rules.md` (a regra 6 é como trabalhamos: plano, OK e nota em `ops/CHANGES.md`).

| Conferência | Regra | Antes | Mudança | Aprovado por | Depois |
|---|---|---|---|---|---|
| SSH | 1 | BRECHA: SG liberava tcp 22 para `0.0.0.0/0` | Mudança 1 - SSH porta 22 fechada (regra `sgr-017ee40f75271b4dd` revogada) | eu, OK dado no HQ | OK: SG sem nenhuma regra de entrada (`[]`), SSM `Online` e `hostname` com `Success` |
| Login de root | 2 | BRECHA: `sshd -T` → `permitrootlogin yes` | Mudança 2 - login de root desligado (`00-legacy.conf` = `PermitRootLogin no`, sshd reiniciado) | eu, OK dado no HQ | OK: `sshd -T` pelo SSM → `permitrootlogin no` |
| Página de admin | 3 | BRECHA: SG liberava tcp 8081 para `0.0.0.0/0` e o `python3` escutava em `0.0.0.0:8081` | Mudança 3 - página de admin porta 8081 fechada (regra `sgr-00838092b2ceacaf6` revogada) | eu, OK dado no HQ | OK: nenhuma regra libera a 8081; link de recibo sem login → `403` |
| Retenção dos logs | 4 | BRECHA: `/aws/lambda/novapay-api` sem retenção (nunca expirava) | Mudança 4 - logs da API com retenção de 30 dias | eu, OK dado no HQ | OK: `novapay-api` 30 dias (`novapay-platform` e `novapay-status` 14) |
| Alarme da API | 5 | BRECHA: nenhum alarme em `AWS/Lambda Errors` da `novapay-api` | Mudança 5 - alarme de erro da API criado (`novapay-api-errors`) | eu, OK dado no HQ | OK: alarme existe e foi testado: ALARM às 11:09:52 UTC, de volta a OK às 11:11:44 UTC |

Repasses: continuam rodando depois das mudanças (novapay fire payout).
Skill: .claude/skills/harden-server/SKILL.md - segunda execução: Nada mais para mudar.

Pontos em aberto (não são brechas pelas regras, mas pedem decisão):
- O repasse de teste rodou os **dois** crons (`novapay-payouts` e `payouts-old`), então a Bean & Bloom foi paga em dobro mais uma vez (a linha Payouts agora diz 8 noites). Corrigir com a Ficha 2 do `ops/RUNBOOK.md` (Mei Chen e Priya Raman).
- A página de admin ainda roda no servidor (`0.0.0.0:8081`); só o security group a esconde. Recomendado desligar o serviço `novapay-admin`.
- O alarme `novapay-api-errors` não tem ação de aviso: muda de estado, mas não avisa ninguém. Recomendado ligar a um tópico SNS do plantão.
- `novapay module 2` e `! novapay reset` reabrem as portas 22 e 8081 e o login de root; depois de rodar um deles, conferir de novo.
- A senha da página de admin e o `LEGACY_TOKEN` ficaram expostos à internet: tratar como vazados e trocar, com o prazo que você definir.
