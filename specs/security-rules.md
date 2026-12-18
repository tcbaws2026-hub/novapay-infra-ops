# Regras de segurança para os servidores e as funções da NovaPay

**De:** Sam Okafor, Head of Security · **Para:** o time de Infra & Operations da NovaPay (cópia: Cloud & DevOps)
A NovaPay é uma empresa fictícia criada para o AI Agents Bootcamp da The Cloud Bootcamp.

> "Quem mudou o quê, e quem aprovou? Daqui pra frente, as regras são estas."

Eu li o que vocês encontraram no servidor antigo de payouts (`novapay-payouts-legacy`) e na API. As portas estão
abertas e ninguém anotou quem abriu. São seis regras, numa página só. Cada uma diz como você prova que está feita:
se você não consegue mostrar a prova, não está feita.

## As regras

1. Nada de SSH pela internet. Só SSM.
   - Por quê: a porta 22 aberta pra internet inteira é a primeira porta que todo atacante tenta.
   - Feito quando: o security group `novapay-legacy-sg` não tem nenhuma regra deixando a porta 22 entrar de qualquer
     lugar (`0.0.0.0/0` ou `::/0`), e um comando mandado pro servidor pelo SSM continua respondendo.
2. Nada de login como root.
   - Por quê: o "root" pode tudo, e um log que diz "foi o root" não diz quem foi.
   - Feito quando: as configurações de SSH do servidor dizem `PermitRootLogin no`, conferido pelo SSM.
3. Nenhuma página de admin nem bucket público com dados de cliente aberto pro mundo.
   - Por quê: a página de admin antiga, na porta 8081, mostra a conta bancária dos payouts atrás de uma senha que
     qualquer um adivinha, e o bucket de recibos deixa qualquer pessoa ler os recibos dos clientes.
   - Feito quando: o security group não tem nenhuma regra deixando a porta 8081 entrar da internet, e um link de
     recibo não abre sem login.
4. Todo log tem uma retenção.
   - Por quê: um log guardado pra sempre custa dinheiro todo mês e guarda dados de cliente por mais tempo do que
     alguém precisa.
   - Feito quando: todo log group da NovaPay no CloudWatch tem uma retenção definida (nenhum diz "Never expire"), e
     os logs da API (`/aws/lambda/novapay-api`) ficam guardados 30 dias.
5. Toda função que o cliente usa tem um alarme de erro.
   - Por quê: hoje, se o checkout ou os reembolsos começarem a falhar, o lojista avisa a gente antes de um alarme.
   - Feito quando: a `novapay-api` tem um alarme no CloudWatch em cima dos erros dela, e você testou uma vez: colocou
     em ALARM de propósito, viu em ALARM, e voltou pra OK.
6. Toda mudança é aprovada por uma pessoa e fica anotada.
   - Por quê: uma mudança que ninguém consegue explicar é um incidente esperando pra acontecer.
   - Feito quando: cada mudança acima teve um plano, uma pessoa deu o OK antes de rodar, e uma nota no repo diz o
     que mudou, quem fez, por quê, e quem aprovou.
7. A página de status também tem um alarme de erro.
   - Por quê: a página de status é como a NovaPay enxerga todas as outras regras, e se ela quebra ninguém fica sabendo.
   - Feito quando: a função novapay-status tem um alarme no CloudWatch em cima dos erros dela, chamado novapay-status-errors.

## Mais uma coisa
Nada disso pode parar os payouts da noite. Quando terminar, rode um payout de teste e mostre ele chegando em
`/payouts`.

Me manda o antes e o depois: quais regras falhavam quando você começou, e a prova de que cada uma passa agora.
Dúvidas: security@novapayus.com.

Quem mudou o quê, e quem aprovou?
