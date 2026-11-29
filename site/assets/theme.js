(() => {
  const storageKey = 'nabdh-theme';
  const preference = matchMedia('(prefers-color-scheme: dark)');
  let selected;
  try {
    selected = localStorage.getItem(storageKey) ||
      (localStorage.getItem('nabdh-design') === 'classic' ? 'dark' : null);
  } catch {}
  function apply(theme) {
    const dark = theme === 'dark';
    document.documentElement.dataset.theme = dark ? 'dark' : 'light';
    const control = document.getElementById('theme');
    if (control) {
      control.textContent = dark ? 'المظهر الفاتح' : 'المظهر الداكن';
      control.setAttribute('aria-label', 'التبديل إلى ' + control.textContent);
    }
  }
  function current() {
    return selected || (preference.matches ? 'dark' : 'light');
  }
  apply(current());
  document.addEventListener('DOMContentLoaded', () => {
    apply(current());
    document.getElementById('theme')?.addEventListener('click', () => {
      selected = current() === 'dark' ? 'light' : 'dark';
      try { localStorage.setItem(storageKey, selected); } catch {}
      apply(selected);
    });
  });
  preference.addEventListener('change', () => { if (!selected) apply(current()); });
  window.addEventListener('storage', event => {
    if (event.key === storageKey) { selected = event.newValue; apply(current()); }
  });
})();
