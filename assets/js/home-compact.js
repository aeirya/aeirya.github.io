/* A homepage-only preference; the regular layout works without JavaScript. */
(function () {
  'use strict';
  var control = document.querySelector('.home-layout-switch');
  if (!control) return;

  var buttons = control.querySelectorAll('[data-layout]');
  var mode = 'v2';
  var toolkitEnabled = new URLSearchParams(window.location.search).get('layout-tools') === '1';

  var main = document.querySelector('#main');
  var sidebar = main && main.querySelector('.sidebar');
  var drawerTimer;
  var drawerIntent = false;
  var archive = main && main.querySelector('.archive');
  var desktop = window.matchMedia('(min-width: 1024px) and (hover: hover) and (pointer: fine)');
  var measureFrame;
  var tuning = document.querySelector('.home-layout-tuning');
  // Keep the temporary controls outside the moving grid, so dragging a slider
  // cannot move its own hit target.
  if (tuning && main) main.before(tuning);
  var sidebarInput = document.querySelector('#home-sidebar-offset');
  var contentInput = document.querySelector('#home-content-align');
  var preview = document.querySelector('#home-drawer-preview');
  var tuningKey = 'homepage-v2-layout-toolkit';
  var defaults = { sidebar: 0.70, content: 0.30 };
  var settings = Object.assign({}, defaults);
  function ratio(value, fallback) {
    return typeof value === 'number' && Number.isFinite(value) ? Math.min(1, Math.max(0, value)) : fallback;
  }
  try {
    if (toolkitEnabled) {
      var savedTuning = JSON.parse(localStorage.getItem(tuningKey) || '{}');
      settings.sidebar = ratio(savedTuning.sidebar, defaults.sidebar);
      settings.content = ratio(savedTuning.content, defaults.content);
    }
  } catch (error) {}

  function updateControls() {
    if (!tuning) return;
    tuning.hidden = !toolkitEnabled || mode !== 'v2';
    sidebarInput.value = settings.sidebar;
    contentInput.value = settings.content;
    document.querySelector('#home-sidebar-value').textContent = settings.sidebar.toFixed(2);
    document.querySelector('#home-content-value').textContent = settings.content.toFixed(2);
  }

  function applyGeometry(style, column, width) {
    var originalLeft = main.getBoundingClientRect().left + parseFloat(style.paddingInlineStart);
    var rootSize = parseFloat(getComputedStyle(document.documentElement).fontSize);
    var foldedLeft = Math.max(12, originalLeft / 2);
    var openLeft = originalLeft * settings.sidebar;
    var foldedWidth = parseFloat(style.getPropertyValue('--folded-width')) * rootSize;
    var outset = parseFloat(style.getPropertyValue('--rail-outset')) * rootSize;
    var gap = parseFloat(style.columnGap);
    var openWidth = column - rootSize;
    var rightmost = document.documentElement.clientWidth - width;
    function position(left) {
      return left + Math.max(0, rightmost - left) * settings.content;
    }
    main.style.setProperty('--rail-edge-offset', Math.max(0, originalLeft - foldedLeft) + 'px');
    main.style.setProperty('--rail-open-offset', (originalLeft - openLeft) + 'px');
    main.style.setProperty('--article-width', width + 'px');
    // Consume existing whitespace before pushing the article. Its preferred
    // alignment is measured once from the folded layout, not recalculated
    // from the moving drawer. Keep a small breathing gap when possible.
    var preferred = position(foldedLeft + foldedWidth + outset);
    var openRight = openLeft + openWidth;
    var clearance = settings.content === 0 ? 0 : Math.min(rootSize * 0.4, Math.max(0, rightmost - openRight));
    var opened = Math.max(preferred, openRight + clearance);
    main.style.setProperty('--article-folded-offset', (preferred - originalLeft - foldedWidth - gap) + 'px');
    main.style.setProperty('--article-open-offset', (opened - originalLeft - openWidth - gap) + 'px');
  }

  // Reserve the original content height so widening the article cannot pull
  // the footer upward. Measure at the original width without moving the live UI.
  function reserveFooterSpace() {
    if (!archive || mode === 'original' || !desktop.matches) {
      if (main) {
        main.style.removeProperty('--home-original-height');
        main.style.removeProperty('--rail-edge-offset');
      }
      return;
    }
    var style = getComputedStyle(main);
    var column = parseFloat(style.getPropertyValue('--home-original-column'));
    var width = main.clientWidth - parseFloat(style.paddingInlineStart) -
      parseFloat(style.paddingInlineEnd) - column;
    if (!(width > 0)) return;
    if (mode === 'v2') {
      applyGeometry(style, column, width);
      // Reserve only the extra portrait height needed for a normal drawer
      // expansion, not a full historical page height or viewport filler.
      if (sidebarStack && sidebarStack.parentElement === main) {
        var rootSize = parseFloat(getComputedStyle(document.documentElement).fontSize);
        var density = parseFloat(getComputedStyle(main).getPropertyValue('--scroll-density')) || 0;
        var portrait = sidebar.querySelector('.author__avatar img');
        var openPortrait = Math.min(column - rootSize - 1.7 * rootSize * density, 190 - 2 * rootSize * density);
        var limit = parseFloat(getComputedStyle(sidebar).maxHeight);
        var growth = portrait ? Math.max(0, openPortrait - portrait.getBoundingClientRect().width) : 0;
        if (Number.isFinite(limit)) growth = Math.min(growth, Math.max(0, limit - sidebar.offsetHeight));
        main.style.setProperty('--home-original-height', (sidebarStack.offsetHeight + growth) + 'px');
      } else {
        main.style.removeProperty('--home-original-height');
      }
      return;
    }

    var probe = archive.cloneNode(true);
    probe.setAttribute('aria-hidden', 'true');
    probe.inert = true;
    probe.querySelectorAll('[id]').forEach(function (element) { element.removeAttribute('id'); });
    Object.assign(probe.style, {
      position: 'absolute', top: '0', left: '0', visibility: 'hidden',
      pointerEvents: 'none', width: width + 'px', float: 'none', marginInlineStart: '0'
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
      var profileHeight = profile.getBoundingClientRect().height;
      if (audienceWidget && !audienceWidget.hidden && (audienceWidget.parentElement === main || audienceWidget.parentElement === sidebarStack)) {
        var dockStyle = getComputedStyle(audienceWidget);
        var profileStyle = getComputedStyle(profile);
        profileHeight += audienceWidget.offsetHeight + parseFloat(dockStyle.marginBottom) +
          parseFloat(profileStyle.marginTop) + parseFloat(profileStyle.marginBottom) +
          Math.max(parseFloat(style.rowGap) || 0, 20) + 10;
      }
      height = Math.max(height, profileHeight);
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

  // A short hover-intent delay filters accidental brushes of the moving edge.
  // Keeping the pointer target on the actual grid track avoids overlay flicker.
  function setDrawer(open, delay) {
    if (preview && preview.checked && mode === 'v2') return;
    if (drawerIntent === open) return;
    drawerIntent = open;
    clearTimeout(drawerTimer);
    drawerTimer = setTimeout(function () {
      if (mode === 'v2') {
        main.classList.toggle('drawer-open', open);
      }
    }, delay);
  }

  if (sidebar) {
    // The viewport edge belongs to the drawer. No overlay or invisible
    // clickable layer is needed: hover intent is calculated from geometry.
    document.addEventListener('pointermove', function (event) {
      if (event.pointerType !== 'mouse' || mode !== 'v2' || !desktop.matches) return;
      if (event.target.closest && event.target.closest('.home-audience-widget')) {
        // Do not move the panel out from under the pointer.
        clearTimeout(drawerTimer);
        drawerIntent = main.classList.contains('drawer-open');
        return;
      }
      var rect = sidebar.getBoundingClientRect();
      var mainRect = main.getBoundingClientRect();
      var right = Math.min(rect.right + 8, archive.getBoundingClientRect().left - 4);
      var x = event.clientX;
      var y = event.clientY;
      // The first 12px also wake the drawer from the top-left corner.
      // Stop at the end of the main section so the footer stays independent.
      var edge = x >= 0 && x <= 12 && y >= 0 && y < mainRect.bottom &&
        mainRect.top < window.innerHeight;
      var rail = x >= 0 && x < right && y >= rect.top - 12 && y < rect.bottom + 12;
      var inside = edge || rail;
      setDrawer(inside, inside ? 65 : 150);
    });
    document.addEventListener('pointerout', function (event) {
      if (event.pointerType === 'mouse' && !event.relatedTarget) setDrawer(false, 150);
    });
  }

  function apply() {
    clearTimeout(drawerTimer);
    drawerIntent = false;
    if (preview) preview.checked = false;
    if (main) main.classList.remove('drawer-open');
    document.body.classList.toggle('home-compact', mode === 'v1');
    document.body.classList.toggle('home-compact-v2', mode === 'v2');
    buttons.forEach(function (button) {
      button.setAttribute('aria-pressed', String(button.dataset.layout === mode));
    });
    updateControls();
    if (typeof positionAudience === 'function') positionAudience();
    reserveFooterSpace();
  }

  if (tuning) {
    function saveTuning() {
      updateControls();
      try { localStorage.setItem(tuningKey, JSON.stringify(settings)); } catch (error) {}
      scheduleMeasure();
    }
    sidebarInput.addEventListener('input', function () { settings.sidebar = Number(sidebarInput.value); saveTuning(); });
    contentInput.addEventListener('input', function () { settings.content = Number(contentInput.value); saveTuning(); });
    tuning.querySelector('[data-layout-reset]').addEventListener('click', function () {
      settings = Object.assign({}, defaults);
      saveTuning();
    });
    preview.addEventListener('change', function () {
      clearTimeout(drawerTimer);
      drawerIntent = preview.checked;
      main.classList.toggle('drawer-open', preview.checked);
    });
  }

  // Audience preferences are independent of visual layout and stay on this device.
  var audienceWidget = document.querySelector('.home-audience-widget');
  var positionAudience;
  var sidebarStack;
  var scrollFrame;
  var scrolled = false;
  var scrollThreshold = 48;
  var densityTimer;
  if (audienceWidget) {
    // One sticky stack keeps the two panels in flow and stops at #main.
    // The historical v1 and touch layouts retain their own placement.
    sidebarStack = document.createElement('div');
    sidebarStack.className = 'home-sidebar-stack';

    function updateScrollDensity() {
      scrollFrame = undefined;
      if (mode !== 'v2' || !desktop.matches) {
        clearTimeout(densityTimer);
        main.classList.remove('sidebar-scrolled');
        scrolled = false;
        return;
      }
      // One discrete density change per direction, with hysteresis so
      // tiny scroll reversals near the threshold do not toggle the layout.
      var y = window.scrollY;
      var previous = scrolled;
      if (!scrolled && y >= scrollThreshold) scrolled = true;
      else if (scrolled && y <= scrollThreshold * 0.4) scrolled = false;
      if (previous !== scrolled) {
        main.classList.toggle('sidebar-scrolled', scrolled);
        // Keep the existing footer reservation while the single density
        // animation runs; measure the settled geometry, not an in-between frame.
        clearTimeout(densityTimer);
        if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
          scheduleMeasure();
        } else {
          densityTimer = setTimeout(scheduleMeasure, 260);
        }
      }
    }

    function onScroll() {
      if (scrollFrame === undefined) scrollFrame = requestAnimationFrame(updateScrollDensity);
    }

    positionAudience = function () {
      var docked = desktop.matches && mode !== 'original' && sidebar;
      var stacked = docked && mode === 'v2';
      main.classList.toggle('has-audience-dock', Boolean(docked && !stacked));
      if (stacked) {
        if (sidebarStack.parentElement !== main) main.insertBefore(sidebarStack, archive);
        if (sidebar.parentElement !== sidebarStack) sidebarStack.appendChild(sidebar);
        if (audienceWidget.parentElement !== sidebarStack) sidebarStack.appendChild(audienceWidget);
      } else {
        if (sidebar && sidebar.parentElement !== main) main.insertBefore(sidebar, archive);
        if (docked) {
          if (audienceWidget.parentElement !== main) main.insertBefore(audienceWidget, archive);
        } else {
          if (audienceWidget.parentElement !== archive) archive.prepend(audienceWidget);
        }
        sidebarStack.remove();
      }
      var scrollRange = document.documentElement.scrollHeight - window.innerHeight;
      scrollThreshold = Math.max(12, Math.min(48, scrollRange * 0.5));
      updateScrollDensity();
    };
    window.addEventListener('scroll', onScroll, { passive: true });
    window.addEventListener('resize', positionAudience);
    var options = audienceWidget.querySelector('.home-audience-options');
    var choices = options.querySelectorAll('[data-audience]');
    var views = document.querySelectorAll('[data-audience-view]');
    var audienceKey = 'homepage-audience';
    var audienceNames = { general: 'General visitor', researcher: 'Researcher', developer: 'Developer' };
    var audience = 'general';
    try {
      var savedAudience = localStorage.getItem(audienceKey);
      if (Object.prototype.hasOwnProperty.call(audienceNames, savedAudience)) audience = savedAudience;
    } catch (error) {}

    function setAudience(value) {
      audience = value;
      views.forEach(function (view) { view.hidden = view.dataset.audienceView !== value; });
      choices.forEach(function (choice) { choice.setAttribute('aria-pressed', String(choice.dataset.audience === value)); });
      scheduleMeasure();
    }

    choices.forEach(function (choice) {
      choice.addEventListener('click', function () {
        setAudience(choice.dataset.audience);
        try { localStorage.setItem(audienceKey, audience); } catch (error) {}
      });
    });
    // The widget lives in the homepage layout independently of drawer hover.
    setAudience(audience);
    audienceWidget.hidden = false;
    positionAudience();
  }

  control.hidden = !toolkitEnabled;
  apply();
  buttons.forEach(function (button) {
    button.addEventListener('click', function () {
      mode = button.dataset.layout;
      apply();
      // Historical layout modes are previews, never public defaults.
    });
  });
}());
