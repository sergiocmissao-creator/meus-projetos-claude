// Carrossel único da home: 5 s por slide (data-ms), setas, pontos e pausa.
(function () {
  var c = document.getElementById('carrossel');
  if (!c) return;
  var s = c.querySelectorAll('.cslide'), d = c.querySelectorAll('.cpontos button'), pb = document.getElementById('pausar');
  var ms = +c.dataset.ms, i = 0, mouse = false, foco = false, t;
  var paused = matchMedia('(prefers-reduced-motion:reduce)').matches;

  function agendar() {
    clearTimeout(t);
    if (!paused && !mouse && !foco) t = setTimeout(function () { show(i + 1); }, ms);
  }
  function show(n) {
    i = (n + s.length) % s.length;
    s.forEach(function (e, k) { e.classList.toggle('on', k === i); });
    d.forEach(function (e, k) { e.setAttribute('aria-current', k === i); });
    agendar();
  }
  function rotulo() { pb.textContent = paused ? 'Retomar' : 'Pausar'; }
  pb.addEventListener('click', function () { paused = !paused; rotulo(); agendar(); });
  c.querySelectorAll('.cseta').forEach(function (b) { b.addEventListener('click', function () { show(i + +b.dataset.passo); }); });
  d.forEach(function (b, k) { b.addEventListener('click', function () { show(k); }); });
  // Só o mouse e o foco de teclado seguram a troca; um toque na tela não trava o carrossel.
  var palco = c.querySelector('.cpalco');
  palco.addEventListener('pointerenter', function (e) { if (e.pointerType === 'mouse') { mouse = true; agendar(); } });
  palco.addEventListener('pointerleave', function () { mouse = false; agendar(); });
  c.addEventListener('focusin', function (e) { if (e.target !== pb && e.target.matches(':focus-visible')) { foco = true; agendar(); } });
  c.addEventListener('focusout', function () { foco = false; agendar(); });
  rotulo();
  show(0);
})();
