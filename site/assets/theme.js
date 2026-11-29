(() => {
  const storageKey = 'nabdh-theme';
  const sizeKey = 'nabdh-reading-size';
  const motionKey = 'nabdh-motion';
  const preference = matchMedia('(prefers-color-scheme: dark)');
  const reducedMotion = matchMedia('(prefers-reduced-motion: reduce)');
  const running = new Map();
  let selected;
  let readingSize='standard';
  let motionMode='system';
  try {
    readingSize = localStorage.getItem(sizeKey)==='large'?'large':'standard';
    motionMode = localStorage.getItem(motionKey)==='off'?'off':'system';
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
  function applyMotion(value){
    motionMode=value==='off'?'off':'system';
    const disabled=motionMode==='off'||reducedMotion.matches;
    document.documentElement.dataset.motion=disabled?'off':'on';
    const control=document.getElementById('motion-mode');
    if(control)control.value=motionMode;
    if(disabled){
      for(const animation of running.values())animation.cancel();
      running.clear();
    }
  }
  function animate(element,frames,options){
    if(document.documentElement.dataset.motion==='off'||!element?.animate||!element.isConnected)return;
    running.get(element)?.cancel();
    const animation=element.animate(frames,options);
    running.set(element,animation);
    const release=()=>{if(running.get(element)===animation)running.delete(element);};
    animation.addEventListener('finish',release,{once:true});
    animation.addEventListener('cancel',release,{once:true});
    return animation;
  }
  window.NabdMotion={
    animate,
    reveal(elements, direction=1){
      for(const [index,element] of Array.from(elements).slice(0,6).entries()){
        animate(element,[
          {opacity:.38,transform:`translate(${direction*16}px, 11px) scale(.985)`},
          {opacity:1,transform:'translate(0, -1px) scale(1.004)',offset:.76},
          {opacity:1,transform:'translate(0, 0) scale(1)'}
        ],{duration:410,delay:index*40,easing:'cubic-bezier(.2,.72,.25,1)',fill:'backwards'});
      }
    }
  };
  apply(current());
  applySize(readingSize);
  applyMotion(motionMode);
  document.addEventListener('DOMContentLoaded', () => {
    apply(current());
    applySize(readingSize);
    applyMotion(motionMode);
    const dialog=document.getElementById('preferences-dialog');
    document.getElementById('reading-settings')?.addEventListener('click',()=>dialog.showModal());
    dialog?.querySelector('[data-close-preferences]')?.addEventListener('click',()=>dialog.close());
    document.getElementById('reading-size')?.addEventListener('change',event=>{
      applySize(event.target.value);
      try { localStorage.setItem(sizeKey,readingSize); } catch {}
    });
    document.getElementById('motion-mode')?.addEventListener('change',event=>{
      applyMotion(event.target.value);
      try { localStorage.setItem(motionKey,motionMode); } catch {}
    });
    document.getElementById('theme')?.addEventListener('click', () => {
      selected = current() === 'dark' ? 'light' : 'dark';
      try { localStorage.setItem(storageKey, selected); } catch {}
      apply(selected);
    });
    if('IntersectionObserver' in window){
      const observer=new IntersectionObserver(entries=>{
        const visible=entries.filter(entry=>entry.isIntersecting).map(entry=>entry.target);
        for(const element of visible)observer.unobserve(element);
        window.NabdMotion.reveal(visible);
      },{threshold:.16});
      document.querySelectorAll('[data-reveal-on-scroll]').forEach(element=>observer.observe(element));
    }
  });
  preference.addEventListener('change', () => { if (!selected) apply(current()); });
  reducedMotion.addEventListener('change',()=>applyMotion(motionMode));
  window.addEventListener('storage', event => {
    if(event.key===sizeKey)applySize(event.newValue);
    if(event.key===motionKey)applyMotion(event.newValue);
    if (event.key === storageKey) { selected = event.newValue; apply(current()); }
  });
})();
