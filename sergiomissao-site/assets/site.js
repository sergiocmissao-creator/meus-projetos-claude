(() => {
  'use strict';
  document.documentElement.classList.add('js');
  const button = document.getElementById('menu-button');
  const nav = document.getElementById('nav');
  function closeMenu() { nav?.classList.remove('open'); button?.setAttribute('aria-expanded', 'false'); }
  button?.addEventListener('click', () => { const open = nav.classList.toggle('open'); button.setAttribute('aria-expanded', String(open)); if (open) nav.querySelector('a')?.focus(); });
  nav?.querySelectorAll('a').forEach(a => a.addEventListener('click', closeMenu));
  document.addEventListener('keydown', e => { if (e.key === 'Escape' && nav?.classList.contains('open')) { closeMenu(); button.focus(); } });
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

// Carrossel de destaques da página inicial (dez/2026): 5 slides em volta contínua,
// troca a cada 5 s, sempre para a frente: do último slide segue para o primeiro sem voltar pelos outros (parada no mouse, no foco, com a aba oculta ou pelo botão; sem troca automática com movimento reduzido).
// 7 slides equilibrados entre os sites; os slides 4 (MissãoCoop) e 7 (burnei) sorteiam um item do próprio site a cada volta.
(() => {
  'use strict';
  const root = document.querySelector('.home-slider');
  const track = document.getElementById('hs-track');
  if (!root || !track) return;
  const slides = [...track.children];
  const dots = [...root.querySelectorAll('.hs-dot')];
  const pauseBtn = root.querySelector('.hs-pause');
  const SITES = ['sergiomissao', 'burnei', 'missaocoop'];
  const NOME = { sergiomissao: 'sergiomissao.com.br', burnei: 'burnei.com.br', missaocoop: 'missaocoop.com.br' };
  const reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  let pool = [];
  try { pool = JSON.parse(document.getElementById('hs-pool').textContent); } catch (e) { pool = []; }
  const esc = s => String(s ?? '').replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));

  // Slides de sorteio (4 = MissãoCoop, 7 = burnei): cada um escolhe um item do próprio site, trocado a cada volta.
  const randomSlots = slides.filter(s => (s.dataset.slot || '').startsWith('aleatorio'));
  const lastPick = {};
  function fillRandom() {
    randomSlots.forEach(slot => {
      const site = slot.dataset.site;
      let opts = pool.filter(p => p.site === site);
      if (!opts.length) return;
      if (opts.length > 1 && lastPick[site]) opts = opts.filter(p => p.link !== lastPick[site]);
      const d = opts[Math.floor(Math.random() * opts.length)];
      lastPick[site] = d.link;
      const ext = d.ext ? ' target="_blank" rel="noopener"' : '';
      const media = d.imagem
        ? `<span class="hs-media hs-${esc(d.ajuste)}"><img src="${esc(d.imagem)}" alt="${esc(d.imagemAlt)}" loading="lazy" decoding="async"></span>`
        : `<span class="hs-media hs-mark" aria-hidden="true">${esc(NOME[d.site])}</span>`;
      const active = slot.classList.contains('is-active');
      slot.className = `hs-slide hs-${d.site}${d.imagem ? '' : ' hs-noimg'}${active ? ' is-active' : ''}`;
      slot.innerHTML = `<a class="hs-link" href="${esc(d.link)}"${ext}${active ? '' : ' tabindex="-1"'}><img class="hs-logo" src="/img/logos/${esc(d.site)}.png" alt="" width="52" height="52" decoding="async"><span class="hs-text"><span class="hs-site">${esc(NOME[d.site])}</span><span class="hs-rotulo">${esc(d.rotulo)}</span><span class="hs-titulo">${esc(d.titulo)}</span><span class="hs-desc">${esc(d.texto)}</span><span class="hs-cta">${esc(d.cta)}${d.ext ? ' <span class="sr-only">(abre em nova aba)</span>' : ''} <span aria-hidden="true">→</span></span></span>${media}</a>`;
      guardImages(slot);
      const n = slides.indexOf(slot);
      if (dots[n]) dots[n].setAttribute('aria-label', `Destaque ${n + 1}: ${d.titulo}`);
    });
  }
  // Imagem que não carregar (ex.: site parceiro fora do ar) vira o selo com o nome do site.
  function guardImages(scope) {
    scope.querySelectorAll('.hs-media img').forEach(img => {
      const swap = () => { if (!img.isConnected) return; const m = img.parentElement; const slide = m.closest('.hs-slide'); m.className = 'hs-media hs-mark'; m.setAttribute('aria-hidden', 'true'); m.textContent = slide.querySelector('.hs-site')?.textContent || ''; slide.classList.add('hs-noimg'); };
      if (img.complete && img.naturalWidth === 0 && img.getAttribute('src')) swap(); else img.addEventListener('error', swap, { once: true });
    });
  }
  fillRandom();
  guardImages(track);

  let i = 0, timer = null, userPaused = false, hover = false;
  const N = slides.length;
  // cópia do primeiro slide no fim da trilha: permite a volta contínua (último → primeiro) sem rebobinar
  const clone = slides[0].cloneNode(true);
  clone.removeAttribute('id'); clone.setAttribute('aria-hidden', 'true'); clone.setAttribute('inert', '');
  clone.querySelectorAll('a').forEach(a => a.setAttribute('tabindex', '-1'));
  track.appendChild(clone);
  function setX(k, anim) {
    if (!anim) track.style.transition = 'none';
    track.style.transform = `translateX(${-100 * k}%)`;
    if (!anim) { void track.offsetWidth; track.style.transition = ''; }
  }
  function go(n, manual) {
    const next = (n + N) % N;
    const fwdWrap = !reduce && i === N - 1 && n === N;
    const backWrap = !reduce && i === 0 && n === -1;
    if (i === N - 1 && next === 0) { fillRandom(); }
    i = next;
    if (fwdWrap) {
      clone.classList.add('is-active');
      setX(N, true);
      let ok = false;
      const done = e => {
        if (ok || (e && (e.target !== track || e.propertyName !== 'transform'))) return;
        ok = true; track.removeEventListener('transitionend', done);
        clone.classList.remove('is-active'); setX(0, false);
      };
      track.addEventListener('transitionend', done);
      setTimeout(done, 900);
    } else if (backWrap) {
      setX(N, false); setX(N - 1, true);
    } else {
      setX(i, true);
    }
    slides.forEach((s, k) => {
      const on = k === i;
      s.classList.toggle('is-active', on);
      s.setAttribute('aria-hidden', String(!on));
      s.querySelectorAll('a').forEach(a => on ? a.removeAttribute('tabindex') : a.setAttribute('tabindex', '-1'));
    });
    dots.forEach((d, k) => k === i ? d.setAttribute('aria-current', 'true') : d.removeAttribute('aria-current'));
    track.setAttribute('aria-live', manual ? 'polite' : 'off');
  }
  function stop() { clearInterval(timer); timer = null; }
  function start() { stop(); if (!reduce && !userPaused && !hover && !document.hidden) timer = setInterval(() => go(i + 1), 5000); }

  root.querySelector('.hs-prev')?.addEventListener('click', () => { go(i - 1, true); start(); });
  root.querySelector('.hs-next')?.addEventListener('click', () => { go(i + 1, true); start(); });
  dots.forEach((d, k) => d.addEventListener('click', () => { go(k, true); start(); }));
  pauseBtn?.addEventListener('click', () => {
    userPaused = !userPaused;
    pauseBtn.setAttribute('aria-pressed', String(userPaused));
    pauseBtn.setAttribute('aria-label', userPaused ? 'Retomar a troca automática' : 'Pausar a troca automática');
    pauseBtn.textContent = userPaused ? '▶' : '❚❚';
    userPaused ? stop() : start();
  });
  if (reduce && pauseBtn) pauseBtn.hidden = true;
  root.addEventListener('mouseenter', () => { hover = true; stop(); });
  root.addEventListener('mouseleave', () => { hover = false; start(); });
  root.addEventListener('focusin', () => { hover = true; stop(); });
  root.addEventListener('focusout', e => { if (!root.contains(e.relatedTarget)) { hover = false; start(); } });
  root.addEventListener('keydown', e => {
    if (e.key === 'ArrowRight') { go(i + 1, true); e.preventDefault(); }
    if (e.key === 'ArrowLeft') { go(i - 1, true); e.preventDefault(); }
  });
  document.addEventListener('visibilitychange', () => document.hidden ? stop() : start());
  let x0 = null, y0 = null, moved = false;
  track.addEventListener('touchstart', e => { x0 = e.touches[0].clientX; y0 = e.touches[0].clientY; moved = false; stop(); }, { passive: true });
  track.addEventListener('touchend', e => {
    if (x0 === null) return;
    const dx = e.changedTouches[0].clientX - x0, dy = e.changedTouches[0].clientY - y0;
    if (Math.abs(dx) > 40 && Math.abs(dx) > Math.abs(dy)) { moved = true; go(i + (dx < 0 ? 1 : -1), true); }
    x0 = null; start();
  });
  track.addEventListener('click', e => { if (moved) { e.preventDefault(); moved = false; } }, true);
  go(0);
  start();
})();

// Grades equilibradas (padrão dos sites sergiomissao.com.br, burnei.com.br e missaocoop.com.br, 24/12/2026):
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
