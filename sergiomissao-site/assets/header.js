// Menu do cabeçalho global (todas as páginas).
(() => {
  'use strict';
  const button = document.getElementById('menu-button');
  const nav = document.getElementById('nav');
  if (!button || !nav) return;
  function close() { nav.classList.remove('open'); button.setAttribute('aria-expanded', 'false'); }
  button.addEventListener('click', () => { const open = nav.classList.toggle('open'); button.setAttribute('aria-expanded', String(open)); if (open) nav.querySelector('a')?.focus(); });
  nav.querySelectorAll('a').forEach(a => a.addEventListener('click', close));
  document.addEventListener('keydown', e => { if (e.key === 'Escape' && nav.classList.contains('open')) { close(); button.focus(); } });
  document.addEventListener('click', e => { if (nav.classList.contains('open') && !e.target.closest('.site-header')) close(); });
})();
