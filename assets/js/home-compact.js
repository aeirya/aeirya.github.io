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

  var main = document.querySelector('#main');
  var sidebar = main && main.querySelector('.sidebar');
  var drawerTimer;

  // A short hover-intent delay filters accidental brushes of the moving edge.
  // Keeping the pointer target on the actual grid track avoids overlay flicker.
  function setDrawer(open, delay) {
    clearTimeout(drawerTimer);
    drawerTimer = setTimeout(function () {
      if (mode === 'v2') main.classList.toggle('drawer-open', open);
    }, delay);
  }

  if (sidebar) {
    sidebar.addEventListener('pointerenter', function (event) {
      if (event.pointerType === 'mouse') setDrawer(true, 65);
    });
    sidebar.addEventListener('pointerleave', function (event) {
      if (event.pointerType === 'mouse') setDrawer(false, 130);
    });
  }

  function apply() {
    clearTimeout(drawerTimer);
    if (main) main.classList.remove('drawer-open');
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
