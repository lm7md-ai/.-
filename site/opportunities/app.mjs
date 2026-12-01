import {WEEKDAYS,dayNumber,categories,statuses,modes,levels,costs,day,dayKey,timestamp,readableDate,registrationState,nearestOpenDeadline,upcomingOpenDeadlines,countdown,plural,match,order,isArchive,calendarFile,monthItems} from './model.mjs';

const $ = id => document.getElementById(id);
const NUMERALS='ar-SA';
const currency = new Intl.NumberFormat(NUMERALS,{style:'currency',currency:'SAR',maximumFractionDigits:0});
const number = new Intl.NumberFormat(NUMERALS);
const monthLabel = new Intl.DateTimeFormat(NUMERALS,{year:'numeric',month:'long',calendar:'gregory',timeZone:'UTC'});
const clockFields = [['registrationDeadline','باقٍ للتسجيل',true],['startDate','باقٍ للبداية',false]];
const openStatuses = new Set(['open','today','soon']);
const views = new Set(['all','closing','calendar','preparation','stats','following','saved','archive']);
const urlView = new URLSearchParams(location.search).get('view');
const storage = {
  get(key,fallback) { try { return JSON.parse(localStorage.getItem('nabd-op-'+key)) ?? fallback; } catch { return fallback; } },
  set(key,value) { try { localStorage.setItem('nabd-op-'+key,JSON.stringify(value)); } catch {} }
};
const rememberedComparison=storage.get('comparison',[]);
const comparison=new Set(Array.isArray(rememberedComparison)?rememberedComparison.filter(id=>typeof id==='string').slice(0,3):[]);
const today = dayKey(Date.now());
const deadlineDate=new Intl.DateTimeFormat(NUMERALS,{timeZone:'Asia/Riyadh',calendar:'gregory',month:'short',day:'numeric'});
/* One saved-items store shared with the home page, so #saved-count means the
   same thing everywhere. Opportunity ids are prefixed `op:` on the way in (and
   stripped on the way out) to keep them from colliding with a news id. */
const SAVED_KEY='nabdh-saved';
const SAVED_PREFIX='op:';
/* Every entry in the shared store counts toward the header figure — a news
   card saved on the home page is still a saved item. Only this page's own ids
   are un-prefixed, because only they can be matched against its records. */
const readSavedStore=()=>{
  try{
    return JSON.parse(localStorage.getItem(SAVED_KEY)||'[]').filter(id=>typeof id==='string');
  }catch{return []}
};
const ownSavedIds=entries=>new Set(entries
  .filter(id=>id.startsWith(SAVED_PREFIX))
  .map(id=>id.slice(SAVED_PREFIX.length)));
const writeSavedStore=ids=>{
  try{
    /* Preserve every non-opportunity entry the home page owns. */
    const foreign=JSON.parse(localStorage.getItem(SAVED_KEY)||'[]')
      .filter(id=>typeof id==='string'&&!id.startsWith(SAVED_PREFIX));
    const merged=[...foreign,...ids.map(id=>SAVED_PREFIX+id)].slice(0,700);
    localStorage.setItem(SAVED_KEY,JSON.stringify(merged));
    window.dispatchEvent(new CustomEvent('nabdh:saved-change',{detail:{count:ids.length}}));
  }catch{}
};
const state = {items:[], library:new Map(), feeds:null, error:false, loaded:false, filters:{}, sort:'newest',
  view:views.has(urlView)?urlView:'all', layout:storage.get('layout','grid'), month:new Date(today+'T00:00:00Z'), selectedDay:today,
  saved:new Set(readSavedStore()), prefs:storage.get('prefs',{organizers:[],fields:[]}), detail:null};
/* The page only ever toggles its own records, so it works from a filtered view
   of the shared set and writes the union back. */
const ownSaved=()=>ownSavedIds([...state.saved]);
/* Display numerals in the page's Arabic-Indic system. The model keeps ASCII
   digits; only what reaches the DOM is localised. */
const ARABIC_DIGITS='٠١٢٣٤٥٦٧٨٩';
const localizeDigits = text => String(text).replace(/[0-9]/g,d=>ARABIC_DIGITS[+d]);
/* Wrap a figure in its own LTR isolate. Arabic-Indic digits do not count as
   European numbers for bidi, so «٢٠ فرصة · ٨ مفتوحة» repaints as «٨٠»: the ٨
   lands to the left of the ٢٠. Isolation pins each number in place. */
