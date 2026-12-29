/* A homepage-only preference; the regular layout works without JavaScript. */
(function () {
  'use strict';
  var control = document.querySelector('.home-layout-switch');
  if (!control) return;

  var buttons = control.querySelectorAll('[data-layout]');
  var mode = 'v2';
  var params = new URLSearchParams(window.location.search);
  var toolkitEnabled = params.get('layout-tools') === '1';
  var audienceWidget = document.querySelector('.home-audience-widget');
  var placement = params.get('view-as');
  if (placement !== 'legacy' && placement !== 'footer') {
    placement = audienceWidget && audienceWidget.dataset.placement === 'legacy' ? 'legacy' : 'footer';
  }
  var legacy = placement === 'legacy';
  document.body.classList.toggle('audience-footer', !legacy);
  var locationPicker = document.querySelector('#home-view-as');
  if (toolkitEnabled && locationPicker) {
    locationPicker.value = placement;
    locationPicker.addEventListener('change', function () {
      var url = new URL(window.location.href);
      url.searchParams.set('view-as', locationPicker.value);
      window.location.assign(url);
    });
  }

  var main = document.querySelector('#main');
  var sidebar = main && main.querySelector('.sidebar');
  var drawerTimer;
  var drawerIntent = false;
  var lastMouseX, lastMouseY;
  var audienceHover = false;
  var audienceScrollReveal = false;

  function setAudienceHover(open) {
    if (!audienceWidget || audienceHover === open) return;
    audienceHover = open;
    audienceWidget.classList.toggle('audience-hover', open);
  }

  // Enter through the stationary compact rail. Once open, its entire
  // expanded surface (plus a small exit tolerance) remains interactive.
  function audienceHit(x, y) {
    if (!legacy || !audienceWidget || audienceWidget.hidden) return false;
    var rect = audienceWidget.getBoundingClientRect();
    var rootSize = parseFloat(getComputedStyle(document.documentElement).fontSize);
    var slack = audienceHover ? 6 : 0;
    var drawerOpen = main.classList.contains('drawer-open') || sidebar.querySelector(':focus-visible');
    var foldedWidth = parseFloat(getComputedStyle(main).getPropertyValue('--folded-width')) * rootSize;
    var width = drawerOpen || audienceHover || scrolled || audienceScrollReveal ? rect.width : Math.min(rect.width, foldedWidth);
    return x >= rect.left - slack && x <= rect.left + width + slack &&
      y >= rect.top - slack && y <= rect.bottom + slack;
  }
  var archive = main && main.querySelector('.archive');
  var desktop = window.matchMedia('(min-width: 1024px) and (min-aspect-ratio: 5/4) and (hover: hover) and (pointer: fine)');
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
      main.style.removeProperty('--home-original-height');
      if (measureStackHeights) measureStackHeights();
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
      // Layout-generated pointer events must not reopen a moving target.
      if (event.clientX === lastMouseX && event.clientY === lastMouseY) return;
      lastMouseX = event.clientX;
      lastMouseY = event.clientY;
      var inAudience = audienceHit(lastMouseX, lastMouseY);
      setAudienceHover(inAudience && !scrolled && !audienceScrollReveal);
      if (inAudience || (legacy && event.target.closest && event.target.closest('.home-audience-widget'))) {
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
      if (event.pointerType === 'mouse' && !event.relatedTarget) {
        lastMouseX = lastMouseY = undefined;
        setAudienceHover(false);
        setDrawer(false, 150);
      }
    });
  }

  function apply() {
    clearTimeout(drawerTimer);
    drawerIntent = false;
    setAudienceHover(false);
    if (preview) preview.checked = false;
    if (main) main.classList.remove('drawer-open');
    document.body.classList.toggle('home-compact', mode === 'v1');
    document.body.classList.toggle('home-compact-v2', mode === 'v2');
    buttons.forEach(function (button) {
      button.setAttribute('aria-pressed', String(button.dataset.layout === mode));
    });
    updateControls();
    if (typeof positionSidebar === 'function') positionSidebar();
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
  var positionSidebar;
  var sidebarStack;
  var measureStackHeights;
  var scrollFrame;
  var scrolled = false;
  var scrollThreshold = 48;
  if (audienceWidget) {
    // The drawer always needs its sticky wrapper, even with View as in the footer.
    // The historical v1 and touch layouts retain their own placement.
    sidebarStack = document.createElement('div');
    sidebarStack.className = 'home-sidebar-stack';
    // Measure both resting heights of the expanded stack offscreen.
    // The same CSS density value interpolates between these two endpoints
    // and controls the actual sidebar, so the footer has no second animation.
    measureStackHeights = function () {
      if (mode !== 'v2' || !desktop.matches || sidebarStack.parentElement !== main) return;
      var probe = sidebarStack.cloneNode(true);
      probe.classList.add('home-sidebar-sizing');
      probe.setAttribute('aria-hidden', 'true');
      probe.inert = true;
      probe.querySelectorAll('[id]').forEach(function (element) { element.removeAttribute('id'); });
      main.appendChild(probe);
      probe.style.setProperty('--scroll-density', '0');
      var topHeight = probe.getBoundingClientRect().height;
      probe.style.setProperty('--scroll-density', '1');
      var scrolledHeight = probe.getBoundingClientRect().height;
      probe.remove();
      main.style.setProperty('--home-top-height', topHeight + 'px');
      main.style.setProperty('--home-scrolled-height', scrolledHeight + 'px');
    };

    function setAudienceScrollReveal(open) {
      audienceScrollReveal = open;
      main.classList.toggle('audience-scroll-reveal', open);
    }

    function updateScrollDensity() {
      scrollFrame = undefined;
      if (mode !== 'v2' || !desktop.matches) {
        main.classList.remove('sidebar-scrolled');
        scrolled = false;
        setAudienceScrollReveal(false);
        return;
      }
      // One discrete density change per direction, with hysteresis so
      // tiny scroll reversals near the threshold do not toggle the layout.
      var y = window.scrollY;
      var previous = scrolled;
      // Compacting the stack can shorten the document enough to clamp
      // scrollY back to the top. Do not enter the scroll state on a page
      // that cannot still scroll past the exit threshold after compaction.
      var range = Math.max(0, document.documentElement.scrollHeight - window.innerHeight);
      // Even a very short scrollable page should reveal the audience labels
      // at its bottom. On such pages use a width-only reveal: it cannot
      // change the document height and feed back into the scroll position.
      var enter = Math.min(scrollThreshold, Math.max(1, range));
      if (!scrolled && !audienceScrollReveal && y > 0 && y >= enter) {
        var style = getComputedStyle(main);
        var target = parseFloat(style.getPropertyValue('--home-scrolled-height'));
        var articleStyle = getComputedStyle(archive);
        var articleHeight = archive.getBoundingClientRect().height +
          parseFloat(articleStyle.marginTop) + parseFloat(articleStyle.marginBottom);
        var remaining = range + Math.max(target || 0, articleHeight) - main.getBoundingClientRect().height;
        if (remaining >= Math.max(24, scrollThreshold * 0.4 + 8)) scrolled = true;
        else if (legacy) setAudienceScrollReveal(true);
      } else if (audienceScrollReveal && y <= enter * 0.4) {
        setAudienceScrollReveal(false);
      } else if (scrolled && y <= scrollThreshold * 0.4 && y < range - 1) {
        scrolled = false;
      }
      if (previous !== scrolled) {
        main.classList.toggle('sidebar-scrolled', scrolled);
        // The sidebar and footer share one CSS transition.
      }
    }

    function onScroll() {
      // Scrolling can carry the sticky panel underneath a stationary
      // pointer. Only an intentional pointer movement may reveal it again.
      setAudienceHover(false);
      if (scrollFrame === undefined) scrollFrame = requestAnimationFrame(updateScrollDensity);
    }

    positionSidebar = function () {
      var docked = desktop.matches && mode !== 'original' && sidebar;
      var stacked = docked && mode === 'v2';
      var portrait = mode === 'v2' && !desktop.matches;
      if (portrait) {
        clearTimeout(drawerTimer);
        drawerIntent = false;
        main.classList.remove('drawer-open');
        setAudienceHover(false);
      }
      main.classList.toggle('home-portrait', portrait);
      if (stacked) {
        if (sidebarStack.parentElement !== main) main.insertBefore(sidebarStack, archive);
        if (sidebar.parentElement !== sidebarStack) sidebarStack.appendChild(sidebar);
      } else {
        if (sidebar && sidebar.parentElement !== main) main.insertBefore(sidebar, archive);
        sidebarStack.remove();
      }
      if (legacy) {
        main.classList.toggle('has-audience-dock', Boolean(docked && !stacked));
        if (!portrait) closePortraitMenu();
        choices.forEach(function (choice) {
          var secondary = !['researcher', 'developer'].includes(choice.dataset.audience);
          var parent = portrait && secondary ? overflowMenu : options;
          if (choice.parentElement !== parent) parent.appendChild(choice);
        });
        if (!portrait && options.firstElementChild !== choices[0]) {
          choices.forEach(function (choice) { options.insertBefore(choice, more); });
        }
        if (stacked) {
          if (audienceWidget.parentElement !== sidebarStack) sidebarStack.appendChild(audienceWidget);
        } else if (docked || (portrait && sidebar)) {
          if (audienceWidget.parentElement !== main) main.insertBefore(audienceWidget, archive);
        } else if (audienceWidget.parentElement !== archive) {
          archive.prepend(audienceWidget);
        }
      }
      var scrollRange = document.documentElement.scrollHeight - window.innerHeight;
      scrollThreshold = Math.max(12, Math.min(48, scrollRange * 0.5));
      if (scrollRange <= 0) {
        scrolled = false;
        main.classList.remove('sidebar-scrolled');
        setAudienceScrollReveal(false);
      }
      updateScrollDensity();
    };
    window.addEventListener('scroll', onScroll, { passive: true });
    window.addEventListener('wheel', function (event) {
      if (scrolled && window.scrollY <= 1 && event.deltaY < 0) {
        scrolled = false;
        main.classList.remove('sidebar-scrolled');
      }
    }, { passive: true });
    window.addEventListener('resize', positionSidebar);
    var options = audienceWidget.querySelector('.home-audience-options');
    var choices = options.querySelectorAll('[data-audience]');
    var picker, more, overflowMenu;
    function closePortraitMenu() {
      audienceWidget.classList.remove('portrait-menu-open');
      more.setAttribute('aria-expanded', 'false');
      overflowMenu.hidden = true;
    }
    if (legacy) {
      more = document.createElement('button');
      more.type = 'button';
      more.className = 'home-audience-more';
      more.setAttribute('aria-label', 'More audience options');
      more.setAttribute('aria-expanded', 'false');
      more.innerHTML = '<i class="fas fa-fw fa-ellipsis-h" aria-hidden="true"></i>';
      more.setAttribute('aria-controls', 'home-audience-overflow');
      options.appendChild(more);
      overflowMenu = document.createElement('div');
      overflowMenu.className = 'home-audience-overflow';
      overflowMenu.id = 'home-audience-overflow';
      overflowMenu.hidden = true;
      audienceWidget.appendChild(overflowMenu);
      more.addEventListener('click', function () {
        var open = audienceWidget.classList.toggle('portrait-menu-open');
        more.setAttribute('aria-expanded', String(open));
        overflowMenu.hidden = !open;
      });
      document.addEventListener('pointerdown', function (event) {
        if (!audienceWidget.contains(event.target)) closePortraitMenu();
      });
      audienceWidget.addEventListener('keydown', function (event) {
        if (event.key === 'Escape' && audienceWidget.classList.contains('portrait-menu-open')) {
          closePortraitMenu();
          more.focus();
        }
      });
    } else {
      picker = document.createElement('select');
      picker.setAttribute('aria-labelledby', 'home-audience-heading');
      choices.forEach(function (choice) {
        picker.add(new Option(choice.textContent.trim(), choice.dataset.audience));
      });
      audienceWidget.appendChild(picker);
      picker.addEventListener('change', function () { chooseAudience(picker.value); });
    }
    var views = document.querySelectorAll('[data-audience-view]');
    var audienceKey = 'homepage-audience';
    var audienceNames = { general: 'General visitor', researcher: 'Researcher', developer: 'Developer', language: 'Language enthusiast', gamer: 'Gamer' };
    var audience = 'general';
    try {
      var savedAudience = localStorage.getItem(audienceKey);
      if (Object.prototype.hasOwnProperty.call(audienceNames, savedAudience)) audience = savedAudience;
    } catch (error) {}

    function setAudience(value) {
      audience = value;
      audienceWidget.dataset.currentAudience = value;
      if (picker) picker.value = value;
      if (more) more.setAttribute('aria-label', 'More audience options — current: ' + audienceNames[value]);
      views.forEach(function (view) { view.hidden = view.dataset.audienceView !== value; });
      choices.forEach(function (choice) { choice.setAttribute('aria-pressed', String(choice.dataset.audience === value)); });
      scheduleMeasure();
    }

    function chooseAudience(value) {
      setAudience(value);
      try { localStorage.setItem(audienceKey, audience); } catch (error) {}
    }
    choices.forEach(function (choice) {
      choice.addEventListener('click', function () {
        chooseAudience(choice.dataset.audience);
        if (audienceWidget.classList.contains('portrait-menu-open')) {
          closePortraitMenu();
          if (!choice.getClientRects().length) more.focus();
        }
      });
    });
    // The widget lives in the homepage layout independently of drawer hover.
    setAudience(audience);
    audienceWidget.hidden = false;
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
