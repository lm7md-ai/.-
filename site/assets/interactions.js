(() => {
  'use strict';
  const motion=window.NabdMotion;
  if(!motion)return;
  const root=document.documentElement;
  const enabled=()=>root.dataset.motion!=='off';
  const cards='#feedGrid [data-motion-card], #cards [data-motion-card]';
  const pendingCards=new Map();
  const cardGroups=new WeakMap();
  const copiedButtons=new WeakMap();
  let notice;

  const cardObserver='IntersectionObserver' in window?new IntersectionObserver(entries=>{
    const visible=[];
    for(const {target,isIntersecting} of entries){
      if(!isIntersecting)continue;
      const group=pendingCards.get(target);
      pendingCards.delete(target);
      cardObserver.unobserve(target);
      if(!group||!target.isConnected)continue;
      group.seen.add(target.dataset.motionCard);
      visible.push(target);
    }
    for(let start=0;start<visible.length;start+=6)motion.reveal(visible.slice(start,start+6));
  },{threshold:.12}):null;

  motion.watchCards=(container,view)=>{
    if(!container)return;
    const previous=cardGroups.get(container);
    const group=previous?.view===view?previous:{view,seen:new Set()};
    cardGroups.set(container,group);
    for(const [element] of pendingCards){
      if(element.isConnected)continue;
      cardObserver.unobserve(element);
      pendingCards.delete(element);
    }
    const fresh=[...container.children].filter(element=>element.dataset.motionCard&&!group.seen.has(element.dataset.motionCard));
    if(!cardObserver){
      motion.reveal(fresh);
      fresh.forEach(element=>group.seen.add(element.dataset.motionCard));
      return;
    }
    for(const element of fresh){
      pendingCards.set(element,group);
      cardObserver.observe(element);
    }
  };

  motion.counter=(element,value)=>{
    if(!element||element.textContent===value)return;
    element.textContent=value;
    motion.animate(element,[{opacity:.35,translate:'0 8px',scale:'.86'},{opacity:1,translate:'0 -2px',scale:'1.14',offset:.68},{opacity:1,translate:'0 0',scale:'1'}],{
      duration:380,easing:'cubic-bezier(.18,.74,.22,1)'
    });
  };

  motion.confirm=element=>{
    if(!element?.isConnected||!enabled())return;
    element.classList.add('motion-feedback');
    element.querySelector('.motion-burst')?.remove();
    const burst=document.createElement('span');
    burst.className='motion-burst';
    burst.setAttribute('aria-hidden','true');
    for(let index=0;index<6;index++)burst.append(document.createElement('i'));
    element.append(burst);
    motion.animate(element,[{scale:'.96'},{scale:'1.095',offset:.46},{scale:'1'}],{
      duration:390,easing:'cubic-bezier(.16,.75,.26,1)'
    });
    setTimeout(()=>burst.remove(),530);
  };

  motion.copied=element=>{
    if(!element?.isConnected)return;
    const previous=copiedButtons.get(element);
    const label=previous?.label??element.textContent;
    clearTimeout(previous?.timer);
    element.textContent='✓ تم النسخ';
    motion.confirm(element);
    const timer=setTimeout(()=>{
      element.textContent=label;
      copiedButtons.delete(element);
    },1700);
    copiedButtons.set(element,{label,timer});
  };

  motion.notice=(message,type='info')=>{
    const announcement=document.getElementById('announcement');
    if(announcement)announcement.textContent=message;
    notice?.remove();
    notice=document.createElement('div');
    notice.className='motion-notice';
    notice.dataset.tone=type;
    notice.setAttribute('aria-hidden','true');
    const icon=document.createElement('span');
    icon.className='motion-notice-icon';
    icon.textContent=type==='success'?'✓':'◆';
    notice.append(icon,document.createTextNode(message));
    (document.querySelector('dialog[open]')||document.body).append(notice);
    const current=notice;
    setTimeout(()=>{current.dataset.closing='';},3150);
    setTimeout(()=>current.remove(),3450);
  };

  function setupAmbient(){
    const progress=document.createElement('div');
    progress.className='motion-progress';
    progress.setAttribute('aria-hidden','true');
    document.body.append(progress);
    let frame=0;
    const schedule=()=>{
      if(frame)return;
      frame=requestAnimationFrame(()=>{
        frame=0;
        if(!enabled())return;
        const distance=root.scrollHeight-innerHeight;
        const fraction=distance>0?Math.max(0,Math.min(1,scrollY/distance)):0;
        progress.style.transform=`scaleX(${fraction})`;
      });
    };
    window.addEventListener('scroll',schedule,{passive:true});
    window.addEventListener('resize',schedule);
    schedule();
    document.addEventListener('visibilitychange',()=>root.toggleAttribute('data-page-hidden',document.hidden));
    if('IntersectionObserver' in window){
      const observer=new IntersectionObserver(entries=>{
        for(const entry of entries)entry.target.toggleAttribute('data-signal-visible',entry.isIntersecting);
      },{threshold:.07});
      document.querySelectorAll('#edition, .intro').forEach(section=>observer.observe(section));
    }
  }

  function setupPointerGlow(){
    if(!matchMedia('(hover: hover) and (pointer: fine)').matches)return;
    const surfaces=`${cards}, .edition-lead-wrap, .edition-opportunity, .edition-digest, .prep-grid .box, .charts .box, .search-result`;
    let active, sample, frame=0;
    document.addEventListener('pointermove',event=>{
      if(event.pointerType!=='mouse'||!enabled())return;
      const surface=event.target.closest(surfaces);
      if(surface!==active){
        active?.removeAttribute('data-glowing');
        active=surface;
      }
      if(!active)return;
      sample=[event.clientX,event.clientY];
      if(frame)return;
      frame=requestAnimationFrame(()=>{
        frame=0;
        if(!active?.isConnected||!enabled())return;
        const rect=active.getBoundingClientRect();
        active.style.setProperty('--spot-x',`${sample[0]-rect.left}px`);
        active.style.setProperty('--spot-y',`${sample[1]-rect.top}px`);
        active.setAttribute('data-glowing','');
      });
    },{passive:true});
    root.addEventListener('pointerleave',()=>{
      active?.removeAttribute('data-glowing');
      active=null;
    });
  }

  function setupSwipe(){
    let gesture=null, openCard=null, suppressedCard=null, suppressUntil=0;
    function close(restoreFocus=false){
      if(restoreFocus&&openCard?.querySelector('.swipe-actions')?.contains(document.activeElement)){
        openCard.querySelector('[data-open]')?.focus({preventScroll:true});
      }
      openCard?.removeAttribute('data-swipe-open');
      openCard?.querySelector('.swipe-actions')?.remove();
      openCard=null;
    }
    function open(card){
      if(openCard===card)return;
      close();
      const originalOpen=card.querySelector('[data-open]');
      const originalSave=card.querySelector('[data-save]');
      if(!originalOpen||!originalSave)return;
      const actions=document.createElement('div');
      actions.className='swipe-actions';
      actions.setAttribute('role','group');
      actions.setAttribute('aria-label','إجراءات البطاقة');
      const isSaved=originalSave.getAttribute('aria-pressed')==='true';
      for(const [label,original] of [['التفاصيل',originalOpen],[isSaved?'إزالة الحفظ':'حفظ',originalSave]]){
        const button=document.createElement('button');
        button.type='button';
        button.textContent=label;
        const activate=()=>{
          if(openCard!==card)return;
          suppressedCard=card;
          suppressUntil=performance.now()+340;
          close();
          original.focus({preventScroll:true});
          original.click();
        };
        button.addEventListener('click',activate);
        let start;
        button.addEventListener('pointerdown',event=>{
          if(event.pointerType==='touch')start={id:event.pointerId,x:event.clientX,y:event.clientY};
        });
        button.addEventListener('pointerup',event=>{
          if(start?.id!==event.pointerId)return;
          const distance=Math.hypot(event.clientX-start.x,event.clientY-start.y);
          start=null;
          if(distance<14)activate();
        });
        button.addEventListener('pointercancel',()=>{start=null;});
        actions.append(button);
      }
      card.append(actions);
      card.setAttribute('data-swipe-open','');
      openCard=card;
    }
    document.addEventListener('pointerdown',event=>{
      const card=event.target.closest(cards);
      if(openCard&&card!==openCard)close();
      if(event.pointerType!=='touch'||!event.isPrimary||!card||event.target.closest('button,a,input,select'))return;
      gesture={card,id:event.pointerId,x:event.clientX,y:event.clientY,distance:0,dragging:false};
    },{passive:true});
    document.addEventListener('pointermove',event=>{
      if(gesture?.id!==event.pointerId)return;
      const {card,x,y}=gesture;
      const distance=event.clientX-x;
      const vertical=Math.abs(event.clientY-y);
      if(!gesture.dragging){
        if(vertical>12&&vertical>Math.abs(distance)){gesture=null;return;}
        if(Math.abs(distance)<12||Math.abs(distance)<vertical*1.35)return;
        if(distance<0&&openCard!==card){gesture=null;return;}
        gesture.dragging=true;
        try{card.setPointerCapture(event.pointerId);}catch{}
      }
      gesture.distance=distance;
      if(enabled()){
        card.setAttribute('data-swipe-drag','');
        card.style.setProperty('--swipe-offset',`${Math.max(0,Math.min(distance*.25,26))}px`);
      }
    },{passive:true});
    function finish(event){
      if(gesture?.id!==event.pointerId)return;
      const {card,dragging,distance}=gesture;
      gesture=null;
      card.removeAttribute('data-swipe-drag');
      card.style.removeProperty('--swipe-offset');
      if(event.type==='pointercancel'||!dragging)return;
      if(distance>=43)open(card);
      if(distance<=-35&&openCard===card)close();
      suppressedCard=card;
      suppressUntil=performance.now()+340;
    }
    document.addEventListener('pointerup',finish,{passive:true});
    document.addEventListener('pointercancel',finish,{passive:true});
    document.addEventListener('click',event=>{
      if(event.target.closest('.swipe-actions'))return;
      if(event.detail&&event.target.closest(cards)===suppressedCard&&performance.now()<suppressUntil){
        event.preventDefault();event.stopImmediatePropagation();
      }
    },true);
    document.addEventListener('keydown',event=>{if(event.key==='Escape')close(true);});
  }

  document.addEventListener('DOMContentLoaded',()=>{
    setupAmbient();
    setupPointerGlow();
    setupSwipe();
  });
})();
