(() => {
  const storageKey = 'nabdh-theme';
  const sizeKey = 'nabdh-reading-size';
  const preference = matchMedia('(prefers-color-scheme: dark)');
  let selected;
  let readingSize='standard';
  try {
    readingSize = localStorage.getItem(sizeKey)==='large'?'large':'standard';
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
  function applySize(value){
    readingSize=value==='large'?'large':'standard';
    document.documentElement.dataset.readingSize=readingSize;
    const control=document.getElementById('reading-size');
    if(control)control.value=readingSize;
  }
  apply(current());
  applySize(readingSize);
  document.addEventListener('DOMContentLoaded', () => {
    apply(current());
    applySize(readingSize);
    const dialog=document.getElementById('preferences-dialog');
    document.getElementById('reading-settings')?.addEventListener('click',()=>dialog.showModal());
    dialog?.querySelector('[data-close-preferences]')?.addEventListener('click',()=>dialog.close());
    document.getElementById('reading-size')?.addEventListener('change',event=>{
      applySize(event.target.value);
      try { localStorage.setItem(sizeKey,readingSize); } catch {}
    });
    document.getElementById('theme')?.addEventListener('click', () => {
      selected = current() === 'dark' ? 'light' : 'dark';
      try { localStorage.setItem(storageKey, selected); } catch {}
      apply(selected);
    });
  });
  preference.addEventListener('change', () => { if (!selected) apply(current()); });
  window.addEventListener('storage', event => {
    if(event.key===sizeKey)applySize(event.newValue);
    if (event.key === storageKey) { selected = event.newValue; apply(current()); }
  });
})();
