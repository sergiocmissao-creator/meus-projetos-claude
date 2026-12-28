# Reserva com Pix ou cartão (sessão de 50 minutos)

Ainda não publicada. Instalar em **modo de teste** primeiro.

1. Na Stripe (modo de teste): ativar Pix em Configurações > Formas de pagamento.
2. Em script.google.com, com a conta contato@sergiomissao.com.br: novo projeto, colar `Codigo.gs`
   e `appsscript.json` (mostrar o manifesto nas configurações do projeto).
3. Configurações do projeto > Propriedades do script: `STRIPE_SECRET` (sk_test_…) e
   `STRIPE_PUBLICAVEL` (pk_test_…). As chaves nunca vão para este repositório.
4. Executar `instalar` uma vez (autorizar o acesso). Cria a verificação de 1 em 1 minuto.
5. Implantar > App da web, e copiar o endereço `/exec` para `API` em `sergiomissao-site/reservar/reservar.js`.

Conferir em `CONFIG`: dias, horários, datas bloqueadas, prazo (10 min) e valor.

Testes sem rede: `jsc reserva/teste.js`.
Falta testar com a Stripe e a agenda de verdade.
