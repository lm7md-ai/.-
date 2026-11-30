/* Theme, reading size, motion preference and the shared motion runtime.
   Loaded synchronously in <head> so the first paint already has the right
   theme; never blocks data fetching. */
(() => {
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
      control.textContent = dark ? 'المظهر الفاتح' : 'المظهر الداكن';
      control.setAttribute('aria-label', 'التبديل إلى ' + control.textContent);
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
  function reveal(elements, direction = 1) {
    for (const [index, element] of Array.from(elements || []).slice(0, 8).entries()) {
      animate(element, [
        { opacity: 0, transform: `translateY(${direction * 14}px)` },
        { opacity: 1, transform: 'translateY(0)' }
      ], { duration: 380, delay: Math.min(index, 7) * 42, easing: 'cubic-bezier(0.22,1,0.36,1)', fill: 'backwards' });
    }
  }

  function countUp(element, value) {
    if (!element) return;
    const target = Number(String(value).replace(/[^\d.-]/g, ''));
    const previous = element.dataset.countValue;
    element.textContent = value;
    if (!Number.isFinite(target) || !allowed() || previous === String(value)) { element.dataset.countValue = String(value); return; }
    element.dataset.countValue = String(value);
    const decimals = (String(value).split('.')[1] || '').length;
    const suffix = String(value).replace(/^[\d.,\s-]+/, '');
    const formatter = new Intl.NumberFormat('ar-SA', { maximumFractionDigits: decimals, minimumFractionDigits: decimals });
    const started = performance.now();
    const tick = now => {
      const progress = Math.min(1, (now - started) / 620);
      const eased = 1 - Math.pow(1 - progress, 3);
      element.textContent = (progress < 1 ? formatter.format(target * eased) : formatter.format(target)) + suffix;
      if (progress < 1 && element.isConnected) requestAnimationFrame(tick);
    };
    requestAnimationFrame(tick);
  }

  window.NabdMotion = {
    animate,
    reveal,
    countUp,
    notice(message, type = 'info', timeout = 3400) {
      const announcement = document.getElementById('announcement');
      if (announcement) announcement.textContent = message;
      document.querySelector('.motion-notice')?.remove();
      const notice = document.createElement('div');
      notice.className = 'motion-notice';
      notice.dataset.tone = type;
      notice.setAttribute('role', 'presentation');
      const icon = document.createElement('span');
      icon.className = 'motion-notice-icon';
      icon.setAttribute('aria-hidden', 'true');
      icon.textContent = type === 'success' ? '✓' : '◆';
      const text = document.createElement('span');
      text.textContent = message;
      notice.append(icon, text);
      (document.querySelector('dialog[open]') || document.body).append(notice);
      setTimeout(() => notice.remove(), timeout);
      return notice;
    },
    copied(element) {
      if (!element) return;
      const label = element.dataset.copiedLabel || element.textContent;
      element.dataset.copiedLabel = label;
      element.textContent = '✓ تم النسخ';
      animate(element, [{ transform: 'scale(.96)' }, { transform: 'scale(1.05)', offset: .5 }, { transform: 'scale(1)' }], { duration: 320, easing: 'cubic-bezier(0.34,1.56,0.64,1)' });
      setTimeout(() => { if (element.isConnected) element.textContent = label; }, 1800);
    }
  };

  apply(current());
  applySize(readingSize);
  applyMotion(motionMode);

  function toggleTheme(event) {
    const next = current() === 'dark' ? 'light' : 'dark';
    selected = next;
    try { localStorage.setItem(storageKey, next); } catch { }
    const control = document.getElementById('theme');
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
  window.addEventListener('storage', event => {
    if (event.key === sizeKey) applySize(event.newValue);
    if (event.key === motionKey) applyMotion(event.newValue);
    if (event.key === storageKey) { selected = event.newValue; apply(current()); }
  });
})();
