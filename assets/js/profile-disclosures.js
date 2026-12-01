// Native details remain usable without JavaScript and on touch/keyboard.
document.querySelectorAll('details[data-hover-disclosure]').forEach((details) => {
  const summary = details.querySelector('summary');
  let preview = false;
  let mouseInside = false;
  const closePreview = () => {
    if (preview && !mouseInside && !details.contains(document.activeElement)) {
      details.open = false;
      preview = false;
    }
  };
  details.addEventListener('pointerenter', (event) => {
    if (event.pointerType !== 'mouse') return;
    mouseInside = true;
    if (!details.open) {
      preview = true;
      details.open = true;
    }
  });
  details.addEventListener('pointerleave', (event) => {
    if (event.pointerType !== 'mouse') return;
    mouseInside = false;
    closePreview();
  });
  summary.addEventListener('click', (event) => {
    if (preview && details.open) {
      event.preventDefault();
      preview = false; // Pin the hover preview open; next click collapses it.
    }
  });
  details.addEventListener('focusout', () => queueMicrotask(closePreview));
  details.addEventListener('keydown', (event) => {
    if (event.key === 'Escape' && details.open) {
      details.open = false;
      preview = false;
      summary.focus();
      event.preventDefault();
    }
  });
});
