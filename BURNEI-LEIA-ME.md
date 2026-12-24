# burnei-site

Site publicado em https://burnei.com.br (Netlify, projeto "burnei", base directory: burnei-site).
Cada commit na main com mudanças nesta pasta publica o site.

Regras fixas: não citar o autor pelo nome (usar "o autor"), sem links pessoais, sem nome da editora (só o link),
livro À VENDA (desde 24/12/2026; não usar mais "pré-venda"), botão principal de compra em clubedeautores.com.br/livro/burnei?cart=true, sem preços, contatos só como link
(exceto CVV 188 e SAMU 192); e-mail oficial contato@burnei.com.br (link mailto, no rodapé, em privacidade, termos, política editorial e Fale com a gente), rodapé "© 2026 Burnei · burnei.com.br", Instagram @burnei.oficial.
A página /gratidao/ é criptografada no navegador (AES-GCM); para editar, descriptografar e recriptografar.

## Onde comprar (24/12/2026)
- Bloco `.lojas` na home (caixa "já pode ser seu") e na seção `#onde-comprar` de /o-livro/: um cartão por loja, com o logo (`assets/lojas/`), o formato e o link direto para a compra.
- Lojas confirmadas: Clube de Autores (impresso, carrinho `?cart=true`; e-book na página do livro) e Mercado Livre (anúncio MLBU6393023866, ISBN 978-65-266-9663-7).
- Quando o livro aparecer em outra loja (Amazon, Estante Virtual, Google Play, Kobo, Apple Books...), acrescentar um cartão igual nos dois blocos, com o logo da loja e o link direto do anúncio, e registrar aqui.
- Grades: o número de colunas sempre divide a quantidade de cartões (script "Grades equilibradas" em `assets/site.js`); nunca deixar um cartão sozinho na última linha.

## Faixa "Burnout tem dois lados" (24/12/2026)
- Logo abaixo do topo da home (`section.dois-lados`): livro já à venda, relato dos dois lados (empresa e quem trabalha), neutro, sem acusar nem absolver ninguém; foto `assets/img/autor-com-o-livro.jpg`; botões para /o-livro/ e /palestras/ (palestra Burnout Sem Lados). A mesma campanha está no carrossel de sergiomissao.com.br (slide 2) e foi aprovada para o carrossel do missaocoop.com.br.
