import {normalize,registrationState,timestamp} from './opportunities/model.mjs';

const $ = id => document.getElementById(id);
const dialog = $('search-dialog');
const query = $('site-query');
const requests=new Map();
function json(name) {
  if(window.NabdSnapshots)return window.NabdSnapshots.get(name);
  if(!requests.has(name)){
    const request=fetch(DATA_ROOT+name+'.json',{cache:'no-cache',signal:globalThis.AbortSignal?.timeout?.(12000)})
      .then(response=>{
        if(!response.ok)throw Error(name);
        return response.json();
      });
    requests.set(name,request);
    request.catch(()=>requests.delete(name));
  }
  return requests.get(name);
}
const DATA_ROOT=new URL('./data/',document.baseURI).href;
const opportunityItems=()=>json('opportunities').then(data=>data.items??[]);
let opportunities=opportunityItems().catch(()=>[]);
let renderVersion=0;
let searchType='all';
let animatedSearchType;
const HOME=new URL('./',document.baseURI).href;
const details=id=>HOME+'#item='+encodeURIComponent(id);
const opportunity=id=>new URL('opportunities/',HOME).href+'#op='+encodeURIComponent(id);
const NUMERALS='ar-SA';
const deadlineDay=new Intl.DateTimeFormat(NUMERALS,{timeZone:'Asia/Riyadh',calendar:'gregory',day:'numeric',month:'short'});

function index(type) {
  const feeds=['all','مشروع','خبر'].includes(type);
  const ideas=['all','الأفكار','استخدامات دينية'].includes(type);
  return Promise.allSettled([
    feeds?json('feed'):null,
    ['all','المكتبة'].includes(type)?json('library'):null,
    ['all','فرصة سعودية'].includes(type)?opportunityItems():null,
    feeds?json('editorial-index'):null,
    ideas?json('editorial'):null
  ]).then(([feed,library,openings,editorial,studies])=>{
    const enriched=editorial.value?.items??{};
    return [
      ...(feed.value?.items??[]).map(item=>{
        const entry=enriched[item.id];
        const edited=entry?.url===item.url?entry:null;
        return {title:edited?.titleAr||item.title,detail:[item.source,item.category,item.title,edited?.summaryAr||item.description,item.repo].filter(Boolean).join(' '),
          type:item.kind==='project'?'مشروع':'خبر',href:details(item.id)};
      }),
      ...Object.entries(studies.value?.items??{}).flatMap(([id,entry])=>['spinoffs','religious'].flatMap(kind=>(entry[kind]||[]).map((idea,i)=>({title:idea.title, detail:idea.problem, type:kind==='spinoffs'?'الأفكار':'استخدامات دينية', href:details(`proposal:${id}:${kind}:${idea.proposalId||i}`)})))),
      ...(library.value?.entries??[]).map(item=>({title:item.repository, detail:item.overviewShort,type:'المكتبة',href:details('library:'+item.repository.toLowerCase())})),
      ...(openings.value??[]).map(item=>({title:item.titleAr,detail:[item.titleEn,item.organizer,item.summaryAr,...item.technicalFields].filter(Boolean).join(' '),type:'فرصة سعودية',href:opportunity(item.id)})),
    ].filter(x=>x.title).map(x=>({...x,search:normalize([x.title,x.type,x.detail].join(' ')),primary:normalize(x.title)}));
  });
}
async function render() {
  const version=++renderVersion;
  const raw=normalize(query.value).trim();
  const result=$('site-search-results');
  const message=$('site-search-status');
  result.replaceChildren();
  if(raw.length<2){animatedSearchType=undefined;message.removeAttribute('aria-busy');message.textContent='اكتب حرفين أو أكثر للبحث.';return;}
  message.textContent='جارٍ البحث…';
  message.setAttribute('aria-busy','true');
  const entries=await index(searchType);
  if(version!==renderVersion||!dialog.open)return;
  message.removeAttribute('aria-busy');
  if(!entries.length){message.textContent='تعذّر تحميل فهرس البحث حاليًا.';return;}
  const words=raw.split(/\s+/);
  const matches=entries.filter(entry=>(searchType==='all'||entry.type===searchType)&&words.every(word=>entry.search.includes(word)))
    .sort((a,b)=>Number(b.primary.includes(raw))-Number(a.primary.includes(raw)));
  const nf=new Intl.NumberFormat(NUMERALS);
  message.textContent=matches.length?`${nf.format(matches.length)} نتيجة · عرض ${nf.format(Math.min(12,matches.length))}`:'لا توجد نتائج مطابقة.';
  for(const item of matches.slice(0,12)){
    const link=document.createElement('a'),heading=document.createElement('bdi'), type=document.createElement('small');
    link.className='search-result';link.href=item.href;heading.textContent=item.title;type.textContent=item.type;
    /* row data for the preview pane, so both views read the same entry */
    link.dataset.kind=item.type||'';
    link.dataset.date=item.dateLabel||'';
    link.dataset.summary=item.summary||'';
    link.append(heading,type);
    link.addEventListener('click',()=>{dialog.close();});
    result.append(link);
  }
  /* the first row is the default selection, so the preview is populated as soon
     as results exist rather than waiting for a focus event */
  previewResult(result.querySelector('a'));
  if(matches.length&&animatedSearchType!==searchType){
    animatedSearchType=searchType;
    window.NabdMotion?.reveal(result.children);
  }
}
function openSearch() {
  if(!dialog||dialog.open)return;
  const reader=$('detailWrap');
  if(reader&&!reader.hidden)return;
  dialog.showModal();
  animatedSearchType=undefined;
  query.focus();
  render();
  /* The scopes row has no size until the dialog is in the top layer, so the
     sliding indicator measured itself against a 0-width track and parked a few
     pixels away from its chip. Re-measure once layout has settled. */
  const settle = () => window.NabdMotion?.refreshNav?.(dialog);
  requestAnimationFrame(() => requestAnimationFrame(settle));
  document.fonts?.ready.then(settle).catch(() => {});
}
$('global-search')?.addEventListener('click',openSearch);
$('close-search')?.addEventListener('click',()=>dialog.close());
query?.addEventListener('input',render);
for(const control of dialog?.querySelectorAll('[data-search-type]')??[]){
  control.addEventListener('click',()=>{
    searchType=control.dataset.searchType;
    dialog.querySelectorAll('[data-search-type]').forEach(button=>button.setAttribute('aria-pressed',String(button===control)));
    render();
  });
}
dialog.addEventListener('keydown',event=>{
  if(event.key==='Escape'){
    event.preventDefault();
    dialog.close();
    return;
  }
  if(!['ArrowDown','ArrowUp'].includes(event.key))return;
  const links=[...$('site-search-results').querySelectorAll('a')];
  if(!links.length)return;
  const current=links.indexOf(document.activeElement);
  if(current<0&&document.activeElement!==query)return;
  event.preventDefault();
  const step=event.key==='ArrowDown'?1:-1;
  const next=current<0&&step<0?links.length-1:current+step;
  (links[next]||query).focus();
});

