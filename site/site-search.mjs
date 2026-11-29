import {normalize,registrationState,timestamp} from './opportunities/model.mjs';

const $ = id => document.getElementById(id);
const dialog = $('search-dialog');
const query = $('site-query');
async function json(name) {
  const response=await fetch('./data/'+name+'.json',{cache:'no-cache'});
  if(!response.ok)throw Error(name);
  return response.json();
}
const opportunities = json('opportunities').then(data=>data.items).catch(()=>[]);
let indexPromise;
let renderVersion=0;
const details=id=>'#item='+encodeURIComponent(id);
const opportunity=id=>'./opportunities/#op='+encodeURIComponent(id);

function index() {
  indexPromise??=Promise.allSettled([json('feed'),json('library'),opportunities,json('editorial-index')]).then(([feed,library,openings,editorial])=>{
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
  return indexPromise;
}
async function render() {
  const version=++renderVersion;
  const raw=normalize(query.value).trim();
  const result=$('site-search-results');
  const message=$('site-search-status');
  result.replaceChildren();
  if(raw.length<2){message.textContent='اكتب حرفين أو أكثر للبحث.';return;}
  message.textContent='جارٍ البحث…';
  const entries=await index();
  if(version!==renderVersion||!dialog.open)return;
  if(!entries.length){message.textContent='تعذّر تحميل فهرس البحث حاليًا.';indexPromise=null;return;}
  const words=raw.split(/\s+/);
  const matches=entries.filter(entry=>words.every(word=>entry.search.includes(word)))
    .sort((a,b)=>Number(b.primary.includes(raw))-Number(a.primary.includes(raw)));
  message.textContent=matches.length?`${matches.length} نتيجة · عرض ${Math.min(12,matches.length)}`:'لا توجد نتائج مطابقة.';
  for(const item of matches.slice(0,12)){
    const link=document.createElement('a'),heading=document.createElement('bdi'), type=document.createElement('small');
    link.className='search-result';link.href=item.href;heading.textContent=item.title;type.textContent=item.type;
    link.append(heading,type);
    link.addEventListener('click',()=>{dialog.close();});
    result.append(link);
  }
}
function openSearch() {
  if(dialog.open||!$('detailWrap').hidden)return;
  dialog.showModal();
  query.focus();
  render();
}
$('global-search').hidden=false;
$('global-search').addEventListener('click',openSearch);
$('close-search').addEventListener('click',()=>dialog.close());
query.addEventListener('input',render);
document.addEventListener('keydown',event=>{
  if((event.metaKey||event.ctrlKey)&&event.key.toLowerCase()==='k'&&$('detailWrap').hidden){
    event.preventDefault();openSearch();
  }
});
opportunities.then(items=>{
  const now=Date.now();
  const available=items.filter(item=>['today','soon','open'].includes(registrationState(item,now)));
  if(!available.length)return;
  const upcoming=available.filter(item=>item.registrationDeadline)
    .sort((a,b)=>timestamp(a.registrationDeadline,true)-timestamp(b.registrationDeadline,true))[0];
  const pulse=document.createElement('section');
  pulse.className='opportunity-pulse';
  pulse.setAttribute('aria-label','التسجيل في الفرص السعودية');
  const count=document.createElement('strong');
  count.textContent=`${available.length} فرص سعودية مفتوحة للتسجيل`;
  pulse.append(count);
  if(upcoming){
    const link=document.createElement('a');
    link.href=opportunity(upcoming.id);link.textContent=upcoming.titleAr;pulse.append(link);
  }
  const link=document.createElement('a');
  link.href='./opportunities/?view=calendar';link.className='pulse-link';link.textContent='تقويم الفرص';pulse.append(link);
  $('opportunity-brief').replaceChildren(pulse);$('opportunity-brief').hidden=false;
});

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
