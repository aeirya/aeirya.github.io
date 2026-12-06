/* A homepage-only preference; the regular layout works without JavaScript. */
(function () {
  'use strict';
  var toggle = document.querySelector('.home-compact-toggle');
  if (!toggle) return;

  var key = 'homepage-compact-layout';
  var enabled = false;
  try { enabled = localStorage.getItem(key) === 'true'; } catch (error) {}

  function apply() {
    document.body.classList.toggle('home-compact', enabled);
    toggle.setAttribute('aria-pressed', String(enabled));
  }

  apply();
  toggle.hidden = false;
  toggle.addEventListener('click', function () {
    enabled = !enabled;
    apply();
    try { localStorage.setItem(key, String(enabled)); } catch (error) {}
  });
}());