/* The preview pane mirrors whichever result the keyboard is on. It renders on
   wide screens only (the CSS hides it below 60rem), so the same row data drives
   both the list and the panel without a second fetch. */
function previewResult(link){
  const preview=$('site-search-preview');
  if(!preview)return;
  if(!link){preview.hidden=true;preview.replaceChildren();return;}
  /* The row is <bdi>title</bdi><small>type</small>. Reading link.textContent
     concatenated the two with no separator, so the preview heading ran the
     source straight into its badge ("...وكالة الأنباء السعوديةخبر"). */
  const title=(link.querySelector('bdi')?.textContent||link.textContent).trim();
  const meta=(link.querySelector('small')?.textContent||'').trim();
  preview.replaceChildren();
  const h=document.createElement('h3');h.textContent=title;
  const p=document.createElement('p');p.textContent=link.dataset.summary||meta||'افتح النتيجة لقراءة التفاصيل في قارئ نَبض.';
  const dl=document.createElement('dl');
  for(const [k,v] of [['النوع',link.dataset.kind||'—'],['التاريخ',link.dataset.date||'—']]){
    const dt=document.createElement('dt');dt.textContent=k;
    const dd=document.createElement('dd');dd.textContent=v;
    dl.append(dt,dd);
  }
  preview.append(h,p,dl);
  preview.hidden=false;
}
dialog.addEventListener('focusin',event=>{
  const link=event.target.closest?.('#site-search-results a');
  if(link)previewResult(link);
});
$('site-search-results')?.addEventListener('pointerover',event=>{
  const link=event.target.closest('a');
  if(link)previewResult(link);
});
document.addEventListener('keydown',event=>{
  const reader=$('detailWrap');
  if((event.metaKey||event.ctrlKey)&&event.key.toLowerCase()==='k'&&(!reader||reader.hidden)){
    event.preventDefault();openSearch();
  }
});
function updateAvailability(){
  /* the count strip only exists on the home page; the module is shared. */
  if(!$('edition-availability'))return;
  opportunities.then(items=>{
  document.querySelectorAll('.edition-date-link').forEach(row=>row.remove());
  const now=Date.now();
  const available=items.filter(item=>['today','soon','open'].includes(registrationState(item,now)));
  const upcoming=available.filter(item=>item.registrationDeadline)
    .sort((a,b)=>timestamp(a.registrationDeadline,true)-timestamp(b.registrationDeadline,true)).slice(0,3);
  const dayOnly=new Intl.DateTimeFormat(NUMERALS,{timeZone:'Asia/Riyadh',calendar:'gregory',day:'numeric'});
  const monthOnly=new Intl.DateTimeFormat(NUMERALS,{timeZone:'Asia/Riyadh',calendar:'gregory',month:'short'});
  const count=$('edition-availability');
  if(!items.length)count.textContent='مواعيد التسجيل غير متاحة حاليًا.';
  else if(!available.length)count.textContent='لا توجد فرص مفتوحة حاليًا.';
  else {
    count.replaceChildren(document.createTextNode('مفتوحة للتسجيل · '));
    const figure=document.createElement('bdi');
    figure.dir='ltr';figure.className='num-iso';figure.textContent=new Intl.NumberFormat(NUMERALS).format(available.length);
    count.append(figure,document.createTextNode(' فرصة'));
  }
  for(const item of upcoming.reverse()){
    const when=timestamp(item.registrationDeadline,true);
    const row=document.createElement('a');
    const date=document.createElement('time');
    const dayCell=document.createElement('b');
    const monthCell=document.createElement('span');
    const title=document.createElement('span');
    const gap=document.createElement('span');
    row.className='edition-date-link';
    row.href=opportunity(item.id);
    date.className='deadline-date';
    date.dateTime=item.registrationDeadline;
    date.setAttribute('aria-label','ينتهي التسجيل في '+deadlineDay.format(when));
    dayCell.textContent=dayOnly.format(when);
    monthCell.textContent=monthOnly.format(when);
    /* two separate boxes with an explicit space between them: the number can
       never fuse with the month name like "٣٠ نوفمبر" becoming one token. */
    date.append(dayCell,gap,monthCell);
    row.setAttribute('aria-label', deadlineDay.format(when)+' — '+item.titleAr);
    gap.className='deadline-gap';
    gap.textContent=' ';
    gap.setAttribute('aria-hidden','true');
    title.className='deadline-title';
    title.textContent=item.titleAr;
    row.append(date,title);
    count.after(row);
  }
});}
updateAvailability();

