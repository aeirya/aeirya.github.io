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
  var drawerIntent = false;
  var archive = main && main.querySelector('.archive');
  var desktop = window.matchMedia('(min-width: 1024px) and (hover: hover) and (pointer: fine)');
  var measureFrame;

  // Reserve the original content height so widening the article cannot pull
  // the footer upward. Measure at the original width without moving the live UI.
  function reserveFooterSpace() {
    if (!archive || mode === 'original' || !desktop.matches) {
      if (main) main.style.removeProperty('--home-original-height');
      return;
    }
    var style = getComputedStyle(main);
    var column = parseFloat(style.getPropertyValue('--home-original-column'));
    var width = main.clientWidth - parseFloat(style.paddingInlineStart) -
      parseFloat(style.paddingInlineEnd) - column;
    if (!(width > 0)) return;

    var probe = archive.cloneNode(true);
    probe.setAttribute('aria-hidden', 'true');
    probe.inert = true;
    probe.querySelectorAll('[id]').forEach(function (element) { element.removeAttribute('id'); });
    Object.assign(probe.style, {
      position: 'absolute', top: '0', left: '0', visibility: 'hidden',
      pointerEvents: 'none', width: width + 'px', float: 'none'
    });
    main.appendChild(probe);
    var probeStyle = getComputedStyle(probe);
    var height = probe.getBoundingClientRect().height +
      parseFloat(probeStyle.marginTop) + parseFloat(probeStyle.marginBottom);
    probe.remove();

    // Open Education/Contact can be taller than the article. Measure the
    // uncollapsed profile too, including its native sticky height limit.
    if (sidebar) {
      var railProbe = document.createElement('div');
      var profile = sidebar.cloneNode(true);
      railProbe.setAttribute('aria-hidden', 'true');
      railProbe.inert = true;
      profile.querySelectorAll('[id]').forEach(function (element) { element.removeAttribute('id'); });
      Object.assign(railProbe.style, {
        position: 'absolute', top: '0', left: '0', visibility: 'hidden',
        pointerEvents: 'none', width: (column - parseFloat(style.paddingInlineStart)) + 'px'
      });
      Object.assign(profile.style, {
        position: 'relative', top: 'auto', float: 'none', width: '100%'
      });
      railProbe.appendChild(profile);
      main.appendChild(railProbe);
      height = Math.max(height, profile.getBoundingClientRect().height);
      railProbe.remove();
    }
    main.style.setProperty('--home-original-height', height + 'px');
  }

  function scheduleMeasure() {
    cancelAnimationFrame(measureFrame);
    measureFrame = requestAnimationFrame(reserveFooterSpace);
  }

  if (sidebar) sidebar.addEventListener('toggle', scheduleMeasure, true);
  window.addEventListener('resize', scheduleMeasure);
  window.addEventListener('load', scheduleMeasure);
  if (document.fonts) document.fonts.ready.then(scheduleMeasure);

  // Retain the actual open height as well, including minor theme differences
  // between the measured profile and a live disclosure.
  function retainOpenHeight() {
    if (mode !== 'v2' || !desktop.matches || !main) return;
    if (main.classList.contains('drawer-open') || sidebar.querySelector(':focus-visible')) {
      var height = main.getBoundingClientRect().height;
      main.style.setProperty('--home-original-height', height + 'px');
    }
  }

  if (main) main.addEventListener('transitionend', function (event) {
    if (event.target === main && event.propertyName === 'grid-template-columns') retainOpenHeight();
  });

  // A short hover-intent delay filters accidental brushes of the moving edge.
  // Keeping the pointer target on the actual grid track avoids overlay flicker.
  function setDrawer(open, delay) {
    if (drawerIntent === open) return;
    drawerIntent = open;
    clearTimeout(drawerTimer);
    drawerTimer = setTimeout(function () {
      if (mode === 'v2') {
        if (!open) retainOpenHeight();
        main.classList.toggle('drawer-open', open);
      }
    }, delay);
  }

  if (sidebar) {
    // The white rail moves inward as it opens. Keep its original left edge
    // inside the hit area so the animation cannot evict a stationary pointer.
    document.addEventListener('pointermove', function (event) {
      if (event.pointerType !== 'mouse' || mode !== 'v2' || !desktop.matches) return;
      var rect = sidebar.getBoundingClientRect();
      var style = getComputedStyle(main);
      var rootSize = parseFloat(getComputedStyle(document.documentElement).fontSize);
      var outset = parseFloat(style.getPropertyValue('--rail-outset')) * rootSize;
      var left = main.getBoundingClientRect().left + parseFloat(style.paddingInlineStart) - outset;
      var inside = event.clientX >= Math.min(left, rect.left) && event.clientX < rect.right &&
        event.clientY >= rect.top && event.clientY < rect.bottom;
      setDrawer(inside, inside ? 65 : 150);
    });
    document.addEventListener('pointerout', function (event) {
      if (event.pointerType === 'mouse' && !event.relatedTarget) setDrawer(false, 150);
    });
  }

  function apply() {
    clearTimeout(drawerTimer);
    drawerIntent = false;
    if (main) main.classList.remove('drawer-open');
    document.body.classList.toggle('home-compact', mode === 'v1');
    document.body.classList.toggle('home-compact-v2', mode === 'v2');
    buttons.forEach(function (button) {
      button.setAttribute('aria-pressed', String(button.dataset.layout === mode));
    });
    reserveFooterSpace();
  }

  control.hidden = false;
  apply();
  buttons.forEach(function (button) {
    button.addEventListener('click', function () {
      mode = button.dataset.layout;
      apply();
      try { localStorage.setItem(key, mode); } catch (error) {}
    });
  });
}());
