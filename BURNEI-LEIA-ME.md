# burnei-site

Site publicado em https://burnei.com.br (Netlify, projeto "burnei", base directory: burnei-site).
Cada commit na main com mudanças nesta pasta publica o site.

Regras fixas: não citar o autor pelo nome (usar "o autor"), sem links pessoais, sem nome da editora (só o link),
livro À VENDA (desde 24/12/2026; não usar mais "pré-venda"), botões "Comprar o livro" levam a /o-livro/#onde-comprar, com todas as lojas (29/12/2026), sem preços, contatos só como link
(exceto CVV 188 e SAMU 192); e-mail oficial contato@burnei.com.br (link mailto, no rodapé, em privacidade, termos, política editorial e Fale com a gente), rodapé "© 2026 Burnei · burnei.com.br", Instagram @burnei.oficial e YouTube youtube.com/@burnei.oficial.
A página /gratidao/ é criptografada no navegador (AES-GCM); para editar, descriptografar e recriptografar.

## Onde comprar (24/12/2026)
- Bloco `.onde-comprar` (`.lojas-blocos`) na home (caixa "já pode ser seu") e na seção `#onde-comprar` de /o-livro/ (capa grande do livro à esquerda, lojas ao lado; no celular, abaixo). Selos de 44 px, todos iguais, só com o logo (Brasil) ou sigla e país (Europa), três por linha. Dois grupos:
  - **No Brasil** (reais): selos do mesmo tamanho, com logo e link direto do anúncio, nesta ordem: Mercado Livre (MLBU6393023866), Estante Virtual (/livro/burnei-U4I-1891-000) e Clube de Autores sempre por último (`?cart=true`).
  - **Em Portugal** (euros): Clube de Autores Portugal (clubedeautores.pt/livro/burnei). Espanha e Alemanha ficam fora, por decisão do Sergio (24/12/2026).
- Abaixo, linha discreta para empresas: o livro é a base da palestra Burnout Sem Lados e de treinamentos para lideranças (link /palestras/).
- Só versão impressa por enquanto: não citar e-book até o Sergio pedir.
- ISBN da edição à venda: 978-65-266-9663-7 (o antigo 978-65-02-51956-1 não tem anúncios).
- Loja nova só entra com anúncio confirmado (título, autor ou ISBN conferidos na página): selo igual aos outros, no grupo do país, antes do Clube de Autores.
- Grades: o número de colunas sempre divide a quantidade de cartões (script "Grades equilibradas" em `assets/site.js`); nunca deixar um cartão sozinho na última linha.

## Faixa "Burnout tem dois lados" (24/12/2026)
- Logo abaixo do topo da home (`section.dois-lados`): livro já à venda, relato dos dois lados (empresa e quem trabalha), neutro, sem acusar nem absolver ninguém; foto `assets/img/autor-com-o-livro.jpg`; botões para /o-livro/ e /palestras/ (palestra Burnout Sem Lados). A mesma campanha está no carrossel de sergiomissao.com.br (slide 2) e foi aprovada para o carrossel do missaocoop.com.br.

## Agendar sessão
- `/reservar/` usa o mesmo app de reserva do sergiomissao.com.br (`reserva/`); `reservar/reservar.js` é cópia do script de lá, mantenha os dois iguais. A origem fica registrada como burnei.com.br.