const savedSection=$('saved-opportunities');
let visibleView='all';
async function showSavedOpportunities(){
  if(!savedSection)return;
  const rows=await opportunities;
  let selected=[];
  try{
    const ids=JSON.parse(localStorage.getItem('nabdh-saved')||'[]');
    if(Array.isArray(ids))selected=rows.filter(item=>ids.includes('op:'+item.id));
  }catch{}
  savedSection.hidden=visibleView!=='saved';
  const list=$('saved-opportunities-list');
  list.replaceChildren();
  if(!selected.length){
    const clean=document.createElement('p');
    clean.textContent='لا توجد فرص سعودية محفوظة بعد.';
    list.append(clean);
  }
  for(const item of selected.slice(0,6)){
    const link=document.createElement('a');
    link.className='saved-opportunity-link';link.href=opportunity(item.id);link.textContent=item.titleAr;
    list.append(link);
  }
}
window.addEventListener('nabdh:view',event=>{visibleView=event.detail;showSavedOpportunities();});
window.addEventListener('storage',event=>{if(event.key==='nabdh-saved')showSavedOpportunities();});
window.addEventListener('nabdh:saved-change',showSavedOpportunities);

window.addEventListener('nabdh:snapshot',()=>{requests.clear();opportunities=opportunityItems().catch(()=>[]);updateAvailability();if(visibleView==='saved')showSavedOpportunities();if(dialog.open)render();});
