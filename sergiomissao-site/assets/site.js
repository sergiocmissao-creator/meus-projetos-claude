(() => {
  'use strict';
  document.documentElement.classList.add('js');
  const year = document.getElementById('ano');
  if (year) year.textContent = new Date().getFullYear();

  // Links antigos de campanha e de artigos continuam chegando ao destino certo.
  const legacy = {
    mentoria:'/mentoria/', avaliacao:'/mentoria/#avaliacao', entrevistas:'/mentoria/#entrevistas',
    'preparacao-entrevistas':'/mentoria/#entrevistas', consultoria:'/consultoria/', treinamentos:'/treinamentos/',
    palestras:'/palestras/', 'palestras-detalhe':'/palestras/', 'palestra-burnout':'/palestras/burnout-sem-lados/',
    'palestra-desaprenda':'/palestras/desaprenda-a-liderar/', 'palestra-dono':'/palestras/a-experiencia-do-dono/',
    sobre:'/sobre/', contato:'/contato/', artigos:'/artigos/', posts:'/posts/', ladob:'/artigos/', cooperativas:'/cooperativismo/',
    duvidas:'/contato/#duvidas', 'como-funciona':'/contato/', destaques:'/palestras/burnout-sem-lados/'
  };
  function restoreLegacyLink() {
    if (!['/', '/index.html'].includes(location.pathname)) return;
    const hash = location.hash.slice(1);
    if (legacy[hash]) location.replace(legacy[hash]);
    else if (/^artigo-[a-z0-9-]+$/.test(hash)) location.replace('/artigos/' + hash.slice(7) + '/');
    else if (hash === 'topo') window.scrollTo(0,0);
  }
  restoreLegacyLink();
  window.addEventListener('hashchange', restoreLegacyLink);

  // Ficha das palestras: imprimir ou salvar em PDF.
  document.querySelectorAll('.js-print').forEach(b => { b.hidden = false; b.addEventListener('click', () => window.print()); });

  // Conteúdos: filtro por texto, formato e tema. Sem JS, a lista completa continua visível.
  const list = document.getElementById('lista');
  const filters = document.querySelector('.filters');
  if (list && filters) {
    filters.hidden = false;
    const q = document.getElementById('busca'), fmt = document.getElementById('f-formato'), tema = document.getElementById('f-tema');
    const count = document.querySelector('.c-count'), empty = document.querySelector('.c-empty');
    const items = [...list.querySelectorAll('.c-item')];
    const norm = s => s.normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase();
    items.forEach(li => { li.dataset.busca = norm(li.textContent); });
    const params = new URLSearchParams(location.search);
    if (params.get('q')) q.value = params.get('q');
    if (params.get('tema')) tema.value = params.get('tema');
    if (params.get('formato')) fmt.value = params.get('formato');
    function apply() {
      const words = norm(q.value.trim()).split(/\s+/).filter(Boolean);
      let shown = 0;
      items.forEach(li => {
        const ok = (!fmt.value || li.dataset.formato === fmt.value) && (!tema.value || li.dataset.tema === tema.value) && words.every(w => li.dataset.busca.includes(w));
        li.hidden = !ok; if (ok) shown++;
      });
      count.textContent = shown === items.length ? `${items.length} conteúdos` : `${shown} de ${items.length} conteúdos`;
      empty.hidden = shown !== 0;
    }
    [q, fmt, tema].forEach(el => el.addEventListener('input', apply));
    filters.addEventListener('submit', e => e.preventDefault());
    filters.addEventListener('reset', () => setTimeout(apply, 0));
    apply();
  }

  // Microanimações suaves ao rolar, respeitando prefers-reduced-motion.
  const reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const els = document.querySelectorAll('.reveal');
  if (reduce || !('IntersectionObserver' in window)) { els.forEach(el => el.classList.add('in')); return; }
  const io = new IntersectionObserver(entries => entries.forEach(en => { if (en.isIntersecting) { en.target.classList.add('in'); io.unobserve(en.target); } }), { rootMargin: '0px 0px -8% 0px' });
  els.forEach(el => io.observe(el));
})();

/* Botão "Enviar mensagem": ao abrir, leva o foco para a opção WhatsApp (dez/2026) */
document.addEventListener('toggle',function(e){var d=e.target;if(d&&d.classList&&d.classList.contains('msg-choice')&&d.open){var a=d.querySelector('.msg-options a');if(a)a.focus();}},true);

/* Botão "Copiar código Pix" (dez/2026) */
document.addEventListener('click',function(e){var b=e.target.closest&&e.target.closest('[data-copy]');if(!b)return;var t=document.getElementById(b.getAttribute('data-copy'));if(!t)return;var done=function(){var o=b.textContent;b.textContent='Código copiado';setTimeout(function(){b.textContent=o;},2500);};if(navigator.clipboard){navigator.clipboard.writeText(t.value).then(done,function(){t.select();document.execCommand('copy');done();});}else{t.select();document.execCommand('copy');done();}});

// Grades equilibradas (padrão dos sites misson.com.br, burnei.com.br e missaocoop.com.br, 24/12/2026):
// o número de colunas sempre divide a quantidade de cartões visíveis (4 em linha, 2 + 2, 3 + 3...), sem cartão sozinho na última linha.
// Sem divisão exata (5, 7...), usa a divisão com a última linha mais cheia, nunca com 1 cartão sozinho.
(function () {
  var SEL = '.grid.two, .grid.three, .grid.four, .chairs, .flow';
  var grids = Array.prototype.slice.call(document.querySelectorAll(SEL));
  if (!grids.length) return;
  function cols(n, max, w) {
    if (max <= 1 || n <= max) return Math.min(n, max);
    for (var c = max; c >= 2; c--) if (n % c === 0) return c;
    if (n === max + 1 && w / n >= 200) return n;                 // ex.: 3 cartões com espaço para 2 colunas: os 3 lado a lado
    var best = 1, gap = Infinity;
    for (var k = max; k >= 2; k--) { var r = n % k; if (r >= 2 && k - r < gap) { gap = k - r; best = k; } }
    return best;                                                 // nunca 1 cartão sozinho na última linha
  }
  function fit() {
    grids.forEach(function (g) {
      g.style.gridTemplateColumns = '';
      var n = Array.prototype.filter.call(g.children, function (c) { return !c.hidden && getComputedStyle(c).display !== 'none'; }).length;
      if (n < 2) return;
      var max = getComputedStyle(g).gridTemplateColumns.split(' ').filter(Boolean).length;
      var c = cols(n, max, g.clientWidth);
      if (c !== max) g.style.gridTemplateColumns = 'repeat(' + c + ', minmax(0, 1fr))';
    });
  }
  fit();
  var t;
  window.addEventListener('resize', function () { clearTimeout(t); t = setTimeout(fit, 120); });
  if (window.MutationObserver) new MutationObserver(function (m) {
    if (m.some(function (r) { return grids.indexOf(r.target) < 0; })) fit();
  }).observe(document.body, { subtree: true, childList: true, attributes: true, attributeFilter: ['hidden'] });
})();