## Cache (24/12/2026)
- A Netlify manda o navegador guardar /assets/* por 7 dias. Ao mudar `assets/site.css`, `assets/site.js` ou trocar uma imagem de /assets mantendo o nome, atualize o `?v=AAAAMMDD` das referências em todas as páginas (hoje `?v=20261224`).

## Artigos (26/12/2026)
- `/artigos/` traz só textos sobre burnout, saúde mental, esgotamento, assédio e afins, na íntegra, sem nome do autor e sem link do LinkedIn.
- Texto sem primeira pessoa (sem "eu", "nós", "a gente"), assinado "Redação BURNEI!". A versão publicada fica em `scripts/burnei_textos/<slug>.md`; o site SM mantém o original.
- A home mostra cartões com a nota da NR-1 e os 2 textos mais recentes (entre os marcadores `artigo-destaque`). Os quadros rotativos da home são editados à mão. Todo texto termina com "Leia também" com os 2 mais recentes (fora o próprio).
- Para incluir um texto: criar o `.md` em `scripts/burnei_textos/`, acrescentar em `SELECAO` no `scripts/build_burnei_artigos.py` e rodar `python3 scripts/build_burnei_artigos.py` (lê o `editorial.json` do site SM).
- Capas (27/12/2026): toda foto de artigo leva a marca BURNEI! (logo sobre fundo branco) no canto inferior direito, aplicada pelo script. Foto própria do burnei fica em `scripts/burnei_capas/<slug>.jpg` (sem marca); sem ela, o script usa a imagem do `editorial.json`. O logo da marca é `scripts/burnei_capas/_marca-burnei.png`.

## Palestras (27/12/2026)
- A seção Burnout Sem Lados de `/palestras/` mostra a arte da palestra (`assets/img/palestra-burnout-sem-lados.jpg`, fósforo queimando nas duas pontas), logo abaixo da frase de abertura.

## Home em formato de portal (29/12/2026)
- Topo com o BURNEI! da capa (`assets/img/logo-capa.png`), faixa de menu, manchete, dois quadros rotativos (4 s e 6 s, `assets/home.js`), estilos em `assets/home.css`.
- Páginas novas: `/juridico/` e `/ansiedade-e-cids/`. Os textos de saúde e direito aguardam revisão profissional.
- Substitui a faixa "Burnout tem dois lados" como topo (a foto virou a manchete). Em 29/12/2026 o mesmo cabeçalho passou para todas as páginas (`assets/header.css`, ligado antes do `site.css`). O logo com fogo e fumaça (`assets/img/logo-capa.png`) é o padrão no topo e no rodapé; não usar "BURNEI!" em texto como logo.
- "Agendar sessão" não aparece no topo nem no menu (decisão de 29/12/2026); o link fica em `/sobre/`.
- `/servicos/` (botão "Nossos serviços" no topo): Palestras, Treinamentos e Mentoria disponíveis; Consultas on-line, Serviços jurídicos e Cursos como "Em breve" até haver quem os ofereça.

## Datas de conferência (decisão de 30/12/2026)

Nenhuma página mostra data de verificação, conferência, consulta ou revisão ("Última revisão", "Situação conferida em", "Consultado em"). Ficam só as datas de publicação das notícias, dos atos e das fontes.

## Quadrinho do dia (home)
- Desde 30/12/2026 a manchete da home (quadro grande do topo) é "BURNEI! em quadrinhos": fundo laranja com pontinhos, selo "BURNEI! em quadrinhos" no alto, o quadrinho do dia num cartão branco no meio e, embaixo, a faixa preta "Siga a gente no Instagram @burnei.oficial" com o botão "Seguir". O h1 da página continua no HTML (classe .sr). Estilos no fim de assets/home.css.
- O quadrinho fica entre as marcas `<!-- quadrinho-do-dia:inicio -->` e `<!-- quadrinho-do-dia:fim -->` dentro de `.manchete.mq`.
- O livro aparece nos dois quadros pequenos, em posições diferentes: 1º slide de `#r1` (capa) e 3º slide de `#r2` (autor com o livro).
- Fonte: pasta do Google Drive id 1Z7vjJDFbMEO5xA4qihRxnOGFS8E696JB. O nome do arquivo começa com a data do post no Instagram em `aammdd` (ex.: `261230_ A volta da Vera.png`).
- A tarefa agendada "Quadrinho do dia Burnei" troca o quadrinho toda manhã: imagem em `burnei-site/quadrinhos/<aammdd>.jpg`, recortada sem o rodapé do quadrinho (linha, @burnei.oficial, logo e burnei.com.br), 1000 px de largura, JPEG. Em dia sem quadrinho, fica o último publicado.
- Não usar /assets para os quadrinhos (cache de 7 dias); cada dia tem nome de arquivo próprio.

## Home com carrossel único e quadro Destaques (31/12/2026, prévia aguardando aprovação)
- Substitui os quadros `#r1` (4 s) e `#r2` (6 s) por um carrossel `#carrossel` (5 s, `data-ms="5000"`, `assets/home.js`), com setas, pontos, pausa e respeito a movimento reduzido. Cada `a.cslide` tem imagem e título; para incluir um slide, acrescentar também um botão em `.cpontos`.
- À direita, quadro fixo `aside.destaques`: quadrinho do dia (mesma `div.manchete.mq` e mesmas marcas) e três chamadas em `ul.dlista`, editadas à mão. No celular vem logo abaixo do carrossel.
- Ao publicar: ajustar na tarefa "Quadrinho do dia Burnei" as referências a `#r1`/`#r2` (não existirão mais).

## Arquivos das publicações no Drive (31/12/2026)
Conta contato@sergiomissao.com.br, 01 - Burnei / 02 - Gestão de Mídias Sociais. Destino antigo (GESTÃO_MIDIAS_SOCIAIS/BURNEI, id 14oaRZZm0VI-aEIAfvk2OlvgAeDYCSUGR) não é mais usado.
- 02 - Imagens de Posts/Publicações: id 174uRelmmlZ9k3B4vtAnAj0NbIJPtN7x_
  - 01 - Artes com texto: id 1DPhgp2F-6aPLxeT_YpUbztDuCvZuPg5d
  - 02 - Imagens sem texto: id 1kypvEJnGRfQgAR4DrftJSRYHyToDurD-
  - Serie_Quadrinhos: id 1Z7vjJDFbMEO5xA4qihRxnOGFS8E696JB (mesmo id de antes)
- 03 - Textos e Legendas: id 171ho5d21BTTui8-l4t66xHuzRaiyuSDc
- 04 - Vídeos e Reels: id 1p3nYXbPGSZnEIKa86o0ha3qTLnX3LlnM
- 05 - Planejamento e Resultados: id 1I_07eiJ_ALn1obGVoWDWp9rdYm81hJXc
