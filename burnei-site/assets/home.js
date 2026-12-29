// Quadros rotativos da home: cada um no seu tempo (data-ms), com pausa.
(function () {
  var paused = matchMedia('(prefers-reduced-motion:reduce)').matches;
  var pb = document.getElementById('pausar');
  if (pb) {
    var label = function () { pb.textContent = paused ? 'Retomar banners' : 'Pausar banners'; };
    pb.addEventListener('click', function () { paused = !paused; label(); });
    label();
  }
  document.querySelectorAll('.rot').forEach(function (r) {
    var s = r.querySelectorAll('.slide'), d = r.querySelectorAll('.dots button'), i = 0, hold = false;
    function show(n) {
      i = n % s.length;
      s.forEach(function (e, k) { e.classList.toggle('on', k === i); });
      d.forEach(function (e, k) { e.setAttribute('aria-current', k === i); });
    }
    d.forEach(function (b, k) { b.addEventListener('click', function () { show(k); }); });
    r.onmouseenter = r.onfocusin = function () { hold = true; };
    r.onmouseleave = r.onfocusout = function () { hold = false; };
    show(0);
    setInterval(function () { if (!paused && !hold) show(i + 1); }, +r.dataset.ms);
  });
})();
