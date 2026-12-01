/* Personal writing stays on this device. No network requests or external libraries. */
(() => {
  'use strict';
  const NOTE_KEY='nabdh-notes-v1', IDEA_KEY='nabdh-30-ideas-v1';
  const escape=value=>String(value??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  const read=key=>{try { const value=JSON.parse(localStorage.getItem(key)||'{}'); return value&&typeof value==='object'&&!Array.isArray(value)?value:{}; } catch { return {}; }};
  const write=(key,value)=>{try {localStorage.setItem(key,JSON.stringify(value));return true;} catch {window.NabdMotion?.notice?.('تعذّر حفظ البيانات على هذا الجهاز','error');return false;}};
  const date=value=>{try{return new Intl.DateTimeFormat('ar-SA',{dateStyle:'medium',timeStyle:'short'}).format(new Date(value));}catch{return '';}};
  const pen='<svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true" focusable="false"><path d="M4 20l4-.8L19 8.2a2.1 2.1 0 0 0-3-3L5 16.2 4 20Zm10.8-13.6 3 3" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/></svg>';
  const notes=()=>read(NOTE_KEY), ideas=()=>read(IDEA_KEY);
  const personal={has:id=>!!notes()[id]?.text?.trim(), markup(item,reader=false){
    const record=notes()[item.id]||{};
    return `<section class="personal-note" data-note-id="${escape(item.id)}" data-note-title="${escape(item.title)}" data-note-section="${escape(item.library?'library':item.kind)}"><button type="button" class="note-trigger" aria-expanded="${reader}" data-note-toggle>${pen}<span>ملاحظاتي</span><span class="note-dot" ${record.text?.trim()?'':'hidden'} aria-label="ملاحظة محفوظة">●</span></button><div class="note-drawer" ${reader?'data-note-expanded':''}><div class="note-drawer-inner"><label>${reader?'ملاحظاتي وأفكاري':'ملاحظتي'}<textarea dir="rtl" placeholder="اكتب ملاحظاتك وأفكارك حول ${item.kind==='news'?'هذا الخبر':item.kind==='idea'?'هذه الفكرة':'هذا المشروع'}...">${escape(record.text||'')}</textarea></label><p class="note-updated">${record.updatedAt?'آخر تعديل: '+escape(date(record.updatedAt)):''}</p><div class="personal-actions"><button type="button" data-note-save>حفظ</button><button type="button" data-note-delete>حذف</button></div></div></div></section>`;
  }};
  window.NabdPersonal=personal;
  const timers=new Map();
  function saveNote(box, remove=false, notify=false){
    const id=box.dataset.noteId, all=notes(), text=remove?'':box.querySelector('textarea').value;
    if(text.trim()) all[id]={text,updatedAt:new Date().toISOString(),title:box.dataset.noteTitle,section:box.dataset.noteSection}; else delete all[id];
    if(!write(NOTE_KEY,all))return;
    if(remove)box.querySelector('textarea').value='';
    updateNotes(id,box);
    window.dispatchEvent(new CustomEvent('nabdh:notes-change',{detail:{id}}));
    if(notify) window.NabdMotion?.notice?.(remove?'تم حذف ملاحظتك':'تم حفظ ملاحظتك','success');
  }
  function updateNotes(id,source){
    const record=notes()[id];
    for(const box of document.querySelectorAll('.personal-note')) {
      if(id&&box.dataset.noteId!==id)continue;
      const item=id?record:notes()[box.dataset.noteId];
      box.querySelector('.note-dot').hidden=!item?.text?.trim();
      box.querySelector('.note-updated').textContent=item?.updatedAt?'آخر تعديل: '+date(item.updatedAt):'';
      const textarea=box.querySelector('textarea');
      if(box!==source&&textarea!==document.activeElement)textarea.value=item?.text||'';
    }
  }
  function saveIdea(panel,remove=false,notify=false){
    const all=ideas(), id=panel.dataset.ideaSlot;
    const title=remove?'':panel.querySelector('input').value,body=remove?'':panel.querySelector('textarea').value;
    if(title.trim()||body.trim())all[id]={title,body,updatedAt:new Date().toISOString()};else delete all[id];
    if(!write(IDEA_KEY,all))return;
    if(remove){panel.querySelector('input').value='';panel.querySelector('textarea').value='';}
    updateBoard(panel);
    if(notify)window.NabdMotion?.notice?.(remove?'تم مسح الفكرة':'تم حفظ الفكرة','success');
  }
  function updateBoard(source){
    const board=document.getElementById('personal-ideas-board');if(!board)return;
    const all=ideas();let count=0;
    for(let i=1;i<=30;i++){
      const entry=all[i], filled=!!(entry?.title?.trim()||entry?.body?.trim());if(filled)count++;
      const panel=board.querySelector(`[data-idea-slot="${i}"]`), button=panel.querySelector('[data-idea-toggle]');
      button.classList.toggle('is-filled',filled);button.title=entry?.title||'';button.querySelector('.idea-check').hidden=!filled;
      if(panel!==source&&!panel.contains(document.activeElement)){panel.querySelector('input').value=entry?.title||'';panel.querySelector('textarea').value=entry?.body||'';}
    }
    board.querySelector('[data-idea-count]').textContent=`${new Intl.NumberFormat('ar-SA').format(count)} من ٣٠ فكرة مكتوبة`;
    board.querySelector('progress').value=count;
  }
  function download(name,text,type){const blob=new Blob([text],{type});const url=URL.createObjectURL(blob),a=document.createElement('a');a.href=url;a.download=name;document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),1000);}
  function markdown(){const n=notes(), all=ideas();return ['# ملاحظاتي وأفكاري',...Object.values(n).map(x=>`\n## ${x.title}\n\n${x.text}`),'\n# مساحة ٣٠ فكرة',...Object.entries(all).sort((a,b)=>+a[0]-b[0]).map(([i,x])=>`\n## فكرة ${i}${x.title?' — '+x.title:''}\n\n${x.body}`)].join('\n');}
  function mount(){
    const prefs=document.getElementById('preferences-dialog');
    prefs?.insertAdjacentHTML('beforeend','<section class="personal-settings"><h3>ملاحظاتي وأفكاري</h3><div class="personal-actions"><button type="button" data-personal-export="md">تصدير Markdown</button><button type="button" data-personal-export="json">تصدير JSON</button><label class="personal-import">اختر ملف النسخة الاحتياطية <input class="personal-file-input" type="file" accept="application/json,.json" data-personal-import></label><span class="personal-file-status">لم يتم اختيار ملف</span></div><p>تُحفظ بياناتك في هذا المتصفح فقط؛ احتفظ بنسخة احتياطية.</p></section>');
    const section=document.getElementById('newsSection');
    if(section){section.insertAdjacentHTML('afterbegin','<section id="personal-ideas-board" class="ideas-board" hidden aria-labelledby="ideas-board-title"><h2 id="ideas-board-title">مساحة ٣٠ فكرة</h2><p data-idea-count aria-live="polite"></p><progress max="30" value="0" aria-label="الأفكار المكتوبة"></progress><button type="button" data-personal-export="md">تصدير الـ ٣٠ فكرة</button><div class="ideas-slots"></div></section><button type="button" id="notes-filter" class="secondary" hidden aria-pressed="false">التي تحتوي على ملاحظاتي</button>');
      const slots=section.querySelector('.ideas-slots');
      for(let i=1;i<=30;i++)slots.insertAdjacentHTML('beforeend',`<div class="idea-slot" data-idea-slot="${i}"><button type="button" data-idea-toggle aria-expanded="false">فكرة <bdi dir="ltr">${new Intl.NumberFormat('ar-SA').format(i)}</bdi> <span class="idea-check" hidden aria-label="مكتوبة">✓</span></button><div class="idea-drawer"><div><label>عنوان الفكرة <input type="text" maxlength="200"></label><label>الفكرة <textarea dir="rtl" placeholder="اكتب فكرتك هنا..."></textarea></label><div class="personal-actions"><button type="button" data-idea-save>حفظ الفكرة</button><button type="button" data-idea-clear>مسح</button></div></div></div></div>`);
      updateBoard();
    }
  }
  document.addEventListener('DOMContentLoaded',mount);
  document.addEventListener('click',event=>{
    const toggle=event.target.closest('[data-note-toggle]');
    if(toggle){const drawer=toggle.closest('.personal-note').querySelector('.note-drawer'),open=!drawer.hasAttribute('data-note-expanded');drawer.toggleAttribute('data-note-expanded',open);toggle.setAttribute('aria-expanded',String(open));if(open)drawer.querySelector('textarea').focus();return;}
    const box=event.target.closest('.personal-note');
    if(box){if(event.target.closest('[data-note-save],[data-note-delete]')){clearTimeout(timers.get('n'+box.dataset.noteId));saveNote(box,!!event.target.closest('[data-note-delete]'),true);}return;}
    const panel=event.target.closest('[data-idea-slot]');
    if(panel){const button=event.target.closest('[data-idea-toggle]');if(button){const open=button.getAttribute('aria-expanded')!=='true';for(const b of document.querySelectorAll('[data-idea-toggle]'))b.setAttribute('aria-expanded','false');button.setAttribute('aria-expanded',String(open));if(open)panel.querySelector('textarea').focus();}else if(event.target.closest('[data-idea-save],[data-idea-clear]')){clearTimeout(timers.get('i'+panel.dataset.ideaSlot));saveIdea(panel,!!event.target.closest('[data-idea-clear]'),true);}return;}
    const exp=event.target.closest('[data-personal-export]');if(exp){if(exp.dataset.personalExport==='json')download('nabdh-personal.json',JSON.stringify({version:1,notes:notes(),ideas:ideas()},null,2),'application/json');else download('nabdh-personal.md',markdown(),'text/markdown;charset=utf-8');}
  });
  document.addEventListener('input',event=>{
    const box=event.target.closest('.personal-note');if(box&&event.target.matches('textarea')){const key='n'+box.dataset.noteId;clearTimeout(timers.get(key));timers.set(key,setTimeout(()=>saveNote(box),400));return;}
    const panel=event.target.closest('[data-idea-slot]');if(panel&&event.target.matches('input,textarea')){const key='i'+panel.dataset.ideaSlot;clearTimeout(timers.get(key));timers.set(key,setTimeout(()=>saveIdea(panel),400));}
  });
  document.addEventListener('change',async event=>{if(!event.target.matches('[data-personal-import]'))return;try{const file=event.target.files[0];if(!file)return;document.querySelector('.personal-file-status').textContent=file.name;if(file.size>2000000)throw Error('large');const data=JSON.parse(await file.text());if(data.version!==1||!data.notes||!data.ideas||Array.isArray(data.notes)||Array.isArray(data.ideas)||typeof data.notes!=='object'||typeof data.ideas!=='object')throw Error('invalid');const validNotes=Object.fromEntries(Object.entries(data.notes).filter(([id,v])=>id&&v&&typeof v.text==='string'&&typeof v.title==='string').map(([id,v])=>[id,{text:v.text,title:v.title,section:String(v.section||''),updatedAt:String(v.updatedAt||new Date().toISOString())}]));const validIdeas=Object.fromEntries(Object.entries(data.ideas).filter(([id,v])=>/^(?:[1-9]|[12]\d|30)$/.test(id)&&v&&typeof v.title==='string'&&typeof v.body==='string').map(([id,v])=>[id,{title:v.title,body:v.body,updatedAt:String(v.updatedAt||new Date().toISOString())}]));if(!write(NOTE_KEY,{...notes(),...validNotes})||!write(IDEA_KEY,{...ideas(),...validIdeas}))return;updateNotes();updateBoard();window.dispatchEvent(new Event('nabdh:notes-change'));window.NabdMotion?.notice?.('تم استيراد الملاحظات والأفكار','success');}catch{window.NabdMotion?.notice?.('تعذّر استيراد الملف؛ اختر نسخة JSON صالحة','error');}finally{event.target.value='';}});
  window.addEventListener('storage',event=>{if(event.key===NOTE_KEY){updateNotes();window.dispatchEvent(new Event('nabdh:notes-change'));}if(event.key===IDEA_KEY)updateBoard();});
})();
