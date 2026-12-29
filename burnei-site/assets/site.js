// Menu do celular
(function () {
  var btn = document.querySelector('.menu-toggle');
  var nav = document.getElementById('menu');
  if (!btn || !nav) return;
  btn.addEventListener('click', function () {
    var open = nav.classList.toggle('open');
    btn.setAttribute('aria-expanded', open ? 'true' : 'false');
    btn.textContent = open ? 'Fechar' : 'Menu';
  });
  document.addEventListener('keydown', function (e) {
    if (e.key === 'Escape' && nav.classList.contains('open')) {
      nav.classList.remove('open'); btn.setAttribute('aria-expanded', 'false'); btn.textContent = 'Menu'; btn.focus();
    }
  });
})();

// Links de afiliado: marque data-afiliado="true" no link. O aviso de transparência aparece sozinho.
(function () {
  var af = document.querySelectorAll('a[data-afiliado="true"]');
  af.forEach(function (a) { a.rel = 'sponsored noopener'; });
  var aviso = document.getElementById('aviso-afiliados');
  if (af.length && aviso) aviso.classList.add('on');
})();

// Grades equilibradas (padrão dos sites sergiomissao.com.br, burnei.com.br e missaocoop.com.br, 24/12/2026):
// o número de colunas sempre divide a quantidade de cartões visíveis (4 em linha, 2 + 2, 3 + 3...), sem cartão sozinho na última linha.
// Sem divisão exata (5, 7...), usa a divisão com a última linha mais cheia, nunca com 1 cartão sozinho.
(function () {
  var SEL = '.grid.c2, .grid.c3, .grid.c4, .bn-grid, .lojas';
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

// Páginas novas que usam site.js sem a tag de estatísticas.
(function () {
  function carregarGoatCounter() {
    if (window.goatcounter || document.querySelector('script[data-goatcounter], script[src*="gc.zgo.at/count.js"]')) return;
    var script = document.createElement('script');
    script.setAttribute('data-goatcounter', 'https://burnei.goatcounter.com/count');
    script.async = true;
    script.src = '//gc.zgo.at/count.js';
    document.head.appendChild(script);
  }
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', carregarGoatCounter);
  } else {
    carregarGoatCounter();
  }
})();
