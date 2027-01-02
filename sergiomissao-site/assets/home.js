// Carrosséis da página inicial: independentes, cada um no seu tempo (data-ms), com pausa, indicadores e gesto de deslizar.
// Os cartões com data-pool trocam de item a cada volta, sorteado entre os itens do próprio site (JSON #hs-pool).
(() => {
  'use strict';
  const reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const NOME = { sergiomissao: 'misson.com.br', burnei: 'burnei.com.br', missaocoop: 'missaocoop.com.br' };
  let pool = [];
  try { pool = JSON.parse(document.getElementById('hs-pool').textContent); } catch (e) { pool = []; }

  // Imagem que não carregar (ex.: site parceiro fora do ar) vira o selo com o nome do site.
  function guard(slide) {
    const img = slide.querySelector('.car-media img');
    if (!img) return;
    const swap = () => {
      if (!img.isConnected) return;
      const m = img.parentElement;
      m.textContent = NOME[slide.dataset.site] || '';
      m.setAttribute('aria-hidden', 'true');
      slide.classList.remove('car-contain');
      slide.classList.add('car-mark');
    };
    if (img.complete && img.naturalWidth === 0) swap(); else img.addEventListener('error', swap, { once: true });
  }

  function fill(slide) {
    let opts = pool.filter(p => p.site === slide.dataset.pool);
    if (!opts.length) return;
    const link = slide.querySelector('.car-link');
    if (opts.length > 1) opts = opts.filter(p => p.link !== link.getAttribute('href'));
    const d = opts[Math.floor(Math.random() * opts.length)];
    link.setAttribute('href', d.link);
    if (d.ext) { link.target = '_blank'; link.rel = 'noopener'; } else { link.removeAttribute('target'); link.removeAttribute('rel'); }
    const media = slide.querySelector('.car-media');
    media.textContent = '';
    slide.classList.toggle('car-mark', !d.imagem);
    slide.classList.toggle('car-contain', !!d.imagem && d.ajuste === 'contain');
    if (d.imagem) {
      const img = new Image();
      img.alt = d.imagemAlt || '';
      img.decoding = 'async';
      img.src = d.imagem;
      media.removeAttribute('aria-hidden');
      media.appendChild(img);
    } else {
      media.textContent = NOME[d.site];
      media.setAttribute('aria-hidden', 'true');
    }
    slide.querySelector('.car-cat').textContent = d.rotulo;
    slide.querySelector('.car-title').textContent = d.titulo;
    slide.querySelector('.sr-only').textContent = d.ext ? ' (abre em nova aba)' : '';
    guard(slide);
  }

  document.querySelectorAll('.car').forEach(car => {
    const slides = [...car.querySelectorAll('.car-slide')];
    const dots = [...car.querySelectorAll('.car-dot')];
    const pause = car.querySelector('.car-pause');
    const controls = car.querySelector('.car-controls');
    const ms = +car.dataset.ms || 5000;
    let i = 0, timer = null, paused = reduce, hover = false, focus = false;
    slides.forEach(s => { if (s.dataset.pool) fill(s); guard(s); });
    controls.hidden = slides.length < 2;

    function show(n) {
      const next = (n + slides.length) % slides.length;
      if (next === 0 && i === slides.length - 1) slides.forEach(s => { if (s.dataset.pool) fill(s); });
      i = next;
      slides.forEach((s, k) => s.classList.toggle('on', k === i));
      dots.forEach((d, k) => k === i ? d.setAttribute('aria-current', 'true') : d.removeAttribute('aria-current'));
    }
    function stop() { clearInterval(timer); timer = null; }
    function start() { stop(); if (!paused && !hover && !focus && !document.hidden && slides.length > 1) timer = setInterval(() => show(i + 1), ms); }
    function label() {
      pause.textContent = paused ? '▶' : '❚❚';
      pause.setAttribute('aria-label', (paused ? 'Retomar' : 'Pausar') + ' a troca automática: ' + car.getAttribute('aria-label'));
    }

    dots.forEach((d, k) => d.addEventListener('click', () => { show(k); start(); }));
    pause.addEventListener('click', () => { paused = !paused; label(); start(); });
    car.addEventListener('pointerenter', e => { if (e.pointerType === 'mouse') { hover = true; stop(); } });
    car.addEventListener('pointerleave', e => { if (e.pointerType === 'mouse') { hover = false; start(); } });
    car.addEventListener('focusin', e => { if (e.target.matches(':focus-visible')) { focus = true; stop(); } });
    car.addEventListener('focusout', e => { if (!car.contains(e.relatedTarget)) { focus = false; start(); } });
    car.addEventListener('keydown', e => {
      if (e.key !== 'ArrowRight' && e.key !== 'ArrowLeft') return;
      e.preventDefault();
      show(i + (e.key === 'ArrowRight' ? 1 : -1));
      if (e.target.matches('.car-link')) slides[i].querySelector('.car-link').focus();
    });
    document.addEventListener('visibilitychange', () => document.hidden ? stop() : start());

    let x0 = null, y0 = null, swiped = false;
    car.addEventListener('touchstart', e => { x0 = e.touches[0].clientX; y0 = e.touches[0].clientY; swiped = false; stop(); }, { passive: true });
    car.addEventListener('touchend', e => {
      if (x0 === null) return;
      const dx = e.changedTouches[0].clientX - x0, dy = e.changedTouches[0].clientY - y0;
      if (Math.abs(dx) > 40 && Math.abs(dx) > Math.abs(dy)) { swiped = true; show(i + (dx < 0 ? 1 : -1)); }
      x0 = null; start();
    });
    car.addEventListener('touchcancel', () => { x0 = null; start(); });
    car.addEventListener('click', e => { if (swiped) { e.preventDefault(); swiped = false; } }, true);

    label();
    show(0);
    start();
  });
})();
