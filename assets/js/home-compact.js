/* A homepage-only preference; the regular layout works without JavaScript. */
(function () {
  'use strict';
  var control = document.querySelector('.home-layout-switch');
  if (!control) return;

  var buttons = control.querySelectorAll('[data-layout]');
  var key = 'homepage-layout-mode';
  var mode = 'original';
  try {
    var saved = localStorage.getItem(key);
    if (saved === 'original' || saved === 'v1' || saved === 'v2') {
      mode = saved;
    } else if (localStorage.getItem('homepage-compact-layout') === 'true') {
      mode = 'v1';
    }
  } catch (error) {}

  function apply() {
    document.body.classList.toggle('home-compact', mode === 'v1');
    document.body.classList.toggle('home-compact-v2', mode === 'v2');
    buttons.forEach(function (button) {
      button.setAttribute('aria-pressed', String(button.dataset.layout === mode));
    });
  }

  apply();
  control.hidden = false;
  buttons.forEach(function (button) {
    button.addEventListener('click', function () {
      mode = button.dataset.layout;
      apply();
      try { localStorage.setItem(key, mode); } catch (error) {}
    });
  });
}());