const isoNum = value => `<bdi dir="ltr" class="num-iso">${esc(value)}</bdi>`;
const isoCount = value => isoNum(number.format(value));
const esc = value => String(value ?? '').replace(/[&<>"']/g,char=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'})[char]);
const safe = value => { try { const u=new URL(value); return u.protocol==='https:'&&!u.username&&!u.password?u.href:''; } catch { return ''; } };
const labelOr = value => value || 'غير معلن';
const external = (url,label,kind='') => safe(url)?`<a class="${kind}" href="${esc(safe(url))}" rel="noopener noreferrer" target="_blank">${esc(label)}</a>`:'';
const displayAmount = v => v?.amount!=null?(v.currency==='SAR'?currency.format(v.amount):`${number.format(v.amount)} ${v.currency}`):'';
const amountText = v => [displayAmount(v),v?.text].filter(Boolean).join(' · ');
const find = id => state.items.find(x=>x.id===id || x.aliases?.includes(id));
const stateOf = (item,now) => registrationState(item,now);
const buttons = selector => [...document.querySelectorAll(selector)];
/* Another tab, or the home page in the other tab, can change the shared store.
   Re-read it so the header counter never disagrees with what is stored. */
window.addEventListener('storage',event=>{
  if(event.key!==SAVED_KEY)return;
  state.saved=new Set(readSavedStore());
  counter('saved-count',number.format(state.saved.size));
  counter('saved-tab-count',number.format(state.saved.size));
  if(state.view==='saved'||state.detail)render();
});
window.addEventListener('nabdh:saved-change',()=>{
  state.saved=new Set(readSavedStore());
  counter('saved-count',number.format(state.saved.size));
  counter('saved-tab-count',number.format(state.saved.size));
});
function announce(message,type){
  if(window.NabdMotion?.notice){window.NabdMotion.notice(message,type);return;}
  $('announcement').textContent=message;
}
function counter(id,value){
  const node=$(id);
  if(!node)return;
  /* #saved-count disappears at zero instead of printing a lone ٠, and the
     shared runtime owns both the hide and the roll-up animation. */
  if(window.NabdMotion?.setCounter)window.NabdMotion.setCounter(node,value);
  else node.textContent=value;
}
const distinct = values => [...new Set(values.filter(Boolean))].sort((a,b)=>a.localeCompare(b,'ar'));
const list = values => `<ul>${values.map(value=>`<li>${esc(value)}</li>`).join('')}</ul>`;
const dateRows = [['registrationStart','بداية التسجيل'],['registrationDeadline','آخر موعد للتسجيل'],['startDate','بداية البرنامج'],['endDate','نهاية البرنامج']];
const filterLabels={ organizer:'الجهة المنظّمة',city:'المدينة',region:'المنطقة',status:'حالة التسجيل',
  attendanceMode:'طريقة الحضور',cost:'التكلفة',targetAudience:'الفئة المستهدفة',technicalField:'المجال التقني',experienceLevel:'مستوى الخبرة',
  startFrom:'بداية البرنامج من',startTo:'بداية البرنامج إلى',deadlineFrom:'آخر التسجيل من',deadlineTo:'آخر التسجيل إلى',minPrize:'حد الجوائز الأدنى (ر.س)' };

function options(element, entries, defaultLabel) {
  const saved=element.value;
  element.replaceChildren(new Option(defaultLabel,''),...Object.entries(entries).map(([value,label])=>new Option(label,value)));
  if(Object.hasOwn(entries,saved))element.value=saved;
}
const named = arr => Object.fromEntries(distinct(arr).map(value=>[value,value]));
function setupFilters() {
  const collections={
    organizer:named(state.items.map(x=>x.organizer)), city:named(state.items.map(x=>x.city)), region:named(state.items.map(x=>x.region)),
    status:statuses,attendanceMode:modes,cost:costs,experienceLevel:levels,
    targetAudience:named(state.items.flatMap(x=>x.targetAudience)),technicalField:named(state.items.flatMap(x=>x.technicalFields)),
  };
  options($('category'),categories,'كل الأنواع');
  options($('follow-organizer'),collections.organizer,'اختر جهة للمتابعة');
  options($('follow-field'),collections.technicalField,'اختر مجالًا للمتابعة');
  if(!$('filters').children.length) {
    for(const [key,name] of Object.entries(filterLabels)){
      const label=document.createElement('label');
      label.textContent=name;
      const control=document.createElement(key in collections?'select':'input');
      if(control.tagName==='INPUT'){
        control.type=key==='minPrize'?'number':'date';
        if(key==='minPrize')control.min='0';
      }
      control.id='filter-'+key;control.dataset.filter=key;
      label.append(control);$('filters').append(label);
    }
  }
  for(const [key,values] of Object.entries(collections)){
    const control=$('filter-'+key);
    options(control,values,'الكل');
    if(state.filters[key]&&!Object.hasOwn(values,state.filters[key])){
      delete state.filters[key];
      control.value='';
    }
  }
}
function statusBadge(item,now) {
  const status=stateOf(item,now);
  return `<span class="badge" data-status="${status}">${statuses[status]}</span>`;
}
function register(item,now) {
  return openStatuses.has(stateOf(item,now))?external(item.registrationUrl,'التسجيل','primary trace-button').replace('<a ', '<a data-registration ') : '';
}
function clocks(item,now) {
  return clockFields.filter(([key,,isEnd])=>(isEnd?openStatuses.has(stateOf(item,now)):!['cancelled','postponed'].includes(stateOf(item,now)))&&countdown(item[key],now,isEnd))
    .map(([key,label,end])=>`<span class="clock-status" data-clock="${esc(item[key])}" data-end="${end}" data-label="${label}">${label} · ${localizeDigits(countdown(item[key],now,end))}</span>`).join(' ');
}
function logo(item) {
  return safe(item.organizerLogo)?`<img class="brand-avatar" src="${esc(safe(item.organizerLogo))}" alt="" loading="lazy" decoding="async">`:'';
}
function image(item) {
  return safe(item.imageUrl)?`<img class="card-image" src="${esc(safe(item.imageUrl))}" alt="" loading="lazy" decoding="async">`:'';
}
function card(item,now) {
  const saved=state.saved.has(SAVED_PREFIX+item.id);
  /* The single nearest deadline carries the travelling border beam; every
     other card gets the pointer-tracked glow ring from motion.css. */
  const urgent=stateOf(item,now)==='soon'||stateOf(item,now)==='today';
  return `<article class="card${urgent?' beam-ring glow-edge':' glow-edge'}" data-motion-card="${esc(item.id)}">${image(item)}<div class="badges">${statusBadge(item,now)} <span class="badge">${categories[item.category]??''}</span></div>
    <div class="organizer">${logo(item)}<bdi>${esc(item.organizer)}</bdi></div>
    <h3 dir="auto"><button type="button" data-open="${esc(item.id)}">${esc(item.titleAr)}</button></h3>
    <div><p>${esc(item.summaryAr||'تفاصيل الفرصة في إعلان الجهة المنظّمة.')}</p>
    <div class="meta">${[item.city,modes[item.attendanceMode],item.startDate&&readableDate(item.startDate),item.registrationDeadline&&openStatuses.has(stateOf(item,now))&&'آخر التسجيل '+readableDate(item.registrationDeadline),amountText(item.prizes)&&'الجوائز · '+amountText(item.prizes)].filter(Boolean).map(x=>`<bdi>${esc(x)}</bdi>`).join(' · ')}</div>
    <div class="meta">${clocks(item,now)}</div></div>
    <div class="actions">${register(item,now)}<button type="button" class="trace-button" data-open="${esc(item.id)}">عرض التفاصيل</button>
      <button type="button" data-save="${esc(item.id)}" aria-label="حفظ ${esc(item.titleAr)}" aria-pressed="${saved}">${saved?'محفوظة':'حفظ'}</button>${item.registrationDeadline?`<button type="button" data-card-ics="${esc(item.id)}">أضف لتقويمك</button>`:`<button type="button" disabled title="موعد التسجيل غير معلن">أضف لتقويمك</button>`}<button type="button" data-share-card="${esc(item.id)}">مشاركة كبطاقة</button><button type="button" data-compare="${esc(item.id)}" aria-label="مقارنة ${esc(item.titleAr)}" aria-pressed="${comparison.has(item.id)}">قارن</button></div></article>`;
}
function highlighted(items,now) {
  const feature=items.filter(x=>x.featured&&!isArchive(x,now)).slice(0,3);
  const soon=order(items.filter(x=>['soon','today'].includes(stateOf(x,now))),'nearest',now,state.prefs).slice(0,3);
  const block=(title,entries)=>entries.length?`<section class="highlight"><h3>${title}</h3>${entries.map(x=>`<button type="button" data-open="${esc(x.id)}">${esc(x.titleAr)}</button>`).join('')}</section>`:'';
  return feature.length||soon.length?`<div class="highlights">${block('فرص مميزة',feature)}${block('ينتهي تسجيلها قريبًا',soon)}</div>`:'';
}
function follows(item) {
  return state.prefs.organizers.includes(item.organizer)||item.technicalFields.some(field=>state.prefs.fields.includes(field));
}
function renderList(now) {
  const {view,filters}=state;
  const all=state.items.filter(item=>{
    if(view==='archive')return isArchive(item,now);
    if(view==='saved')return state.saved.has(SAVED_PREFIX+item.id);
    if(isArchive(item,now))return false;
    if(view==='following')return follows(item);
    if(view==='closing')return openStatuses.has(stateOf(item,now))&&timestamp(item.registrationDeadline,true)>now;
    return true;
  });
  const result=order(all.filter(item=>match(item,filters,now)),view==='closing'?'nearest':state.sort,now,state.prefs);
  if(view==='closing')result.sort((a,b)=>timestamp(a.registrationDeadline,true)-timestamp(b.registrationDeadline,true));
  const active=Object.values(filters).filter(Boolean).length;
  $('filter-count').textContent=active?`(${number.format(active)})`:'';
  $('reset').hidden=active===0;
  $('highlights').innerHTML=view==='all'&&!active?highlighted(all,now):'';
  const titles={saved:'الفرص المحفوظة',archive:'أرشيف الفرص',closing:'التسجيل حسب أقرب مهلة',following:'فرص الجهات والمجالات التي تتابعها'};
  $('result-title').textContent=titles[view]||(state.sort==='newest'&&!active?'أحدث الفرص':'نتائج الفرص');
  $('sort').disabled=view==='closing';
  $('sort').value=view==='closing'?'nearest':state.sort;
  $('result-count').innerHTML=state.loaded?`${isoCount(result.length)} فرصة · ${isoCount(openCount(now))} مفتوحة للتسجيل`:state.error?'تعذّر تحميل الفرص':'جارٍ تحميل الفرص…';
  deadlineStrip(now);
  $('cards').classList.toggle('list',state.layout==='list');
  $('cards').setAttribute('aria-busy',String(!state.loaded&&!state.error));
  $('cards').innerHTML=result.length?result.map(item=>card(item,now)).join(''):
    state.error?'<p class="empty">تعذّر تحميل الفرص. <button type="button" data-retry>إعادة المحاولة</button></p>':
    state.loaded?`<p class="empty">${view==='saved'&&!all.length?'احفظ فرصة للرجوع إليها هنا.':view==='following'&&!all.length?'تابع جهة أو مجالًا لتظهر فرصها هنا.':view==='closing'&&!all.length?'لا توجد مواعيد معلنة للتسجيل المفتوح حاليًا.':'لا توجد فرص مطابقة. جرّب تغيير المرشحات.'}</p>`:'';
}
/* Upcoming-deadline timeline: the soonest-closing open opportunities in
   chronological order, each with an urgency key and a one-click jump. Urgency is
   expressed as a progress bar that cools from emerald through gold to crimson as
   the deadline approaches, so the strip reads as a schedule, not a list. */
/* Five nodes: one row at 1280 and 768, five stacked rows on a phone — the box
   the strip is painted with before the data arrives, so filling it never moves
   the page. */
const STRIP_NODES=5;
function deadlineStrip(now) {
  const strip=$('deadline-strip');
  if(!strip)return;
  const upcoming=upcomingOpenDeadlines(state.items,now)
    .slice(0,STRIP_NODES).map(item=>({item,at:timestamp(item.registrationDeadline,true)}));
  /* Still loading: leave the reserving shimmer in place rather than collapsing
     the box and reflowing everything below it. */
  if(!state.loaded) return;
  /* Loaded with nothing to show: there is no schedule, so the reserved box goes
     away entirely instead of shimmering forever. */
  if(!upcoming.length){strip.dataset.state='empty';strip.hidden=true;strip.setAttribute('aria-busy','false');return;}
  strip.hidden=false;
  strip.dataset.state='ready';
  strip.setAttribute('aria-busy','false');
  const furthest=upcoming[upcoming.length-1].at;
  const horizon=Math.max(1,furthest-now);
  $('deadline-strip-count').textContent=`${number.format(upcoming.length)} مواعيد`;
  $('deadline-track').innerHTML=upcoming.map(({item,at})=>{
    const days=Math.max(0,Math.ceil((at-now)/day));
    const fraction=Math.min(1,Math.max(0,(at-now)/horizon));
    const urgency=days<=3?'urgent':days<=10?'soon':'calm';
    return `<li class="deadline-node" data-urgency="${urgency}" data-fill="${Math.round(fraction*20)}">
      <button type="button" class="deadline-jump" data-open-opportunity="${esc(item.id)}" aria-label="افتح ${esc(item.titleAr)}">
        <span class="deadline-day"><bdi dir="ltr">${number.format(days)}</bdi><small>&#160;${plural(days,'يوم','يومان','أيام','يومًا')}</small></span>
        <span class="deadline-date"><bdi dir="ltr">${esc(deadlineDate.format(at))}</bdi></span>
        <span class="deadline-title">${esc(item.titleAr)}</span>
        <span class="deadline-meter" aria-hidden="true"><i></i></span>
      </button>
    </li>`;
  }).join('');
}
function renderCalendar() {
  const year=state.month.getUTCFullYear(),month=state.month.getUTCMonth();
  const slots=monthItems(state.items,year,month);
  $('calendar').innerHTML=`<div class="between month-head"><h2>${monthLabel.format(state.month)}</h2><div class="seg" role="group" aria-label="التنقل بين الأشهر"><button type="button" data-month="-1">السابق</button><button type="button" data-month="1">التالي</button><span class="nav-motion-marker" aria-hidden="true" hidden></span></div></div>
    <div class="calendar-grid" role="grid" aria-label="${esc(monthLabel.format(state.month))}">
      ${WEEKDAYS.map(name=>`<span class="weekday" role="columnheader">${name}</span>`).join('')}
      ${slots.map(slot=>slot?`<div class="month-cell" role="gridcell"><button type="button" data-day="${slot.date}" aria-pressed="${state.selectedDay===slot.date}" aria-label="${esc(readableDate(slot.date))}، ${number.format(slot.events.length)} مواعيد"><b class="day-number">${dayNumber(slot.day)}</b>${slot.events.length?`<span>${number.format(slot.events.length)}</span>`:''}</button></div>`:'<span></span>').join('')}
    </div><div id="day-events"></div><div id="month-agenda" class="agenda"></div>`;
  const selected=slots.find(x=>x?.date===state.selectedDay);
  const entries=selected?.events??[];
  $('day-events').innerHTML=`<h3><bdi>${esc(selected?readableDate(selected.date):'اختر يومًا')}</bdi></h3>${entries.length?`<ul>${entries.map(({item,type})=>`<li><button type="button" class="text-btn" data-open="${esc(item.id)}"><bdi>${esc(item.titleAr)}</bdi></button> <span class="muted">${type==='start'?'بداية البرنامج':'آخر موعد للتسجيل'}</span></li>`).join('')}</ul>`:'<p class="muted">لا مواعيد معلنة لهذا اليوم.</p>'}`;
  const agenda=slots.filter(slot=>slot?.events.length);
  $('month-agenda').innerHTML=`<h3>جدول الشهر</h3>${agenda.length?`<ul>${agenda.map(slot=>
    `<li><button class="text-btn" type="button" data-agenda-day="${slot.date}"><bdi>${esc(readableDate(slot.date))}</bdi> · ${slot.events.length===1?'موعد واحد':slot.events.length===2?'موعدان':`<bdi>${number.format(slot.events.length)}</bdi> ${plural(slot.events.length,'موعد','موعدان','مواعيد','موعدًا')}`}</button></li>`).join('')}</ul>`:
    '<p class="muted">لا توجد مواعيد معلنة لهذا الشهر.</p>'}`;
}
function grouped(items,get) {
  const counts=new Map();
  for(const item of items)for(const key of new Set(get(item).filter(Boolean)))counts.set(key,(counts.get(key)||0)+1);
  return [...counts.entries()];
}
function chart(title, entries, key) {
  if(!entries.length)return '';
  const max=Math.max(...entries.map(([,value])=>value));
  return `<section class="box"><h3>${title}</h3>${entries.map(([label,value])=>`<button type="button" class="bar-row" data-chart="${key}" data-value="${esc(label)}"><span>${esc(key==='startMonth'?monthLabel.format(new Date(label+'-01T00:00:00Z')):label)}</span><meter min="0" max="${max}" value="${value}" aria-label="${number.format(value)} فرص"></meter><b>${number.format(value)}</b></button>`).join('')}</section>`;
}
function renderStats(now) {
  const all=state.items, active=all.filter(x=>!isArchive(x,now)&&stateOf(x,now)!=='postponed');
  const pending=within=>active.filter(x=>{
    const start=timestamp(x.startDate);
    return start>=now&&start<=now+within*day;
  }).length;
  const announced=all.filter(item=>item.prizes?.currency==='SAR'&&Number.isFinite(item.prizes.amount));
  const sum=announced.reduce((total,item)=>total+item.prizes.amount,0);
  const history=state.feeds?.history??[];
  const historyMax=Math.max(1,...history.map(row=>row.total));
  const trend=`<section class="box trend"><h3>تطوّر الفرص مع الوقت</h3>
    <p class="muted">لقطات يومية يسجّلها المجمع بتوقيت الرياض.</p>
    ${history.length?`<ol>${history.slice(-14).reverse().map(row=>`<li class="bar-row"><span>${esc(readableDate(row.date))}</span>
      <meter min="0" max="${historyMax}" value="${row.active}" aria-label="الفرص النشطة"></meter><b>${number.format(row.active)} نشطة من ${number.format(row.total)}</b></li>`).join('')}</ol>`:'<p>لا توجد لقطات يومية بعد.</p>'}
    ${history.length===1?'<p>سيظهر التغير عند تسجيل لقطات في أيام أخرى.</p>':''}</section>`;
  const metrics=[['هاكثونات نشطة',active.filter(x=>x.category==='hackathon').length],['مفتوحة للتسجيل',active.filter(x=>openStatuses.has(stateOf(x,now))).length],
    ['فرص مجانية نشطة',active.filter(x=>x.cost?.type==='free').length],['جوائز معلنة بالريال',announced.length?currency.format(sum):'غير معلن'],
    ['تبدأ خلال 7 أيام',pending(7)],['تبدأ خلال 30 يومًا',pending(30)],['حضوري',active.filter(x=>x.attendanceMode==='onsite').length],
    ['عن بعد',active.filter(x=>x.attendanceMode==='online').length],['هجين',active.filter(x=>x.attendanceMode==='hybrid').length]];
  const top=rows=>rows.sort((a,b)=>b[1]-a[1]).slice(0,8);
  $('dashboard').innerHTML=`<h2>إحصائيات الفرص السعودية</h2><p class="muted">تستند المؤشرات إلى سجل نبض. توزيع الشهور يعتمد تاريخ بدء البرنامج، والجوائز تشمل المبالغ المعروفة في الأرشيف.</p>
    <div class="metrics">${metrics.map(([label,v])=>`<div class="mini"><strong>${typeof v==='number'?number.format(v):esc(v)}</strong><span>${label}</span></div>`).join('')}</div>
    <div class="charts">${chart('توزيع المدن',top(grouped(all,x=>[x.city])),'city')}${chart('نشاط الجهات',top(grouped(all,x=>[x.organizer])),'organizer')}
    ${chart('نشاط المجالات',top(grouped(all,x=>x.technicalFields)),'technicalField')}${chart('برامج حسب شهر البداية',grouped(all,x=>[dayKey(x.startDate).slice(0,7)]) .sort().slice(-12),'startMonth')}${trend}</div>`;
}
function renderPreparation() {
  const studies=state.items.filter(item=>item.analysis?.ideas?.length);
  $('preparation').innerHTML=`<h2>دليل المشاركة</h2><p class="muted">حلّل المسارات واطّلع على أفكار المشاريع وخطوات بناء النموذج الأولي.</p>
    <div class="prep-grid">${studies.length?studies.map(item=>`<article class="box">
      <h3>${esc(item.titleAr)}</h3><p class="muted">${esc(item.organizer)}</p>
      <ul>${item.analysis.ideas.slice(0,3).map(idea=>`<li>${esc(idea.name)}</li>`).join('')}</ul>
      <button type="button" data-open="${esc(item.id)}" data-analysis>عرض التحليل والأفكار</button>
    </article>`).join(''):`<p class="empty">${state.loaded?'لا توجد تحليلات منشورة بعد.':'جارٍ تحميل التحليلات…'}</p>`}</div>`;
}
function selectedComparison(){
  return [...comparison].map(find).filter(Boolean);
}
function renderComparison(){
  const list=selectedComparison();
  $('comparison-bar').hidden=list.length===0;
  counter('comparison-count',number.format(list.length));
  $('open-comparison').disabled=list.length<2;
  for(const control of buttons('[data-compare]')){
    control.setAttribute('aria-pressed',String(comparison.has(control.dataset.compare)));
  }
}
function changeComparison(id){
  if(comparison.has(id))comparison.delete(id);
  else if(comparison.size<3)comparison.add(id);
  else{announce('يمكن مقارنة ثلاث فرص في الوقت نفسه.');return}
  storage.set('comparison',[...comparison]);
  renderComparison();
  return comparison.has(id);
}
function openComparison(){
  const list=selectedComparison();
  if(list.length<2)return;
  const now=Date.now();
  const fields=[
    ['الجهة',item=>item.organizer],
    ['الحضور',item=>[modes[item.attendanceMode],item.city].filter(Boolean).join(' · ')],
    ['حالة التسجيل',item=>statuses[stateOf(item,now)]],
    ['آخر التسجيل',item=>readableDate(item.registrationDeadline)],
    ['بداية البرنامج',item=>readableDate(item.startDate)],
    ['التكلفة',item=>[costs[item.cost?.type],amountText(item.cost)].filter(Boolean).join(' · ')],
    ['الجوائز',item=>amountText(item.prizes)],
  ];
  $('comparison-content').innerHTML=`<div class="comparison-scroll" role="region" aria-label="جدول المقارنة" tabindex="0">
    <table class="comparison-table"><thead><tr><th scope="col">الخاصية</th>
    ${list.map(item=>`<th scope="col"><button type="button" data-open="${esc(item.id)}">${esc(item.titleAr)}</button></th>`).join('')}</tr></thead>
    <tbody>${fields.map(([label,display])=>`<tr><th scope="row">${label}</th>${list.map(item=>`<td>${esc(display(item)||'غير معلن')}</td>`).join('')}</tr>`).join('')}</tbody></table></div>`;
  $('comparison-dialog').showModal();
}
let animatedView;
/* One predicate, two surfaces: the hero counter and the directory summary read
   the same numbers so "٨ مفتوحة" next to "٢٠ فرصة" is explained, not contradicted. */
function openCount(now=Date.now()){
  return state.items.filter(item=>openStatuses.has(stateOf(item,now))).length;
}
function render(now=Date.now()) {
  const openings=state.items.filter(item=>openStatuses.has(stateOf(item,now)));
  counter('open-count',state.loaded?number.format(openings.length):'—');
  const availability=$('hero-availability');
  const activeTotal=state.items.filter(item=>!isArchive(item,now)).length;
  if(availability)availability.textContent=state.loaded?`${number.format(openings.length)} مفتوحة الآن من ${number.format(activeTotal)} فرصة حالية · ${number.format(state.items.length-activeTotal)} مؤرشفة`:'جارٍ تحميل المواعيد…';
  const next=nearestOpenDeadline(state.items,now);
  const nextRegistration=$('next-registration');
  nextRegistration.hidden=!next;
  if(next){
    nextRegistration.href='#op='+encodeURIComponent(next.id);
    const date=deadlineDate.format(timestamp(next.registrationDeadline,true));
    const isolated=document.createElement('bdi');isolated.dir='rtl';isolated.textContent=date;
    nextRegistration.replaceChildren(document.createTextNode('أقرب مهلة: '),isolated);
    nextRegistration.setAttribute('aria-label',`أقرب مهلة: ${date}، ${next.titleAr}`);
  }
  counter('saved-count',number.format(state.saved.size));
  counter('saved-tab-count',number.format(state.saved.size));
  const discovery=!['stats','calendar','preparation'].includes(state.view);
  $('discovery').hidden=!discovery;$('calendar').hidden=state.view!=='calendar';$('dashboard').hidden=state.view!=='stats';$('preparation').hidden=state.view!=='preparation';
  for(const b of buttons('[data-view]'))b.setAttribute('aria-pressed',String(b.dataset.view===state.view));
  for(const b of buttons('[data-layout]'))b.setAttribute('aria-pressed',String(b.dataset.layout===state.layout));
  if(discovery)renderList(now);else $('highlights').replaceChildren();
  if(state.view==='calendar'){
    renderCalendar();
    /* The month grid gets a real WAAPI animation on every view change and every
       month step: measurable, cancelable and silent when motion is off. */
    const grid=$('calendar').querySelector('.calendar-grid');
    if(grid)window.NabdMotion?.animate?.(grid,[{opacity:0,transform:'translateY(10px)'},{opacity:1,transform:'translateY(0px)'}],{duration:320,easing:'cubic-bezier(0.22,1,0.36,1)'});
  }
  if(state.view==='stats')renderStats(now);
  if(state.view==='preparation')renderPreparation();
  renderComparison();
  const viewKey=discovery?state.view+'/'+state.layout:state.view;
  if(state.loaded&&discovery)window.NabdMotion?.watchCards?.($('cards'),viewKey);
  if(state.loaded&&viewKey!==animatedView){
    animatedView=viewKey;
    const parts=state.view==='calendar'?$('calendar').children:
      state.view==='preparation'?$('preparation').querySelectorAll('.prep-grid > *'):
      $('dashboard').querySelectorAll('.mini');
    if(!discovery)window.NabdMotion?.reveal(parts);
    if(state.view==='stats')window.NabdMotion?.reveal($('dashboard').querySelectorAll('.mini'));
  }
}
const analysisLabels={goals:'الأهداف',tracks:'المسارات والتحديات',skills:'المهارات',technologies:'التقنيات المقترحة',team:'تكوين الفريق',
  preparation:'خطة الاستعداد',mvp:'خطة النموذج الأولي',pitch:'العرض أمام اللجنة',judging:'التحكيم المعلن',competitionTips:'تحسين المنافسة'};
const ideaLabels={problem:'المشكلة',solution:'الحل',audience:'الفئة المستهدفة',technologies:'التقنيات',architecture:'البنية',steps:'خطوات التنفيذ',
  estimatedCost:'التكلفة التقديرية',difficulty:'الصعوبة',duration:'المدة',advantages:'المزايا',risks:'المخاطر',successCriteria:'قياس النجاح'};
function fields(record,keys) {
  return Object.entries(keys).map(([key,label])=>{
    const value=record[key];
    return `<div><dt>${label}</dt><dd>${Array.isArray(value)?(value.length?list(value):'غير معلن'):esc(labelOr(value))}</dd></div>`;
  }).join('');
}
let libraryReady=null;
function ensureLibrary(){
  if(!libraryReady)libraryReady=(window.NabdSnapshots?window.NabdSnapshots.get('library'):fetch('../data/library.json').then(r=>r.ok?r.json():null))
    .then(data=>{
      state.library=new Map((data?.entries??[]).map(x=>[x.repository.toLowerCase(),x]));
      return state.library;
    }).catch(()=>state.library);
  return libraryReady;
}
function linkedTools(item) {
  return (item.tools??[]).map(entry=>{
    const library=state.library.get(entry.repository?.toLowerCase());
    const title=library?entry.title+' · مكتبة نبض':entry.title;
    const link=library?`<a href="../#item=${encodeURIComponent('library:'+library.repository.toLowerCase())}">${esc(title)}</a>`:external(entry.url,title)||esc(title);
    return `<li>${link} <span class="muted">${esc(entry.kind)}</span> — ${esc(entry.use)}</li>`;
  }).join('');
}
function detail(item,now=Date.now(),replaceUrl=true) {
  const dialog=$('dialog'), isNew=!dialog.open;
  const toolsPending=(item.tools??[]).length&&!state.library.size;
  if(toolsPending)ensureLibrary().then(()=>{
    if($('dialog').open&&state.detail===item.id)detail(item,now,false);
  });
  state.detail=item.id;
  const analysis=item.analysis;
  const toolRows=linkedTools(item);
  const description=item.verification==='organizer-structured'?'بيانات منشورة آليًا من الجهة المنظّمة':'بيانات راجعها التحرير من مصادر الجهة المنظّمة';
  /* The panel is re-rendered in place, and a re-render replaces every child, so
     the focused node dies with it. Remember what held focus — the save toggle or
     a named section such as #analysis-section — and put focus back afterwards. */
  const focused=document.activeElement?.dataset.save;
  const focusedId=document.activeElement?.closest?.('#details')?document.activeElement.id:'';
  $('details').innerHTML=`<div class="badges">${statusBadge(item,now)}<span class="badge">${esc(categories[item.category])}</span></div>
    <h2 id="detail-title" dir="auto">${esc(item.titleAr)}</h2>${item.titleEn?`<p class="translated-title"><bdi dir="ltr">${esc(item.titleEn)}</bdi></p>`:''}
    <div class="organizer">${logo(item)}<bdi>${esc(item.organizer)}</bdi></div><p>${esc(item.summaryAr??'راجع المصدر للاطلاع على وصف البرنامج.')}</p>
    <div class="actions">${register(item,now)}${external(item.officialUrl,'الإعلان الرسمي','source-action')}
      <button type="button" data-save="${esc(item.id)}" aria-pressed="${state.saved.has(SAVED_PREFIX+item.id)}">${state.saved.has(SAVED_PREFIX+item.id)?'محفوظة':'حفظ الفرصة'}</button>
      <button type="button" data-share="${esc(item.id)}">نسخ رابط الفرصة</button><button type="button" data-share-card="${esc(item.id)}">مشاركة كبطاقة</button>
      ${item.startDate&&!['cancelled','postponed'].includes(stateOf(item,now))?`<button type="button" data-ics="start">موعد البرنامج · ICS</button>`:''}
      ${item.registrationDeadline&&!['cancelled','postponed'].includes(stateOf(item,now))?`<button type="button" data-ics="deadline">أضف لتقويمك</button>`:''}</div>
    <div class="meta">${clocks(item,now)}</div>
    <div class="follow-actions">${[['organizers',item.organizer],...item.technicalFields.map(field=>['fields',field])].map(([key,value])=>
      `<button type="button" data-follow="${key}" data-value="${esc(value)}" aria-pressed="${state.prefs[key].includes(value)}">تابع ${esc(value)}</button>`).join('')}</div>
    <section data-reader-title="المواعيد"><h3>حول الفرصة ومواعيدها</h3><dl class="facts">${dateRows.map(([key,label])=>`<div><dt>${label}</dt><dd>${esc(readableDate(item[key]))}</dd></div>`).join('')}
    ${fields({...item,attendanceMode:modes[item.attendanceMode],experienceLevel:levels[item.experienceLevel],cost:[costs[item.cost?.type],amountText(item.cost)].filter(Boolean).join(' · '),prizes:amountText(item.prizes)},
      {city:'المدينة',region:'المنطقة',attendanceMode:'طريقة الحضور',experienceLevel:'مستوى الخبرة',cost:'التكلفة',prizes:'الجوائز'})}</dl>${item.notes?`<p class="notice">${esc(item.notes)}</p>`:''}</section>
    <section data-reader-title="المشاركة"><h3>المشاركة</h3><dl class="facts">${fields(item,{objectives:'الأهداف',eligibility:'الشروط',targetAudience:'الفئة المستهدفة',requirements:'المتطلبات',benefits:'الفوائد',skills:'المهارات',technicalFields:'المجالات'})}</dl></section>
    ${analysis?`<section id="analysis-section" tabindex="-1" data-reader-title="التحليل"><h3>تحليل المشاركة ومقترحات الذكاء الاصطناعي</h3><p class="muted">المقترحات والتكاليف تقديرية. راجع الإعلان الرسمي للمسارات والشروط.</p>
      <dl class="facts">${fields(analysis,analysisLabels)}</dl>${analysis.ideas.map(idea=>`<details><summary>${esc(idea.name)}</summary><dl class="facts">${fields(idea,ideaLabels)}</dl></details>`).join('')}</section>`:
      item.category==='hackathon'?'<section><h3>تحليل المشاركة</h3><p class="muted">التحليل غير متاح بعد. راجع المسارات في الإعلان الرسمي.</p></section>':''}
    ${toolRows?`<section data-reader-title="الأدوات"><h3>مشاريع وأدوات للاستفادة منها</h3><ul>${toolRows}</ul></section>`:toolsPending?'<section class="pending-tools"><h3>مشاريع وأدوات للاستفادة منها</h3><p class="muted">جارٍ تحميل أدوات المكتبة…</p></section>':''}
    <section data-reader-title="المصادر"><h3>المصادر</h3><p class="muted">${description} · ${esc(readableDate(item.reviewedAt))}</p>
    <ul>${item.sources.map(source=>`<li>${external(source.url,source.title)}</li>`).join('')}</ul></section>`;
  window.NabdMotion?.outlineReader?.($('details'));
  if(isNew){dialog.showModal();dialog.scrollTop=0;dialog.querySelector('.dialog-head button').focus();}
  else if(focused)dialog.querySelector('[data-save]')?.focus({preventScroll:true});
  else if(focusedId)dialog.querySelector('#'+CSS.escape(focusedId))?.focus({preventScroll:true});
  if(replaceUrl) history.replaceState(null,'','#op='+encodeURIComponent(item.id));
}
function deepLink() {
  const id=new URLSearchParams(location.hash.slice(1)).get('op');
  const item=id&&find(id);
  if(item)detail(item,Date.now(),false);
  else if($('dialog').open)$('dialog').close();
  else if(id&&state.loaded)announce('تعذّر العثور على الفرصة المطلوبة.');
}
function toggleSaved(id) {
  const key=SAVED_PREFIX+id;
  const saved=state.saved.has(key);
  if(saved)state.saved.delete(key);else state.saved.add(key);
  /* Write the page's own ids back with their prefix restored. */
  writeSavedStore([...ownSaved()]);
  announce(saved?'أُزيلت الفرصة من المحفوظات':'أضيفت الفرصة إلى المحفوظات',saved?'info':'success');
  counter('saved-count',number.format(state.saved.size));
  counter('saved-tab-count',number.format(state.saved.size));
  let control;
  if($('dialog').open){
    control=$('details').querySelector('[data-save]');
    if(control){control.setAttribute('aria-pressed',String(!saved));control.textContent=saved?'حفظ الفرصة':'محفوظة';}
    const card=$('cards').querySelector(`[data-save="${CSS.escape(id)}"]`);
    if(card){card.setAttribute('aria-pressed',String(!saved));card.textContent=saved?'حفظ':'محفوظة';}
  }else{
    render();
    control=$('cards').querySelector(`[data-save="${CSS.escape(id)}"]`);
    (control||$('results')).focus({preventScroll:true});
  }
  if(!saved)window.NabdMotion?.confirm?.(control);
}
async function share(id,control) {
  const link=new URL(location.href);link.hash='op='+encodeURIComponent(id);
  try{
    await navigator.clipboard.writeText(link.href);
    window.NabdMotion?.copied?.(control);
    announce('نُسخ رابط الفرصة','success');
  }
  catch{announce('يمكنك نسخ رابط الفرصة من شريط العنوان.');}
}
function download(type,id=state.detail) {
  const item=find(id);
  if(!item)return;
  const file=calendarFile(item,type);
  if(!file)return;
  const url=URL.createObjectURL(new Blob([file],{type:'text/calendar;charset=utf-8'}));
  const link=document.createElement('a');
  link.href=url;link.download=`${item.id}-${type}.ics`;link.click();
  setTimeout(()=>URL.revokeObjectURL(url),1000);
}
function resetFilters() {
  state.filters={};$('query').value='';$('category').value='';
  for(const x of buttons('[data-filter]'))x.value='';
}
function updateViewUrl(){
  const url=new URL(location.href);
  if(state.view==='all')url.searchParams.delete('view');else url.searchParams.set('view',state.view);
  history.replaceState(null,'',url);
}
function setView(view,focus=false) {
  if(!views.has(view))return;
  state.view=view;resetFilters();updateViewUrl();render();
  if(focus)$('results').focus();
}
function selectChart(key,value) {
  resetFilters();state.view='all';
  if(key==='startMonth'){
    const [y,m]=value.split('-').map(Number);
    state.month=new Date(Date.UTC(y,m-1,1));state.selectedDay=value+'-01';state.view='calendar';
  }else{
    state.filters[key]=value;
    $('filter-'+key).value=value;
    $('refine').open=true;
  }
  updateViewUrl();render();$('results').focus();
}
function renderFollows() {
  $('followed').innerHTML=['organizers','fields'].flatMap(key=>state.prefs[key].map(value=>`<button type="button" data-unfollow="${key}" data-value="${esc(value)}" aria-label="إلغاء متابعة ${esc(value)}">${esc(value)} ×</button>`)).join('');
}
let worker=null;
async function browserNotifications() {
  if(!('Notification' in window)){
    $('notification-status').textContent='الإشعارات غير متاحة في هذا المتصفح.';
    return;
  }
  try {
    const granted=await Notification.requestPermission();
    if(granted!=='granted'){
      $('notification-status').textContent='لم يمنح المتصفح إذن الإشعارات.';
      return;
    }
    if('serviceWorker' in navigator){
      await navigator.serviceWorker.register('./notifications.js');
      worker=await navigator.serviceWorker.ready;
    }
    $('notification-status').textContent='الإشعارات مفعّلة أثناء فتح القسم.';
    notify(true);
  }catch{
    $('notification-status').textContent='تذكيرات القسم متاحة داخل الصفحة.';
  }
}
function notify(showBrowser=false, now=Date.now()) {
  if(document.hidden||!state.loaded)return;
  const seen=new Set(storage.get('seen',[]));
  const known=storage.get('known',null);
  const events=[];
  for(const item of state.items){
    const isFollowed=follows(item);
    if(isArchive(item,now)||stateOf(item,now)==='postponed'||!isFollowed&&!state.saved.has(SAVED_PREFIX+item.id))continue;
    if(isFollowed&&known&&!known.includes(item.id))events.push([item,'new','فرصة جديدة',item.id]);
    for(const [field,type,label,isEnd] of [['registrationDeadline','deadline','ينتهي التسجيل خلال 24 ساعة',true],['startDate','start','يبدأ البرنامج خلال 24 ساعة',false]]){
      const remaining=timestamp(item[field],isEnd)-now;
      if(remaining>0&&remaining<=day&&(!isEnd||openStatuses.has(stateOf(item,now))))events.push([item,type,label,item[field]]);
    }
  }
  for(const [item,type,label,stamp] of events){
    const key=`${item.id}:${type}:${stamp}`;
    if(seen.has(key))continue;
    seen.add(key);
    const notice=$('alert-summary');
    notice.hidden=false;
    const line=document.createElement('p');
    line.textContent=label+' · ';
    const button=document.createElement('button');
    button.type='button';button.dataset.open=item.id;button.className='text-btn';button.textContent=item.titleAr;
    line.append(button);notice.append(line);
    if(showBrowser&&window.Notification?.permission==='granted'){
      const message={body:item.titleAr,tag:key,data:{url:'./#op='+encodeURIComponent(item.id)}};
      if(worker)worker.showNotification(label,message).catch(()=>{});
      else { try{new Notification(label,message);}catch{} }
    }
  }
  storage.set('seen',[...seen].slice(-1000));
  storage.set('known',state.items.map(x=>x.id));
}
function renderHealth() {
  const labels={ok:'تم استخراج فرص',unstructured:'لم تُنشر بيانات منظّمة قابلة للاستخراج',partial:'فحص جزئي',error:'تعذّر الوصول'};
  $('updated').textContent=state.feeds?.generatedAt?'آخر تحديث للبيانات · '+readableDate(state.feeds.generatedAt):'تاريخ التحديث غير معلن.';
  $('source-health').innerHTML=(state.feeds?.sources??[]).map(x=>`<li>${external(x.url,x.organizer)} · ${labels[x.state]??'غير معروف'}${x.items?` · ${number.format(x.items)}`:''}</li>`).join('')||'<li>لم يُسجَّل فحص آلي بعد.</li>';
}
let updating=false,lastRefresh=0;
const REFRESH_MS=10*60*1000;
async function update() {
  if(updating)return;updating=true;
  try{
    await window.NabdSnapshots?.refresh();
    const data=window.NabdSnapshots?await window.NabdSnapshots.get('opportunities'):await fetch('../data/opportunities.json',{cache:'no-cache',signal:globalThis.AbortSignal?.timeout?.(12000)}).then(r=>{if(!r.ok)throw Error(r.status);return r.json();});
    if(data.schemaVersion!==1||!Array.isArray(data.items))throw Error('schema');
    const changed=data!==state.feeds&&(data.generatedAt!==state.feeds?.generatedAt||JSON.stringify(data)!==JSON.stringify(state.feeds));
    state.feeds=data;state.items=data.items;state.error=false;state.loaded=true;
    if(changed){
      const ids=[...new Set(selectedComparison().map(item=>item.id))];
      if(ids.length!==comparison.size||ids.some(id=>!comparison.has(id))){
        comparison.clear();
        ids.forEach(id=>comparison.add(id));
        storage.set('comparison',ids);
      }
      setupFilters();renderHealth();render();notify(true);
      if(!$('dialog').open)deepLink();
    }
  }catch{
    if(!state.loaded){state.error=true;$('updated').textContent='تعذّر تحميل بيانات الفرص.';render();}
  }finally{updating=false;lastRefresh=Date.now();}
}
function tick() {
  if(document.hidden)return;
  const now=Date.now();
  for(const element of buttons('[data-clock]')){
    const time=countdown(element.dataset.clock,now,element.dataset.end==='true');
    element.textContent=time?element.dataset.label+' · '+time:'';
  }
  const signature=state.items.map(x=>stateOf(x,now)).join(',');
  if(state.signature!==signature){
    state.signature=signature;
    if(!document.activeElement?.closest('#cards,#calendar,#dashboard'))render(now);
    if($('dialog').open){
      const item=find(state.detail);
      const badge=$('details').querySelector('[data-status]');
      const status=item&&stateOf(item,now);
      if(badge&&status!==badge.dataset.status){
        badge.dataset.status=status;badge.textContent=statuses[status];
        if(!openStatuses.has(status))$('details').querySelector('a[data-registration]')?.remove();
      }
    }
  }
  notify(true,now);
}
function bind() {
  $('query').addEventListener('input',e=>{state.filters.q=e.target.value;render();});
  $('category').addEventListener('change',e=>{state.filters.category=e.target.value;render();});
  $('sort').addEventListener('change',event=>{
    const positions=window.NabdMotion?.captureCards?.($('cards'));
    state.sort=event.target.value;
    render();
    window.NabdMotion?.moveCards?.($('cards'),positions);
  });
  $('filters').addEventListener('change',e=>{
    if(e.target.dataset.filter){state.filters[e.target.dataset.filter]=e.target.value;render();}
  });
  $('reset').addEventListener('click',()=>{resetFilters();render();$('query').focus();});
  $('open-comparison').addEventListener('click',openComparison);
  $('close-comparison').addEventListener('click',()=>$('comparison-dialog').close());
  $('clear-comparison').addEventListener('click',()=>{
    comparison.clear();
    storage.set('comparison',[]);
    renderComparison();
    $('results').focus();
  });
  $('notifications').addEventListener('click',browserNotifications);
  for(const [control,key] of [['follow-organizer','organizers'],['follow-field','fields']]){
    $(control).addEventListener('change',e=>{
      if(!e.target.value)return;
      state.prefs[key]=[...new Set([...state.prefs[key],e.target.value])];
      storage.set('prefs',state.prefs);e.target.value='';renderFollows();notify(true);
    });
  }
  document.addEventListener('click',e=>{
    const b=e.target.closest('button');
    if(!b)return;
    const d=b.dataset;
    if(d.view)setView(d.view,b.closest('.intro')!==null);
    if(d.layout){
      const positions=window.NabdMotion?.captureCards?.($('cards'));
      state.layout=d.layout;
      storage.set('layout',d.layout);
      render();
      window.NabdMotion?.moveCards?.($('cards'),positions);
    }
    if(d.openOpportunity){
      /* A timeline node opens the same detail dialog the cards use, so the
         strip is a shortcut into the existing flow rather than a second path. */
      const item=find(d.openOpportunity);
      if(item){
        if($('comparison-dialog').open)$('comparison-dialog').close();
        detail(item);
        return;
      }
    }
    if(d.open){
      const item=find(d.open);
      if(item){
        if($('comparison-dialog').open)$('comparison-dialog').close();
        detail(item);
        if(Object.hasOwn(d,'analysis'))$('analysis-section')?.focus();
      }
    }
    if(d.compare&&changeComparison(d.compare))window.NabdMotion?.confirm?.(b);
    if(d.save)toggleSaved(d.save);
    if(d.share)share(d.share,b);
    if(d.shareCard){const item=find(d.shareCard);if(item)window.NabdShareCard.open({title:item.titleAr,category:categories[item.category],deadline:item.registrationDeadline?readableDate(item.registrationDeadline):'',source:item.organizer});}
    if(d.ics)download(d.ics);
    if(d.cardIcs)download('deadline',d.cardIcs);
    if(Object.hasOwn(d,'retry'))update();
    if(d.month){
      state.month=new Date(Date.UTC(state.month.getUTCFullYear(),state.month.getUTCMonth()+Number(d.month),1));
      state.selectedDay='';renderCalendar();
      /* The grid slides in from the direction of travel: -1 goes back. */
      const grid=$('calendar').querySelector('.calendar-grid');
      const step=Number(d.month);
      if(grid)window.NabdMotion?.animate?.(grid,[
        {opacity:0,transform:`translateX(${step<0?-16:16}px)`},
        {opacity:1,transform:'translateX(0px)'}
      ],{duration:300,easing:'cubic-bezier(0.22,1,0.36,1)'});
      window.NabdMotion?.reveal($('calendar').querySelectorAll('.agenda'));
      $('calendar').querySelector(`[data-month="${d.month}"]`).focus();
    }
    if(d.day||d.agendaDay){
      state.selectedDay=d.day||d.agendaDay;renderCalendar();
      window.NabdMotion?.reveal([$('day-events')]);
      $('calendar').querySelector(`[data-day="${state.selectedDay}"]`).focus();
    }
    if(d.chart)selectChart(d.chart,d.value);
    if(d.follow||d.unfollow){
      const key=d.follow||d.unfollow;
      const selected=state.prefs[key].includes(d.value);
      state.prefs[key]=selected?state.prefs[key].filter(x=>x!==d.value):[...state.prefs[key],d.value];
      storage.set('prefs',state.prefs);
      renderFollows();notify(true);
      if(d.follow){
        b.setAttribute('aria-pressed',String(!selected));
        if(!selected)window.NabdMotion?.confirm?.(b);
      }
      else {$('follow-organizer').focus();if(state.view==='following')render();}
    }
  });
  $('dialog').addEventListener('close',()=>{
    state.detail=null;
    if(location.hash.startsWith('#op='))history.replaceState(null,'',location.pathname+location.search);
    if(['saved','following'].includes(state.view))render();
  });
  $('dialog').querySelector('.dialog-head button').addEventListener('click',e=>{e.preventDefault();$('dialog').close();});
  document.addEventListener('error',e=>{if(e.target.tagName==='IMG')e.target.hidden=true;},true);
  window.addEventListener('hashchange',deepLink);
  document.addEventListener('visibilitychange',()=>{if(!document.hidden){if(Date.now()-lastRefresh>=REFRESH_MS)update();tick();}});
}
setupFilters();bind();renderFollows();render();
if('serviceWorker' in navigator&&window.Notification?.permission==='granted'){
  navigator.serviceWorker.getRegistration('./').then(value=>{worker=value;}).catch(()=>{});
}
update();setInterval(tick,30000);setInterval(()=>{if(!document.hidden)update();},REFRESH_MS);
