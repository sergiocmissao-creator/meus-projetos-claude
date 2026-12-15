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
