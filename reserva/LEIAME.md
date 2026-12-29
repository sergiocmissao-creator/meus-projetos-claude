# Reserva com Pix ou cartão (sessão de 50 minutos)

Ainda não publicada. Instalar em **modo de teste** primeiro.

1. Na Stripe (modo de teste): ativar Pix em Configurações > Formas de pagamento.
2. Em script.google.com, com a conta contato@sergiomissao.com.br: novo projeto, colar `Codigo.gs`
   e `appsscript.json` (mostrar o manifesto nas configurações do projeto).
3. Configurações do projeto > Propriedades do script: `STRIPE_SECRET` (sk_test_…) e
   `STRIPE_PUBLICAVEL` (pk_test_…). As chaves nunca vão para este repositório.
4. Executar `instalar` uma vez (autorizar o acesso). Cria a verificação de 1 em 1 minuto.
5. Implantar > App da web, e copiar o endereço `/exec` para `API` em `sergiomissao-site/reservar/reservar.js`.

## Cupons de desconto

`instalar` cria a planilha "Cupons de desconto (reserva do site)" no Drive da conta contato@.
Para criar um cupom, preencher em uma linha **Produto** (lista), **Desconto** (`20%` ou `100`, em reais), **Válido até** (`31/01/2027`)
e o dono: **E-mail do dono** e/ou **CPF/CNPJ do dono** (um basta). O código aparece em até 1 minuto.
A pessoa informa o código e o e-mail ou o CPF/CNPJ; se um deles bater e o cupom estiver dentro da validade, vale.

Regra do código: `SIGLA-8 caracteres` (MEN mentoria, TRE treinamento, PAL palestra, CON consultoria). O cupom só vale no produto da linha.
Hoje só a sessão de 50 minutos (Mentoria) tem pagamento online.

- Uso único: fica preso enquanto a reserva aguarda pagamento, volta se o prazo acabar, e é baixado na confirmação.
- Vale até 23:59 (Brasília) do dia informado. Sem validade, não vale.
- Desconto de 100% confirma o horário sem cobrança.

Regras de horário: segunda a sexta; a agenda mostra a semana atual e mais quatro, sempre inteiras, e no sábado abre a próxima. 17h, 18h e 19h com pelo menos 48h de antecedência (de 48h a 72h só dois deles: um, sorteado por dia, aparece indisponível). 8h a partir da 2ª semana à frente, 12h a partir da 3ª e 20h só na 4ª.

Conferir em `CONFIG`: dias, horários, datas bloqueadas, prazo (10 min) e valor.

Testes sem rede: `jsc reserva/teste.js`.
Falta testar com a Stripe e a agenda de verdade.
