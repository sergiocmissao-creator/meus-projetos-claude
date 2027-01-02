// Quadrados de "Publicidade e parcerias": alternam os slides; param com mouse, foco, aba oculta ou movimento reduzido.
(() => {
  'use strict';
  const reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  document.querySelectorAll('.ad-tile').forEach(tile => {
    const slides = [...tile.querySelectorAll('.ad-slide')];
    const box = tile.querySelector('.ad-dots');
    if (slides.length < 2 || !box) return;
    const dots = [...box.children];
    let i = 0, timer = null, hover = false, focus = false, chosen = false;
    box.hidden = false;
    const show = k => {
      i = k % slides.length;
      slides.forEach((s, j) => s.classList.toggle('on', j === i));
      dots.forEach((d, j) => j === i ? d.setAttribute('aria-current', 'true') : d.removeAttribute('aria-current'));
    };
    const stop = () => { clearInterval(timer); timer = null; };
    // Escolher um ponto encerra a troca automática daquele quadrado.
    const start = () => { stop(); if (!reduce && !chosen && !hover && !focus && !document.hidden) timer = setInterval(() => show(i + 1), +tile.dataset.ms || 5000); };
    dots.forEach((d, k) => d.addEventListener('click', () => { chosen = true; show(k); stop(); }));
    tile.addEventListener('pointerenter', e => { if (e.pointerType === 'mouse') { hover = true; stop(); } });
    tile.addEventListener('pointerleave', e => { if (e.pointerType === 'mouse') { hover = false; start(); } });
    tile.addEventListener('focusin', () => { focus = true; stop(); });
    tile.addEventListener('focusout', e => { if (!tile.contains(e.relatedTarget)) { focus = false; start(); } });
    document.addEventListener('visibilitychange', () => document.hidden ? stop() : start());
    show(0);
    start();
  });
})();
