import {normalize,registrationState,timestamp} from './opportunities/model.mjs';

const $ = id => document.getElementById(id);
const dialog = $('search-dialog');
const query = $('site-query');
const requests=new Map();
function json(name) {
  if(window.NabdSnapshots)return window.NabdSnapshots.get(name);
  if(!requests.has(name)){
    const request=fetch('./data/'+name+'.json',{cache:'no-cache',signal:globalThis.AbortSignal?.timeout?.(12000)})
      .then(response=>{
        if(!response.ok)throw Error(name);
        return response.json();
      });
    requests.set(name,request);
    request.catch(()=>requests.delete(name));
  }
  return requests.get(name);
}
const opportunityItems=()=>json('opportunities').then(data=>data.items??[]);
let opportunities=opportunityItems().catch(()=>[]);
let renderVersion=0;
let searchType='all';
let animatedSearchType;
const details=id=>'#item='+encodeURIComponent(id);
const opportunity=id=>'./opportunities/#op='+encodeURIComponent(id);
const deadlineDay=new Intl.DateTimeFormat('ar-SA',{timeZone:'Asia/Riyadh',calendar:'gregory',day:'numeric',month:'short'});

function index(type) {
  const feeds=['all','مشروع','خبر'].includes(type);
  return Promise.allSettled([
    feeds?json('feed'):null,
    ['all','المكتبة'].includes(type)?json('library'):null,
    ['all','فرصة سعودية'].includes(type)?opportunityItems():null,
    feeds?json('editorial-index'):null
  ]).then(([feed,library,openings,editorial])=>{
    const enriched=editorial.value?.items??{};
    return [
      ...(feed.value?.items??[]).map(item=>{
        const entry=enriched[item.id];
        const edited=entry?.url===item.url?entry:null;
        return {title:edited?.titleAr||item.title,detail:[item.source,item.category,item.title,edited?.summaryAr||item.description,item.repo].filter(Boolean).join(' '),
          type:item.kind==='project'?'مشروع':'خبر',href:details(item.id)};
      }),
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
  message.textContent=matches.length?`${matches.length} نتيجة · عرض ${Math.min(12,matches.length)}`:'لا توجد نتائج مطابقة.';
  for(const item of matches.slice(0,12)){
    const link=document.createElement('a'),heading=document.createElement('bdi'), type=document.createElement('small');
    link.className='search-result';link.href=item.href;heading.textContent=item.title;type.textContent=item.type;
    link.append(heading,type);
    link.addEventListener('click',()=>{dialog.close();});
    result.append(link);
  }
  if(matches.length&&animatedSearchType!==searchType){
    animatedSearchType=searchType;
    window.NabdMotion?.reveal(result.children);
  }
}
function openSearch() {
  if(dialog.open||!$('detailWrap').hidden)return;
  dialog.showModal();
  animatedSearchType=undefined;
  query.focus();
  render();
}
$('global-search').disabled=false;
$('global-search').addEventListener('click',openSearch);
$('close-search').addEventListener('click',()=>dialog.close());
query.addEventListener('input',render);
for(const control of dialog.querySelectorAll('[data-search-type]')){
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
document.addEventListener('keydown',event=>{
  if((event.metaKey||event.ctrlKey)&&event.key.toLowerCase()==='k'&&$('detailWrap').hidden){
    event.preventDefault();openSearch();
  }
});
function updateAvailability(){opportunities.then(items=>{
  document.querySelectorAll('.edition-date-link').forEach(row=>row.remove());
  const now=Date.now();
  const available=items.filter(item=>['today','soon','open'].includes(registrationState(item,now)));
  const upcoming=available.filter(item=>item.registrationDeadline)
    .sort((a,b)=>timestamp(a.registrationDeadline,true)-timestamp(b.registrationDeadline,true)).slice(0,3);
  const count=$('edition-availability');
  if(!items.length)count.textContent='مواعيد التسجيل غير متاحة حاليًا.';
  else if(!available.length)count.textContent='لا توجد فرص مفتوحة حاليًا.';
  else count.textContent=`مفتوحة للتسجيل · ${new Intl.NumberFormat('ar-SA').format(available.length)}`;
  for(const item of upcoming.reverse()){
    const row=document.createElement('a');
    const date=document.createElement('time');
    const title=document.createElement('span');
    row.className='edition-date-link';
    row.href=opportunity(item.id);
    date.dateTime=item.registrationDeadline;
    date.textContent=deadlineDay.format(timestamp(item.registrationDeadline,true));
    title.textContent=item.titleAr;
    row.append(date,title);
    count.after(row);
  }
});}
updateAvailability();

const savedSection=$('saved-opportunities');
let visibleView='all';
async function showSavedOpportunities(){
  const rows=await opportunities;
  let selected=[];
  try{
    const ids=JSON.parse(localStorage.getItem('nabd-op-saved')||'[]');
    if(Array.isArray(ids))selected=rows.filter(item=>ids.includes(item.id));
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
window.addEventListener('storage',event=>{if(event.key==='nabd-op-saved')showSavedOpportunities();});

window.addEventListener('nabdh:snapshot',()=>{requests.clear();opportunities=opportunityItems().catch(()=>[]);updateAvailability();if(visibleView==='saved')showSavedOpportunities();if(dialog.open)render();});
