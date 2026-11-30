/* Theme, reading size, motion preference and the shared motion runtime.
   Loaded synchronously in <head> so the first paint already has the right
   theme; never blocks data fetching. */
(() => {
  // Migrate the old opportunity-only favorites exactly once, preserving both
  // kinds of saves in the shared store. Remove the old key only after writing.
  try {
    const legacy = JSON.parse(localStorage.getItem('nabd-op-saved') || 'null');
    if (Array.isArray(legacy)) {
      const existing = JSON.parse(localStorage.getItem('nabdh-saved') || '[]');
      const merged = [...new Set([...(Array.isArray(existing) ? existing : []),
        ...legacy.filter(id => typeof id === 'string').map(id => 'op:' + id)])].slice(0, 700);
      localStorage.setItem('nabdh-saved', JSON.stringify(merged));
      localStorage.removeItem('nabd-op-saved');
    }
  } catch { /* storage can be unavailable */ }
  const storageKey = 'nabdh-theme';
  const sizeKey = 'nabdh-reading-size';
  const motionKey = 'nabdh-motion';
  const reducedMotion = matchMedia('(prefers-reduced-motion: reduce)');
  const running = new Map();
  let selected;
  let readingSize = 'standard';
  let motionMode = 'system';
  try {
    readingSize = localStorage.getItem(sizeKey) === 'large' ? 'large' : 'standard';
    motionMode = localStorage.getItem(motionKey) === 'off' ? 'off' : 'system';
    selected = localStorage.getItem(storageKey) || null;
  } catch { }
  const allowed = () => document.documentElement.dataset.motion !== 'off' && !reducedMotion.matches;

  function apply(theme) {
    const dark = theme === 'dark';
    document.documentElement.dataset.theme = dark ? 'dark' : 'light';
    const control = document.getElementById('theme');
    if (control) {
      /* Only the label span is rewritten: the button also carries the Sun/Moon
         glyph, and setting textContent on the button would delete it. */
      const label = dark ? 'المظهر الفاتح' : 'المظهر الداكن';
      const slot = control.querySelector('.theme-label');
      if (slot) slot.textContent = label;
      else control.textContent = label;
      control.setAttribute('aria-label', 'التبديل إلى ' + label);
    }
  }
  function current() { return selected === 'dark' ? 'dark' : 'light'; }
  function applySize(value) {
    readingSize = value === 'large' ? 'large' : 'standard';
    document.documentElement.dataset.readingSize = readingSize;
    const control = document.getElementById('reading-size');
    if (control) control.value = readingSize;
  }
  function applyMotion(value) {
    motionMode = value === 'off' ? 'off' : 'system';
    const disabled = motionMode === 'off' || reducedMotion.matches;
    document.documentElement.dataset.motion = disabled ? 'off' : 'on';
    const control = document.getElementById('motion-mode');
    if (control) control.value = motionMode;
    if (disabled) {
      for (const animation of running.values()) animation.cancel();
      running.clear();
    }
  }

  function animate(element, frames, options) {
    if (!allowed() || !element?.animate || !element.isConnected) return null;
    running.get(element)?.cancel();
    const animation = element.animate(frames, options);
    running.set(element, animation);
    const release = () => { if (running.get(element) === animation) running.delete(element); };
    animation.addEventListener('finish', release, { once: true });
    animation.addEventListener('cancel', release, { once: true });
    return animation;
  }

  /* GPU-only entrance: translate + opacity, capped so lists never feel slow. */
  /* 220ms with a 25ms stagger capped at five cards. A longer entrance or a
     wider stagger left the lower cards visibly dim while the reader had already
     scrolled past them. */
  function reveal(elements, direction = 1) {
    for (const [index, element] of Array.from(elements || []).slice(0, 8).entries()) {
      animate(element, [
        { opacity: 0, transform: `translateY(${direction * 14}px)` },
        { opacity: 1, transform: 'translateY(0)' }
      ], { duration: 220, delay: Math.min(index, 4) * 25, easing: 'cubic-bezier(0.22,1,0.36,1)', fill: 'backwards' });
    }
  }

  /* Arabic-Indic digits are digits too. The earlier regex only matched ASCII,
     so the value itself was read as the "suffix" and every frame wrote the
     running total in front of it — ٨ became ٠٨ and ٠ became ٠٠. */
  const ARABIC_DIGITS = '٠١٢٣٤٥٦٧٨٩';
  const toLatin = text => String(text).replace(/[\u0660-\u0669]/g, d => String(ARABIC_DIGITS.indexOf(d)));
  const toArabic = text => String(text).replace(/[0-9]/g, d => ARABIC_DIGITS[+d]);
  const NUMERIC = /^-?[\d.]+$/;

  function countUp(element, value) {
    if (!element) return;
    const raw = String(value);
    const latin = toLatin(raw);
    /* Only clean, fully numeric values are worth animating. Anything else
       (an em dash placeholder, a value with units) is written once and left
       alone — rewriting it mid-flight is what produced the corrupt twos. */
    const target = NUMERIC.test(latin) ? Number(latin) : NaN;
    const previous = element.dataset.countValue;
    if (previous === raw) return;
    element.dataset.countValue = raw;
    const restore = () => { element.textContent = raw; };
    if (!Number.isFinite(target) || !allowed()) { restore(); return; }
    if (previous === undefined) { restore(); return; }
    const decimals = (latin.split('.')[1] || '').length;
    const formatter = new Intl.NumberFormat('ar-SA', { maximumFractionDigits: decimals, minimumFractionDigits: decimals });
    const render = n => toArabic(formatter.format(n));
    const started = performance.now();
    const tick = now => {
      const progress = Math.min(1, (now - started) / 560);
      const eased = 1 - Math.pow(1 - progress, 3);
      /* The final frame writes the authoritative string, never a re-format of
         the target, so a zero-pad or a rounding drift can never survive. */
      element.textContent = progress < 1 ? render(target * eased) : raw;
      if (progress < 1 && element.isConnected) requestAnimationFrame(tick);
    };
    requestAnimationFrame(tick);
  }

  /* A counter that is meaningless at zero is hidden, not printed as «٠». */
  function setCounter(element, value) {
    if (!element) return;
    const shown = String(value ?? '').trim();
    const zero = /^[٠0]$/.test(shown);
    if (zero) {
      element.hidden = true;
      element.textContent = '';
      element.dataset.countValue = '';
      return;
    }
    element.hidden = false;
    countUp(element, shown);
  }

  window.NabdMotion = {
    animate,
    reveal,
    countUp,
    setCounter,
    notice(message, type = 'info', timeout = 3400) {
      const announcement = document.getElementById('announcement');
      if (announcement) announcement.textContent = message;
      document.querySelector('.motion-notice')?.remove();
      const notice = document.createElement('div');
      notice.className = 'motion-notice';
      notice.dataset.tone = type;
      notice.setAttribute('role', 'presentation');
      /* A drawn mark, not a ✓/◆ glyph: the icons come from the shared local set
         so the toast matches the rest of the interface in both themes. */
      const icon = document.createElement('span');
      icon.className = `motion-notice-icon nabd-icon nabd-icon--${type === 'success' ? 'check' : 'dot'}`;
      icon.setAttribute('aria-hidden', 'true');
      const text = document.createElement('span');
      text.textContent = message;
      notice.append(icon, text);
      /* Mount on <body> and promote with the popover API where it exists. That
         puts the toast in the top layer above the Reading Sheet and above any
         <dialog>, so it is never clipped by a panel's overflow and never loses
         a stacking-context fight. The z-index above is the fallback. */
      document.body.append(notice);
      if (typeof notice.showPopover === 'function') {
        try { notice.setAttribute('popover', 'manual'); notice.showPopover(); } catch { /* older engine */ }
      }
      setTimeout(() => notice.remove(), timeout);
      return notice;
    },
    /* Swap the label to a confirmed state and put it back after 2s. The original
       label is read once and remembered, so a second activation inside the
       window cannot capture "✓ تم النسخ" as the label to restore. */
    copied(element) {
      if (!element) return;
      if (!element.dataset.copiedLabel) element.dataset.copiedLabel = element.textContent.trim();
      const label = element.dataset.copiedLabel;
      element.textContent = '✓ تم النسخ';
      animate(element, [{ transform: 'scale(.96)' }, { transform: 'scale(1.05)', offset: .5 }, { transform: 'scale(1)' }], { duration: 320, easing: 'cubic-bezier(0.34,1.56,0.64,1)' });
      window.NabdMotion?.ringBurst?.(element);
      window.NabdMotion?.sparks?.(element);
      clearTimeout(element._copiedTimer);
      element._copiedTimer = setTimeout(() => { if (element.isConnected) element.textContent = label; }, 2000);
    }
  };

  apply(current());
  applySize(readingSize);
  applyMotion(motionMode);

  /* Bind to the button itself, never to a child: the label text and the glyph
     are decoration, so a click anywhere on the control is one and the same
     gesture. Without this an inner span could swallow the first click. */
  function toggleTheme(event) {
    const next = current() === 'dark' ? 'light' : 'dark';
    selected = next;
    try { localStorage.setItem(storageKey, next); } catch { }
    const control = event?.currentTarget || document.getElementById('theme');
    /* Keep the pressed state truthful for assistive tech and for the sheet. */
    if (control?.setAttribute) control.setAttribute('aria-pressed', String(next === 'dark'));
    const applyNow = () => { apply(next); };
    if (!document.startViewTransition || !allowed() || !event) { applyNow(); return; }
    const rect = control?.getBoundingClientRect();
    const x = rect ? rect.left + rect.width / 2 : innerWidth - 60;
    const y = rect ? rect.top + rect.height / 2 : 40;
    document.documentElement.style.setProperty('--theme-origin-x', `${x}px`);
    document.documentElement.style.setProperty('--theme-origin-y', `${y}px`);
    document.startViewTransition(applyNow);
  }

  function setupRevealObserver() {
    const observer = 'IntersectionObserver' in window ? new IntersectionObserver(entries => {
      for (const entry of entries) {
        if (!entry.isIntersecting) continue;
        entry.target.dataset.reveal = 'in';
        observer.unobserve(entry.target);
      }
    }, { threshold: .1, rootMargin: '0px 0px -4% 0px' }) : null;
    const watch = root => {
      const targets = [...(root || document).querySelectorAll('[data-reveal-on-scroll]:not([data-reveal])')];
      if (!observer) { targets.forEach(t => t.dataset.reveal = 'in'); return; }
      for (const target of targets) { target.dataset.reveal = ''; observer.observe(target); }
    };
    window.NabdMotion.watchReveal = watch;
    watch();
  }

  function setupIntro() {
    const intro = document.getElementById('nabd-intro');
    if (!intro) return;
    let seen = false;
    try { seen = sessionStorage.getItem('nabdh_intro_seen') === '1'; } catch { }
    const remove = () => {
      intro.dataset.lifting = '';
      try { sessionStorage.setItem('nabdh_intro_seen', '1'); } catch { }
      setTimeout(() => intro.remove(), 260);
    };
    if (seen || !allowed()) { intro.remove(); return; }
    setTimeout(remove, 520);
    document.addEventListener('click', remove, { once: true });
  }

  document.addEventListener('DOMContentLoaded', () => {
    apply(current());
    applySize(readingSize);
    applyMotion(motionMode);
    setupIntro();
    setupRevealObserver();
    const dialog = document.getElementById('preferences-dialog');
    document.getElementById('reading-settings')?.addEventListener('click', () => dialog?.showModal?.());
    dialog?.querySelector('[data-close-preferences]')?.addEventListener('click', () => dialog.close());
    document.getElementById('reading-size')?.addEventListener('change', event => {
      applySize(event.target.value);
      try { localStorage.setItem(sizeKey, readingSize); } catch { }
    });
    document.getElementById('motion-mode')?.addEventListener('change', event => {
      applyMotion(event.target.value);
      try { localStorage.setItem(motionKey, motionMode); } catch { }
    });
    document.getElementById('theme')?.addEventListener('click', toggleTheme);
  });
  reducedMotion.addEventListener('change', () => applyMotion(motionMode));
  /* Publish the masthead's measured height as a token. It is taller when the
     nav wraps on a narrow screen and shorter once the sticky bar compresses on
     scroll, so a hard-coded offset would clip headings at some widths only. */
  const syncMastheadHeight = () => {
    const mast = document.querySelector('.masthead');
    if (!mast) return;
    const h = mast.getBoundingClientRect().height;
    if (h > 0) document.documentElement.style.setProperty('--masthead-h', `${h.toFixed(1)}px`);
  };
  syncMastheadHeight();
  if ('ResizeObserver' in window) {
    const mast = document.querySelector('.masthead');
    if (mast) new ResizeObserver(syncMastheadHeight).observe(mast);
  }
  window.addEventListener('resize', syncMastheadHeight, { passive: true });

  window.addEventListener('storage', event => {
    if (event.key === sizeKey) applySize(event.newValue);
    if (event.key === motionKey) applyMotion(event.newValue);
    if (event.key === storageKey) { selected = event.newValue; apply(current()); }
  });
})();
