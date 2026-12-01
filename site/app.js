/* Accessible vanilla JS app: no build step, no paid API, no tracking. */
(() => {
  'use strict';
  const $ = (id) => document.getElementById(id);
  const state = {items:[], filtered:[], view:'all', topic:'all', sort:'latest', q:'', period:null, imagesOnly:false, shown:15, saved:new Set(), generatedAt:null, demo:false, lastActive:null,research:null,editorial:{items:{}},health:null,media:{items:{}},opportunities:[],days:'all',region:'all',language:'all',reviewedOnly:false,source:'all',layout:'list',library:[],loaded:false};
  const PREFS_KEY='nabdh-prefs-v1';
  function readFeedPrefs(){try{const p=JSON.parse(localStorage.getItem(PREFS_KEY)||'{}');return {pinned:Array.isArray(p.pinned)?p.pinned.filter(x=>typeof x==='string'):[],muted:Array.isArray(p.muted)?p.muted.filter(x=>typeof x==='string'):[]};}catch{return {pinned:[],muted:[]};}}
  let feedPrefs=readFeedPrefs();
  function writeFeedPrefs(){try{localStorage.setItem(PREFS_KEY,JSON.stringify(feedPrefs))}catch{}renderFeedPrefs();render();}
  function renderFeedPrefs(){
    const list=$('feed-preferences-list');if(!list)return;list.replaceChildren();
    for(const [key,title] of [['pinned','الموضوعات المثبتة'],['muted','المصادر المكتومة']]){
      const row=document.createElement('p');row.textContent=title+': ';list.append(row);
      if(!feedPrefs[key].length){row.append('لا يوجد');continue;}
      for(const value of feedPrefs[key]){const button=document.createElement('button');button.type='button';button.textContent=value+' ×';button.setAttribute('aria-label','إزالة '+value);button.addEventListener('click',()=>{feedPrefs[key]=feedPrefs[key].filter(x=>x!==value);writeFeedPrefs()});row.append(button);}
    }
    $('feed-preferences-reset').hidden=!feedPrefs.pinned.length&&!feedPrefs.muted.length;
    $('feed-pref-indicator').hidden=!feedPrefs.pinned.length&&!feedPrefs.muted.length;
  }
  const viewSlugs=new Map([['all',''],['مفتوح المصدر','projects'],['library','library'],['ideas','ideas'],['religious','religious'],['saved','saved']]);
  function locationView(){
    const slug=new URLSearchParams(location.search).get('section');
    return [...viewSlugs].find(([,value])=>value===slug)?.[0]||'all';
  }
  const esc = (s) => String(s ?? '').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  const hasArabic=value=>/\p{Script=Arabic}/u.test(value);
  function withoutSource(value,source){
    const suffix=source?' - '+source:'';
    return suffix&&value.endsWith(suffix)?value.slice(0,-suffix.length):value;
  }
  const displayTitle=item=>withoutSource(item.title,item.source);
  /* One BiDi sanitiser for every mixed Arabic/Latin string on the site.
     Without it the RTL paragraph reorders the Latin run and the sentence reads
     backwards: «Codex مثل CLI تطبيق سطح مكتب لتشغيل وكلاء Orca» came out as a
     scrambled word salad. Wrapping each contiguous Latin token (repo names,
     product names, technical terms) in bdi dir=ltr isolates it, so the Arabic
     sentence keeps its order and the Latin run keeps its own. */
  /* A run starts with a Latin letter and may then continue across spaces into
     further Latin tokens *or numerals*, so «FastAPI 2.0» and «macOS 15» stay one
     isolated unit instead of splitting into «FastAPI» and «2.0». A run never
     swallows a bare number that belongs to Arabic prose, because it must contain
     at least one Latin letter to match at all. */
  /* One Latin run per English word or URL. The scheme separator and the host
     must stay inside the isolate: split "https" from "://alsaudi.news/" and the
     neutral colons are free to reorder, painting "alsaudi.news///:https". */
  const LATIN_RUN=/([A-Za-z][A-Za-z0-9.+/_%#:-]*(?:[ \t]+[A-Za-z0-9][A-Za-z0-9.+/_%#:-]*)*)/g;
  /* Inside Arabic prose a bare ASCII figure ("من ذروة 20 شهرًا") is a numeral,
     not part of an English name, so it takes the Arabic-Indic forms the rest of
     the interface uses. Three cases are deliberately left alone:
       - digits inside a Latin run ("GPT-4", "50% Off");
       - digits attached to a hyphenated identifier ("تحسين-تجريبي رقم 1"),
         which is a name, not a quantity;
       - dates, times, and decimals, where the separator already carries the
         meaning. */
  const IDENTIFIER_TAIL = /[\u0600-\u06FF]-[\u0600-\u06FF]+/;
  /* A whole string that is nothing but a figure with separators (a date, a
     time, a version) is data, not prose, and keeps its source spelling. */
  const NUMERIC_RUN = /^\s*[0-9][0-9:\/.\-٫ ]*\s*$/;
  const localizeAsciiDigits = text => String(text).replace(/[0-9]/g, (digit, offset, whole) => {
    const before = whole.slice(Math.max(0, offset - 24), offset);
    if (IDENTIFIER_TAIL.test(before)) return digit;
    /* A date, time, or decimal carries its meaning in the separator, so the
       whole run keeps the spelling the source used: 2026-11-30, 12/03, 3:08,
       4.5. Testing a one-character window only caught the digit beside the
       separator, which localized "3:08" into "3:0٨". */
    if (NUMERIC_RUN.test(whole)) return digit;
    const around = whole.slice(Math.max(0, offset - 2), Math.min(whole.length, offset + 3));
    if (/[0-9][:/.-][0-9]/.test(around)) return digit;
    return '٠١٢٣٤٥٦٧٨٩'[+digit];
  });
  function bidiMarkup(value){
    const text=String(value ?? '').replace(/([A-Za-z0-9])و(?=\s|[\u0600-\u06FF])/g,'$1 و');
    const arabic=hasArabic(text);
    if(!arabic||!/[A-Za-z]/.test(text))return esc(arabic?localizeAsciiDigits(text):text);
    return text.split(LATIN_RUN)
      .map((piece,index)=>index%2?`<bdi class="latin-run" dir="ltr">${esc(piece)}</bdi>`
        :esc(localizeAsciiDigits(piece))).join('');
  }
  const titleMarkup=value=>bidiMarkup(value);
  const descriptionMarkup=value=>bidiMarkup(value);
  const safeUrl = (u) => {if(typeof u!=='string'||!u.trim())return '';try{const x=new URL(u);return x.protocol==='https:'&&!x.username&&!x.password?x.href:''}catch{return ''}};
  /* One numeral system everywhere: Western Arabic 0-9 via the Latin numbering
     system, used identically for counts, dates and statistics. */
  const NUMERALS='ar-SA';
  const arNumber = (n) => Number.isFinite(Number(n))?new Intl.NumberFormat(NUMERALS).format(Number(n)):'0';
  const compact = (n) => new Intl.NumberFormat(NUMERALS,{notation:'compact',maximumFractionDigits:1}).format(Number(n)||0);
  const hijriDate=new Intl.DateTimeFormat('ar-SA-u-ca-islamic-umalqura',{timeZone:'Asia/Riyadh',
    day:'numeric',month:'long',year:'numeric'});
  const dateTime = (iso, withTime=false) => {if(!iso)return 'تاريخ غير متاح';try{return new Intl.DateTimeFormat(NUMERALS,{timeZone:'Asia/Riyadh',calendar:'gregory',year:'numeric',month:'short',day:'numeric', ...(withTime?{hour:'numeric',minute:'2-digit',hour12:true}:{})}).format(new Date(iso))}catch{return 'تاريخ غير محدد'}};
  const dayKey = (iso) => {if(!iso)return '';try{return new Intl.DateTimeFormat('en-CA',{timeZone:'Asia/Riyadh',year:'numeric',month:'2-digit',day:'2-digit'}).format(new Date(iso))}catch{return ''}};
  const hourKSA = (iso) => {if(!iso)return -1;try{return +new Intl.DateTimeFormat('en-US',{hour:'numeric',hourCycle:'h23',timeZone:'Asia/Riyadh'}).format(new Date(iso))}catch{return -1}};
  const detectSlot = iso => Math.floor(hourKSA(iso)/6);
  const label = item => item.library?(item.archived?'مكتبة · مؤرشف':'مكتبة المشاريع')
    :item.source==='استخدامات دينية'||item.category==='تطبيقات دينية'?'استخدامات دينية'
    :item.kind==='project'?'مفتوح المصدر': item.kind==='idea'?'فكرة مشروع':item.category||'تقنيات';
  /* Character-guarded, word-boundary truncation: a cut never lands mid-word. */
  const trimmed=(text,size=160)=>{
    const value=String(text||'').replace(/\s+/g,' ').trim();
    if(value.length<=size)return value;
    const slice=value.slice(0,size);
    const cut=slice.lastIndexOf(' ');
    return (cut>size*.55?slice.slice(0,cut):slice).replace(/[\s،,.؛:—-]+$/,'')+'…';
  };
  function cleanSummary(text,title,source,size=200){
    let value=withoutSource(String(text||'').trim(),source);
    const cleanTitle=withoutSource(String(title||'').trim(),source);
    if(cleanTitle&&value.startsWith(cleanTitle))value=value.slice(cleanTitle.length).replace(/^[\s:–—\-.·]+/,'');
    value=value.replace(/\s*[-–—|·]\s*$/, '');
    if(value===cleanTitle||value.length<18)return '';
    return trimmed(value,size);
  }
  const getMetric = item=>item.kind==='project'?`<span class="nabd-icon nabd-icon--star inline-icon" aria-hidden="true"></span> <bdi dir="ltr">${compact(item.stars)}</bdi> نجمة`:item.kind==='idea'?'مقترح تنفيذ':item.points?`▲ ${compact(item.points)} · ${compact(item.comments)} تعليق`:'مؤشر تقديري للشيوع';

  const normalizeSearch = value => String(value||'').normalize('NFKD').replace(/[\u064B-\u065F\u0670\u0640]/g,'').replace(/[أإآٱ]/g,'ا').replace(/ى/g,'ي').toLocaleLowerCase('ar');
  const evidenceLabels = {metadata:'بيانات المصدر فقط',article:'قراءة المصدر',readme:'مراجعة التوثيق',code:'فحص شيفرة',tested:'تجربة تشغيل موثقة'};
  const studyCache=new Map();
  const detailEntries=new Map();
  const REFRESH_MS=10*60*1000;
  let editorialVersion=null;
  function editorialFor(item){const entry=detailEntries.get(item.id)||state.editorial?.items?.[item.id];return entry&&entry.url===item.url?entry:null}
  function resetFilters(){
    Object.assign(state,{topic:'all',q:'',period:null,imagesOnly:false,days:'all',source:'all',region:'all',language:'all',reviewedOnly:false,shown:15});
    for(const id of ['sourceFilter','dateFilter','periodFilter','regionFilter','languageFilter'])$(id).value='all';
    const sort=$('sortSelect');if(sort)sort.value=state.sort;
    $('searchInput').value='';
    $('imageOnly').checked=$('reviewedFilter').checked=false;
    /* A sub-tab is a filter too: clearing filters must return to كل الأخبار and
       clear aria-selected/aria-pressed on every chip so nothing stays "on". */
    document.querySelectorAll('[data-topic]').forEach(button=>{
      button.setAttribute('aria-pressed',String(button.dataset.topic==='all'));
      button.removeAttribute('aria-selected');
    });
    const details=$('filters');
    if(details)details.open=false;
  }
  function renderHealth(){
    const age=state.generatedAt?(Date.now()-Date.parse(state.generatedAt))/3600000:Infinity;
    const status=state.health;
    const message=state.demo?'هذه بيانات تعريفية أولية.':!Number.isFinite(age)?'وقت جمع المحتوى غير متاح.':`آخر جمع ناجح: ${dateTime(state.generatedAt,true)}. ${age>8?'المحتوى يحتاج تحديثًا؛ قد تتعطل بعض المصادر.':`فحص الأخبار مجدول كل ${arNumber(10)} دقائق، وقد يتأخر.`}`;
    $('freshnessMessage').textContent=message;
    $('freshnessMessage').classList.toggle('stale',age>8||state.demo||status?.state==='error');
    const states={ok:'متاح',empty:'لا نتائج جديدة',error:'تعذر الجمع'};
    /* The masthead pulse reports the same health the footer does, in one line:
       how many sources answered and when the last successful sync landed. */
    const pulse=$('pulse-text');const dot=$('pulse-status');
    if(pulse&&dot){
      const okSources=(status?.sources||[]).filter(x=>x.state==='ok').length;
      const total=(status?.sources||[]).length;
      const stale=age>8||state.demo||status?.state==='error';
      pulse.innerHTML=total
        ? `<bdi dir="ltr">${esc(arNumber(okSources))}</bdi> من <bdi dir="ltr">${esc(arNumber(total))}</bdi> مصدرًا متاحًا · آخر مزامنة <bdi dir="ltr">${esc(dateTime(state.generatedAt,true))}</bdi>`
        : 'بانتظار أول مزامنة للمصادر';
      dot.dataset.state=stale?'stale':'live';
      dot.setAttribute('aria-label',stale?'المصادر تحتاج تحديثًا':'المصادر متاحة');
    }
    $('sourceHealth').innerHTML=status?.sources?.length?`<p>آخر محاولة: ${esc(dateTime(status.lastAttemptAt,true))} · النتائج تشمل المحتوى المحتفظ به من تشغيلات سابقة.</p><div class="source-health-grid">${status.sources.map(x=>`<div class="source-status ${x.state==='error'?'source-error':''}"><b>${esc(x.name)}</b><span>${esc(states[x.state]||'غير معروف')} · ${arNumber(x.items)}</span>${x.error?`<small>${esc(x.error)}</small>`:''}</div>`).join('')}</div>`:'ستظهر نتائج فحص المصادر بعد تشغيل المجمع المطوّر.';
  }
  let editionItems;
  function editionMessage(message){
    const placeholder=document.createElement('div');
    const text=document.createElement('p');
    placeholder.className='lead-placeholder';
    placeholder.setAttribute('role','status');
    text.textContent=message;
    placeholder.append(text);
    $('edition-lead-content').replaceChildren(placeholder);
  }
  /* The edition panel never disappears abruptly: it collapses to a compact
     "return to the overview" cue, so a sub-tab switch keeps visual continuity. */
  function setEditionCollapsed(collapsed){
    const edition=$('edition');
    const overview=$('edition-overview');
    if(!overview)return;
    edition.dataset.collapsed=String(collapsed);
    overview.hidden=!collapsed;
    edition.hidden=false;
    $('sectionTitle').setAttribute('aria-level',collapsed?'1':'2');
    if(collapsed){
      const parts=[state.topic!=='all'?`الموضوع: ${state.topic}`:'',countFilters()>0?'مع تصفية نشطة':''].filter(Boolean).join(' · ');
      const context=$('edition-overview-context');
      if(context)context.textContent=parts?`أنت تستعرض ${parts}.`:'عرض موجز بديل عن الأخبار.';
      window.NabdMotion?.reveal?.([overview]);
    }
  }
  function sameHeadline(a,b){
    const tokens=item=>new Set(normalizeSearch(displayTitle(item)).replace(/[^\p{L}\p{N}]+/gu,' ').trim().split(/\s+/).filter(word=>word.length>3));
    const left=normalizeSearch(displayTitle(a)),right=normalizeSearch(displayTitle(b));
    if(left===right)return true;
    const x=tokens(a),y=tokens(b),overlap=[...x].filter(word=>y.has(word)).length;
    return Math.min(x.size,y.size)>=4 && overlap>=4 && overlap/Math.min(x.size,y.size)>=.5;
  }
  let headlineRevealed=false;
  function revealHeadline(button){
    if(headlineRevealed||!button||matchMedia('(prefers-reduced-motion: reduce)').matches||document.documentElement.dataset.motion==='off')return;
    const run=async()=>{
      await document.fonts.ready;
      if(!button.isConnected||headlineRevealed)return;
      headlineRevealed=true;
      const walker=document.createTreeWalker(button,NodeFilter.SHOW_TEXT),words=[];
      while(walker.nextNode()){
        const node=walker.currentNode;for(const match of node.data.matchAll(/\S+/g)){
          const range=document.createRange();range.setStart(node,match.index);range.setEnd(node,match.index+match[0].length);
          const rect=range.getBoundingClientRect();if(rect.width)words.push({node,start:match.index,end:match.index+match[0].length,top:Math.round(rect.top)});
        }
      }
      if(!words.length)return;
      const lines=[];for(const word of words){let line=lines.at(-1);if(!line||Math.abs(line.top-word.top)>3){line={top:word.top,first:word,last:word};lines.push(line)}else line.last=word;}
      const original=[...button.childNodes].map(node=>node.cloneNode(true));const fragments=lines.map(({first,last})=>{const range=document.createRange();range.setStart(first.node,first.start);range.setEnd(last.node,last.end);return range.cloneContents()});
      button.replaceChildren();fragments.forEach((fragment,index)=>{const mask=document.createElement('span'),line=document.createElement('span');mask.className='headline-mask';line.className='headline-line';line.style.animationDelay=(index*55)+'ms';line.append(fragment);mask.append(line);button.append(mask);});
      setTimeout(()=>{if(button.isConnected)button.replaceChildren(...original)},360+lines.length*55+60);
    };
    const intro=$('nabd-intro');if(!intro){requestAnimationFrame(run);return;}
    const observer=new MutationObserver(()=>{if(!intro.isConnected){observer.disconnect();requestAnimationFrame(run)}});observer.observe(document.body,{childList:true});
  }
  function renderEdition(){
    const edition=$('edition');
    const collapsed=state.view!=='all'||state.topic!=='all'||countFilters()>0;
    setEditionCollapsed(collapsed);
    window.dispatchEvent(new CustomEvent('nabdh:view',{detail:state.view}));
    if(collapsed||editionItems===state.items)return;
    editionItems=state.items;
    const now=Date.now();
    $('edition-date').innerHTML=`<bdi dir="ltr">${dateTime(new Date(now).toISOString())}</bdi>`;
    /* The masthead carries both calendars, as a printed daily edition does:
       the Gregorian date for the record and the Hijri date for the reader. */
    const hijri=$('edition-date-hijri');
    if(hijri)hijri.innerHTML=`<bdi dir="ltr">${hijriDate.format(new Date(now))}</bdi>`;
    const recent=state.items.filter(item=>item.kind==='news'&&!feedPrefs.muted.includes(item.source)&&Date.parse(item.publishedAt)<=now)
      .sort((a,b)=>Date.parse(b.publishedAt)-Date.parse(a.publishedAt));
    const current=recent.filter(item=>now-Date.parse(item.publishedAt)<2*86400000);
    const arabic=current.filter(item=>/\p{Script=Arabic}{3}/u.test(item.title));
    const candidates=arabic.length?arabic:current;
    const lead=candidates.find(item=>editorialFor(item))||
      candidates.find(item=>item.region==='السعودية'&&item.category==='السعودية')||
      candidates[0]||recent[0];
    /* The digest starts collapsed on narrow screens; the flag lives in the DOM
       so the CSS and the test both read one source of truth. */
    const digestToggle=$('edition-digest-toggle');
    if(digestToggle&&matchMedia('(max-width:43rem)').matches){
      digestToggle.setAttribute('aria-expanded','false');
      $('edition-stories').hidden=true;
    }
    const picks=[];
    for(const item of [...arabic,...recent]){
      if(item!==lead&&(!lead||!sameHeadline(item,lead))&&!picks.some(pick=>pick.category===item.category||sameHeadline(item,pick)))picks.push(item);
      if(picks.length===4)break;
    }
    if(lead){
      const title=displayTitle(lead), direction=hasArabic(title)?'rtl':'ltr';
      const description=withoutSource(String(lead.description??'').trim(),lead.source);
      const summary=description.startsWith(title)?description.slice(title.length).replace(/^[\s:–—.-]+/,''):description;
      $('edition-lead-content').innerHTML=`<article class="edition-lead">
        <div class="lead-copy"><p class="lead-meta">${esc(label(lead))} · ${esc(lead.source)}</p>
          <h2><button type="button" dir="${direction}" data-open="${esc(lead.id)}">${titleMarkup(title)}</button></h2>
          ${summary.length>=24?`<p dir="auto">${descriptionMarkup(trimmed(summary,160))}</p>`:''}
          <button class="lead-link trace-button" type="button" data-open="${esc(lead.id)}">اقرأ الخبر <span class="action-arrow trace-arrow" aria-hidden="true"></span></button>
        </div></article>`;
      revealHeadline($('edition-lead-content').querySelector('h2 button'));
    }else if(state.loaded){
      editionMessage('لا توجد أخبار متاحة الآن.');
    }
    screenIds=new Set([...(lead?[lead.id]:[]),...picks.map(item=>item.id)]);
    $('edition-stories').innerHTML=picks.map(item=>`<button class="edition-story" type="button" data-open="${esc(item.id)}">
      <span>${esc(item.category)} · ${esc(item.source)}</span><strong dir="auto">${titleMarkup(displayTitle(item))}</strong>
    </button>`).join('');
    $('edition-digest').hidden=state.loaded&&picks.length===0;
  }
  /* ids already used by the hero + deadline strip, so the sidebar and the main
     grid never repeat the same story on the same screen. */
  let screenIds=new Set();
  /* The ticker shows what is actually on the page: the freshest headlines and
     the soonest registration deadlines, each a real link into the Reading Sheet
     or the opportunities page. Rebuilt on every render so it never advertises a
     story the feed has already dropped. */
  function renderTicker(){
    if(!state.loaded)return;
    const headlines=[...state.items]
      .filter(item=>item.kind==='news'&&!feedPrefs.muted.includes(item.source)&&!screenIds.has(item.id))
      .slice(0,7)
      .map(item=>({kind:'news',label:displayTitle(item),id:item.id,href:'#item='+encodeURIComponent(item.id)}));
    const deadlines=state.opportunities
      .filter(item=>item.registrationDeadline&&Date.parse(item.registrationDeadline)>Date.now()&&!['cancelled','postponed'].includes(item.status))
      .sort((a,b)=>Date.parse(a.registrationDeadline)-Date.parse(b.registrationDeadline))
      .slice(0,3)
      .map(item=>({kind:'opportunity',label:'آخر تسجيل · '+item.titleAr,href:'./opportunities/#op='+encodeURIComponent(item.id)}));
    window.NabdMotion?.buildTicker?.([...headlines,...deadlines]);
  }
  function renderBrief(){
    const active=state.view==='all'&&state.topic==='all'&&countFilters()===0;
    const news=active?state.items.filter(x=>x.kind==='news'&&!feedPrefs.muted.includes(x.source)&&Date.parse(x.publishedAt)<=Date.now()&&Date.now()-Date.parse(x.publishedAt)<7*86400000)
      .sort((a,b)=>(b.score||0)-(a.score||0)):[];
    const selected=[],categories=new Set(),hero=state.items.filter(x=>screenIds.has(x.id));
    for(const item of news){
      if(screenIds.has(item.id)||hero.some(x=>sameHeadline(x,item))||selected.some(x=>sameHeadline(x,item)))continue;
      if(!categories.has(item.category)){selected.push(item);categories.add(item.category)}
      if(selected.length===4)break;
    }
    $('dailyBrief').hidden=!selected.length;
    $('briefItems').innerHTML=selected.map(x=>`<button type="button" class="brief-item" data-open="${esc(x.id)}"><small>${esc(x.category)} · ${esc(x.source)}</small><b dir="auto">${titleMarkup(x.title)}</b></button>`).join('');
    const projects=active?state.items.filter(x=>x.kind==='project'&&!screenIds.has(x.id)).slice(0,3):[];
    $('projectShelf').hidden=!projects.length;
    $('shelfItems').innerHTML=projects.map(x=>`<button type="button" class="shelf-item" data-open="${esc(x.id)}"><b dir="auto">${esc(x.title)}</b><small>${esc(x.language||'مفتوح المصدر')} · ${compact(x.stars)} نجمة</small></button>`).join('');
  }
  function renderEditorial(item){
    const e=editorialFor(item);if(!e)return '<p class="detail-note">هذا وصف من المصدر؛ لم يُضف شرح عربي خاص بهذا العنصر بعد.</p>';
    return `<section class="editorial-context"><span class="quality-label">شرح عربي خاص · ${esc(evidenceLabels[e.basis]||'مراجعة مصدر')}</span><p>تاريخ المراجعة: ${esc(dateTime(e.reviewedAt,true))}</p>${[['whyItMatters','لماذا يهمك؟'],['audience','لمن يفيد؟'],['overview','كيف يعمل المشروع؟'],['requirements','متطلبات التشغيل'],['quickStart','كيف تبدأ؟'],['limitations','القيود وما لم يُتحقق منه']].filter(([key])=>e[key]).map(([key,title])=>`<h3>${title}</h3><p>${esc(e[key])}</p>`).join('')}${e.nextSteps?.length?`<h3>خطوتك التالية</h3><ol>${e.nextSteps.map(t=>`<li>${esc(t)}</li>`).join('')}</ol>`:''}<h3>مصادر الشرح</h3><div class="editorial-sources">${(e.sources||[]).filter(x=>safeUrl(x.url)).map(x=>`<a href="${esc(safeUrl(x.url))}" target="_blank" rel="noopener noreferrer">${esc(x.title)}</a>`).join('')}</div>${(Array.isArray(e.testEvidence)?e.testEvidence.length:e.testEvidence)?`<h3>دليل تجربة التشغيل</h3><p>${esc(Array.isArray(e.testEvidence)?e.testEvidence.join(' — '):e.testEvidence)}</p>`:''}</section>`;
  }
  /* One store for the whole product. /opportunities/ writes its ids into this
     same list under an `op:` prefix, so the header counter means the same thing
     on both pages and a save made on one is visible on the other. The storage
     event keeps every open tab honest. */
  const SAVED_KEY='nabdh-saved';
  function readSaved(){
    try{return new Set(JSON.parse(localStorage.getItem(SAVED_KEY)||'[]').filter(id=>typeof id==='string').slice(0,700))}
    catch{return new Set()}
  }
  function loadSaved(){state.saved=readSaved()}
  function persistSaved(){try{localStorage.setItem(SAVED_KEY,JSON.stringify([...state.saved].slice(0,700)))}catch{}}
  function syncSavedCounter(){
    const savedCounter=$('saved-count');
    /* Hidden at zero: a bare «٠» in the nav reads as a stray dot. */
    if(savedCounter)window.NabdMotion?.setCounter?.(savedCounter,savedNumber.format(state.saved.size));
  }
  window.addEventListener('storage',event=>{
    if(event.key!==SAVED_KEY)return;
    const before=state.saved.size;
    state.saved=readSaved();
    syncSavedCounter();
    if(state.saved.size!==before)render();
  });
  /* A save performed inside this page dispatches the same event, so anything
     else listening (including the opportunities counter) updates synchronously
     rather than waiting for a reload. */
  window.addEventListener('nabdh:saved-change',()=>{syncSavedCounter()});
  window.addEventListener('nabdh:notes-change',()=>{if(state.view==='saved'&&notesOnly&&!document.activeElement?.closest('.personal-note'))render();});
  const religiousLabels = {improvements:'تطوير المشروع الأصلي',spinoffs:'مشروع مستقل جديد',religious:'خدمة دينية باستخدام المشروع'};
  function projectById(id){ return [...state.items,...state.library].find(x=>(x.kind==='project'||x.kind==='news')&&x.id===id) }
  function studyFor(project){
    if(project.library)return {reviewed:false,summary:'بطاقة مرجعية من بيانات المستودع؛ ليست مراجعة README أو تجربة تشغيل.',verified:'تاريخ التقاط البيانات: '+dateTime(project.publishedAt,true),improvements:[],spinoffs:[],religious:[]};
    if(studyCache.has(project.id))return studyCache.get(project.id);
    const editorial=editorialFor(project);
    if(editorial&&['improvements','spinoffs','religious'].some(k=>Array.isArray(editorial[k]))){
      const report={reviewed:true,summary:editorial.overview||editorial.summaryAr,verified:`أساس المراجعة: ${evidenceLabels[editorial.basis]} · ${dateTime(editorial.reviewedAt,true)}`,sources:editorial.sources,...Object.fromEntries(['improvements','spinoffs','religious'].map(k=>[k,editorial[k]||[]]))};
      studyCache.set(project.id,report);return report;
    }
    const audited=state.research?.reviewed?.[String(project.repo||'').toLowerCase()];
    if(audited){const report={...audited,reviewed:true};studyCache.set(project.id,report);return report;}
    const base=window.TechPulseIdeas.forItem(project);
    const generic=state.research?.genericReligious||{};
    const names=generic[project.ideaDomain]||generic.general||[];
    const family=window.TechPulseIdeas.domainNames[project.ideaDomain]||'البرمجيات';
    const make=(name,type,index)=>({
      title:name,
      problem:type==='improvements'?`يلزم التأكد من الحاجة إلى «${name}» داخل ${project.title} قبل تنفيذ تعديل في المستودع.`:`توجد فرصة محتملة لتوظيف مجال ${family} في «${name}»، لكنها لم تُختبر بعد على هذا المستودع.`,
      approach:type==='religious'?'تجربة أولى باستخدام بيانات عامة موثقة وترخيص واضح، مع إحالات للمصدر ومراجعة بشرية لأي محتوى ديني.':type==='improvements'?'راجع README وIssues ثم أنشئ إثبات مفهوم محدودًا على فرع منفصل مع اختبارات قبل اقتراح الدمج.':'أنشئ منتجًا أوليًا يعالج وظيفة واحدة، ثم اختبر استخدامه على مجموعة صغيرة من البيانات المسموح بها.',
      steps:state.research?.genericSteps?.[type]||['افحص وثائق المشروع ثم ابنِ اختبارًا أوليًا.'],
      stack:`أدوات ${family} ولغة ${project.language||'مناسبة'} بعد التحقق من توافق API`,
      difficulty:'غير محددة حتى فحص المتطلبات',
      metric:'عرّف مجموعة اختبار حقيقية ومقياسًا قابلًا للقياس قبل اعتماد الفكرة.',
      risks:type==='religious'?'يجب مراجعة المحتوى من مصدر شرعي موثوق وعدم توليد آيات أو أحكام أو تخريج حديث آليًا.':'قد تكون الوظيفة موجودة فعلًا أو تتعارض مع الترخيص؛ هذا مقترح بحثي يحتاج تحققًا.',
      confidence:'استكشاف مبدئي مبني على مجال المشروع فقط؛ لم تتم مراجعة كوده أو اختبار جدوى هذا المقترح.',
      sources:[{title:'صفحة المستودع: افحص README والترخيص',url:project.url},...(type==='religious'?[{title:'توثيق بيانات Quran Foundation',url:'https://api-docs.quran.com/'},{title:'Sunnah.com للمطورين',url:'https://sunnah.com/developers'}]:[])]
    });
    const report={reviewed:false,summary:'المقترحات التالية مستوحاة من تصنيف المشروع فقط، ولم نتحقق من احتياج المستودع لكل واحدة.',verified:'غير مدقق على مستوى المستودع. اقرأ README وIssues وتراخيص البيانات قبل التنفيذ.',sources:[{title:'المستودع الأصلي',url:project.url}],
      improvements:base.improvements.slice(0,10).map((x,i)=>make(x,'improvements',i)),
      spinoffs:base.spinoffs.slice(0,10).map((x,i)=>make(x,'spinoffs',i)),
      religious:names.slice(0,10).map((x,i)=>make(x,'religious',i))};studyCache.set(project.id,report);return report;
  }
  function availableIdeas(project,type){return studyFor(project)[type]||[]}
  function makeReligionIdeas(projects){const out=[];for(const project of projects){
    availableIdeas(project,'religious').forEach((idea,i)=>out.push({id:`religious:${project.id}:${i}`,kind:'idea',title:idea.title,description:idea.problem,
      impact:idea.approach,source:'استخدامات دينية',category:'تطبيقات دينية',publishedAt:project.publishedAt,score:(project.score||0)-.3-i*.01,
      parentName:project.title,parentId:project.id,parentUrl:project.url,proposalIndex:i,proposalType:'religious',url:project.url,ideaDomain:project.ideaDomain}));}
    return out;
  }
  function toast(text,type){
    if(window.NabdMotion?.notice){window.NabdMotion.notice(text,type);return;}
    $('announcement').textContent=text;
  }

  function makeIdeas(projects){
    const ideas=[];
    for(const project of projects){
      availableIdeas(project,'spinoffs').forEach((idea,i)=>ideas.push({
        id:`idea:${project.id}:${i}`,kind:'idea',title:idea.title,description:idea.problem,
        impact:idea.approach,url:project.url,parentUrl:project.url,parentName:project.title,parentId:project.id,
        proposalType:'spinoffs',proposalIndex:i,source:'مساحة الابتكار',category:'أفكار',region:'عالمي',
        publishedAt:project.publishedAt,score:(project.score||0)-.5-i*.01,ideaDomain:project.ideaDomain,image:''}));
    }
    return ideas;
  }
  function studiedItems(){const out=[];for(const x of state.items){if(x.kind!=='project'&&x.kind!=='news')continue;const e=editorialFor(x);if(e&&['improvements','spinoffs','religious'].some(k=>Array.isArray(e[k])&&e[k].length>0))out.push(x);}return out;}
  function allItems(){const studied=studiedItems();const items=[...state.items,...state.library,...makeIdeas(studied),...makeReligionIdeas(studied)];
    for(const id of state.saved){if(!id.startsWith('proposal:'))continue;const target=proposalTarget(id);if(!target)continue;const {parent,type,index,idea}=target;if(items.some(x=>x.parentId===parent.id&&x.proposalType===type&&x.proposalIndex===index))continue;items.push({id,kind:'idea',title:idea.title,description:idea.problem,parentId:parent.id,proposalType:type,proposalIndex:index,url:parent.url,parentName:parent.title,publishedAt:parent.publishedAt,score:parent.score,source:'فكرة محفوظة'});}
    return items;
  }
  function proposalTarget(id){
    const parts=id.split(':');const prefix=parts[0],parentId=parts[1];
    const type=prefix==='idea'?'spinoffs':prefix==='religious'?'religious':parts[2];
    if(!['proposal','idea','religious'].includes(prefix)||!['improvements','spinoffs','religious'].includes(type))return null;
    const parent=projectById(parentId);if(!parent)return null;
    const token=prefix==='proposal'?parts[3]:parts[2];
    const entries=studyFor(parent)[type]||[];
    const index=entries.findIndex((p,i)=>p.proposalId===token||(p.aliases||[]).includes(id)||String(i)===token);
    return index<0?null:{parent,type,index,idea:entries[index]};
  }
  function proposalKeys(id){
    const target=proposalTarget(id);if(!target)return [id];
    const {parent,type,index,idea}=target;
    return [...new Set([id,`proposal:${parent.id}:${type}:${index}`,...(idea.proposalId?[`proposal:${parent.id}:${type}:${idea.proposalId}`]:[]),...(idea.aliases||[])])];
  }
  function favoriteExists(id){return proposalKeys(id).some(key=>state.saved.has(key))}
  function verifiedMedia(item){
    const row=state.media?.items?.[item.id];
    return row?.itemUrl===item.url?(row.images||[]).filter(x=>typeof x.assetPath==="string"&&/^assets\/editorial-media\/[a-f0-9]{64}\.(png|jpg|gif|webp)$/.test(x.assetPath)&&x.visualReview===true):[];
  }
  function mediaChoices(item){
    const approved=verifiedMedia(item).map(x=>({src:'./'+x.assetPath,alt:x.altAr||'',caption:(x.kind==='project-screenshot'?'لقطة واجهة موثقة':'صورة رسمية موثقة')+' · '+x.attribution,rights:safeUrl(x.rightsUrl)}));
    const legacy=[item.image,...(item.gallery||[])].map(safeUrl).filter(Boolean);
    const known=new Set(verifiedMedia(item).flatMap(x=>[safeUrl(x.url),safeUrl(x.finalUrl)]));
    return [...approved,...[...new Set(legacy)].filter(x=>!known.has(x)).map(src=>({src,alt:'',caption:'صورة مرتبطة بالمصدر — لم تُراجع بصريًا',rights:''}))];
  }
  /* A cohesive geometric cover for items with no usable source image. Inline
     SVG only: no extra request, no empty green box, identical in both themes. */
  const fallbackKinds={news:'خبر',project:'مصدر مفتوح',idea:'فكرة',library:'مكتبة'};
  /* A card with no usable photo gets an art-directed Sadu cover chosen by
     category, not an empty tinted box. Each cover is a local .svg asset with a
     baked palette, so it is CSP-safe, theme-independent and never inlined. */
  const COVER_FILES={
    ai:'ai', code:'code', research:'research', saudi:'saudi',
    ideas:'ideas', library:'library', religious:'religious'
  };
  function coverKey(item){
    if(item.kind==='idea')return item.parentId?'ideas':'ideas';
    if(item.library)return 'library';
    if(item.kind==='project'){
      const lang=String(item.language||'').toLowerCase();
      if(/^(python|javascript|typescript|rust|go|c\+\+|c|java|ruby|php|swift|kotlin|shell|jupyter)/.test(lang))return 'code';
      return 'code';
    }
    const text=normalizeSearch([item.category,item.topic,item.region,item.title].filter(Boolean).join(' '));
    if(/الفرص|السعودي|هاكاثون|hackathon|saudi/.test(text))return 'saudi';
    if(/ذكاء|اصطناعي|تعلم|عميق|\bai\b|llm|model|neural/.test(text))return 'ai';
    if(/بحث|دراس|research|paper|ورق/.test(text))return 'research';
    if(/دين|شرع|قرآن|islam|religious/.test(text))return 'religious';
    return 'default';
  }
  /* Shimmer skeletons for a section whose data is still in flight. They carry
     the same aspect slot as a real cover so the grid does not jump when the
     cards land, and they are inert to assistive tech. */
  function skeletonGrid(noun='المحتوى'){
    const slot=`<div class="skeleton-card" aria-hidden="true"><span class="skeleton-frame"></span><span class="skeleton-line skeleton-line--wide"></span><span class="skeleton-line"></span><span class="skeleton-line skeleton-line--short"></span></div>`;
    /* The message is visually hidden rather than dropped: the progress is
       announced once (role=status), and the same sentence the interface used
       before is still in the tree for assistive tech and for tests. */
    return `<div class="skeleton-grid">${slot.repeat(6)}</div>
      <p class="visually-hidden" role="status">جارٍ تحميل ${noun}</p>`;
  }
  function coverFallback(item){
    const key=coverKey(item);
    return `<img class="media-fallback cover-art" src="./assets/covers/${COVER_FILES[key]||'default'}.svg" alt="" aria-hidden="true" loading="lazy" decoding="async" data-cover="${key}">`;
  }
  /* Save controls carry a drawn bookmark instead of a ♥/♡ glyph: one shared
     builder keeps the card button and both Reader buttons identical. */
  function saveButtonContent(saved,idleLabel,savedLabel){
    const icon=document.createElement('span');
    icon.className='nabd-icon nabd-icon--bookmark button-icon';
    icon.setAttribute('aria-hidden','true');
    return [icon,document.createTextNode(saved?savedLabel:idleLabel)];
  }
  /* Reader copy that is always substantive: the library rationale never
     repeats the card subtitle, and impact never falls back to a placeholder. */
  function libraryRationale(item){
    const category=item.category||'مصدر مفتوح';
    const stars=Number(item.stars)||0;
    const scale=stars>=100000?'مشروع واسع الانتشار يستخدمه ملايين المطورين':stars>=20000?'مشروع ناضج بمجتمع مساهمين كبير':stars>=5000?'مشروع مستقر له جمهور تقني معروف':'مشروع متخصص مفيد في نطاقه';
    const archive=item.archived?'أُرشف تطويره، لكنه مرجع مفيد لفهم تطور الفكرة.':'تطويره مستمر، لذا تبقى واجهاته البرمجية قابلة للتغيير.';
    return `اخترناه مرجعًا في تصنيف «${category}»: ${scale}. ${archive} استخدمه كنقطة انطلاق لقراءة البنية والممارسات قبل اقتراح أي امتداد عربي.`;
  }
  function impactText(item){
    const current=String(item.impact||'').trim();
    const placeholder=/اقرأ المصدر الأصلي للتفاصيل الكاملة|التفاصيل الكاملة/.test(current);
    if(current&&!placeholder)return current;
    if(item.kind==='idea')return `الفكرة تربط مجال «${item.ideaDomain||'البرمجيات'}» بحاجة عملية، وتصلح لأول منتج أولي قابل للاختبار على مجموعة بيانات صغيرة.`;
    if(item.kind==='project')return `يضعك هذا المستودع على مسار عملي: اقرأ وثائقه، شغّل مثالًا صغيرًا، ثم قس أثر أي تعديل تقترحه قبل المساهمة.`;
    return `الخبر يوضح تحركًا في ${item.category||'قطاع التقنية'}. الأثر العملي يظهر في قرارات الأدوات والبنية، وقيمة استثمار الوقت في تجربة محدودة مع مصدر موثوق.`;
  }
  function getCover(item, full=false){
    const approved=verifiedMedia(item)[0];
    const original=approved?'./'+approved.assetPath:safeUrl(item.image)||mediaChoices(item)[0]?.src;
    const avatar=item.kind==='project'?safeUrl(item.avatar):'';
    const url=original||avatar;
    if(!url){
      return full?'':`<div class="card-image card-image-fallback">${coverFallback(item)}</div>`;
    }
    const caption=approved?(approved.kind==='project-screenshot'?'لقطة واجهة موثقة':'صورة رسمية موثقة')+' · '+approved.attribution:original?'صورة مرتبطة بالمصدر — لم تُراجع بصريًا':'صورة حساب المشروع على GitHub — ليست لقطة للمنتج';
    /* A GitHub account avatar is a logo, not a photograph: cropping it with
       `cover` cut the mark's edges off. Logos are framed and contained, in the
       grid as well as in the Reader — the projects grid is where a logo is
       most visible, so the treatment cannot be limited to the detail view. */
    const isLogo=!approved && (original===avatar || /avatars\.githubusercontent\.com/i.test(url) || (item.kind==='project' && /(?:^|\/)logo[^/]*\.(?:png|svg|webp)(?:[?#]|$)/i.test(url)));
    const image=`<img class="photo" src="${esc(url)}" alt="${esc(approved?.altAr||"")}" loading="lazy" decoding="async" referrerpolicy="no-referrer">`;
    return full?`<figure class="detail-picture ${isLogo?'is-logo':''} ${avatar&&!original?'has-avatar':''}">${image}<figcaption class="picture-caption">${esc(caption)}${approved?` · <a href="${esc(safeUrl(approved.rightsUrl))}" target="_blank" rel="noopener noreferrer">حقوق الاستخدام</a>`:""}</figcaption></figure>`:`<div class="card-image${isLogo?' is-logo':''}">${image}${coverFallback(item)}</div>`;
  }
  const alternatives=new Map();
  const tagClass=item=>item.source==='استخدامات دينية'||item.category==='تطبيقات دينية'?'tag tag-religious':item.kind==='idea'?'tag tag-idea':'tag';
  /* The religious cards already carry an amber «استخدامات دينية» badge, so
     printing the same words again as the source chip beside it read as a
     stutter. Any source that merely repeats the badge is dropped. */
  const metaSource=item=>{
    if(!item.source)return '';
    if(normalizeLabel(item.source)===normalizeLabel(label(item)))return '';
    return `<bdi dir="auto">${esc(item.source)}</bdi>`;
  };
  const normalizeLabel=value=>String(value||'').replace(/\s+/g,' ').trim();
  function renderCard(item){
    const parent=item.kind==='idea'?projectById(item.parentId):null;
    const quality=parent?(studyFor(parent).reviewed?'مقترح مخصص':'قالب استكشافي'):editorialFor(item)?'شرح عربي':'';
    const saved=favoriteExists(item.id);
    const date=Number.isFinite(Date.parse(item.publishedAt))?`<time datetime="${esc(item.publishedAt)}">${esc(dateTime(item.publishedAt))}</time>`:'';
    const alternative=alternatives.get(String(item.repo||'').toLowerCase());
    const rawSummary=item.description||item.summary||'';
    const summary=cleanSummary(rawSummary,displayTitle(item),item.source,item.kind==='idea'||item.library?200:180);
    const title=displayTitle(item);
    /* The whole card is the open target; the title button keeps keyboard and
       screen-reader semantics while the card body delegates the click. */
    /* Language and catalogue index are on the card so the Library spine colour
       and the printed reference number can be styled without extra JS. */
    const langAttr=item.language?` data-language="${esc(String(item.language).toLowerCase())}"`:'';
    const refAttr=item.library?` data-ref="${esc(String(item.repo||item.title).slice(0,18))}"`:'';
    return `<article class="article-card" data-motion-card="${esc(item.id)}" data-card-open="${esc(item.id)}"${langAttr}${refAttr} tabindex="0" aria-label="${esc(title)}">
      ${getCover(item)}
      <div class="card-content">
        <div class="card-meta"><span class="${tagClass(item)}">${esc(label(item))}</span>${metaSource(item)}${date}${alternative?`<span class="reading-time">بديل مفتوح لـ <bdi dir="ltr">${esc(alternative)}</bdi></span>`:''}${quality?`<span>${quality}</span>`:''}</div>
        <h3 dir="auto"><button type="button" class="title-open" data-open="${esc(item.id)}">${titleMarkup(title)}</button></h3>
        ${summary?`<p dir="auto">${descriptionMarkup(summary)}</p>`:''}
        <div class="card-bottom"><span>${item.kind==='project'?getMetric(item):parent?`<bdi>${esc(parent.title)}</bdi>`:''}</span>
          <button type="button" class="bookmark" data-save="${esc(item.id)}" aria-label="حفظ: ${esc(item.title)}" aria-pressed="${saved}"><span class="nabd-icon nabd-icon--bookmark button-icon" aria-hidden="true"></span>${saved?'محفوظ':'حفظ'}</button>
        </div>
        <details class="card-preferences"><summary aria-label="تخصيص الموجز">تخصيص</summary>${item.category?`<button type="button" data-pin-topic="${esc(item.category)}" aria-pressed="${feedPrefs.pinned.includes(item.category)}">${feedPrefs.pinned.includes(item.category)?'إلغاء تثبيت الموضوع':'تثبيت الموضوع'}</button>`:''}${item.source?`<button type="button" data-mute-source="${esc(item.source)}">كتم المصدر</button>`:''}</details>
        ${item.kind==='project'&&!item.library?`<button type="button" class="compare-project" data-project-compare="${esc(item.id)}" aria-pressed="${projectComparison.has(item.id)}">${projectComparison.has(item.id)?'أزل من المقارنة':'قارن المشروع'}</button>`:''}
        ${item.kind==='project'||item.kind==='idea'?window.NabdPersonal?.markup(item)||'':''}
      </div></article>`;
  }
  const projectComparison=new Set();
  function compareProjects(){
    const items=[...projectComparison].map(id=>state.items.find(x=>x.id===id)).filter(Boolean);
    if(items.length<2){toast('اختر مشروعين على الأقل للمقارنة');return;}
    const dialog=document.createElement('dialog');dialog.className='project-compare';dialog.setAttribute('aria-labelledby','compare-title');
    dialog.innerHTML=`<h2 id="compare-title" tabindex="-1">مقارنة المشاريع</h2><div class="project-compare-grid">${items.map(x=>`<article><h3 dir="auto">${esc(x.title)}</h3><dl><dt>النجوم</dt><dd>${arNumber(x.stars||0)}</dd><dt>اللغة</dt><dd>${esc(x.language||'غير معلنة')}</dd><dt>الترخيص</dt><dd>${esc(x.license||'غير معلن')}</dd><dt>الاستخدام والملخص</dt><dd>${esc(x.description||'غير معلن')}</dd></dl></article>`).join('')}</div><button type="button" data-close-compare>إغلاق</button>`;
    document.body.append(dialog);dialog.querySelector('[data-close-compare]').onclick=()=>dialog.close();dialog.addEventListener('close',()=>dialog.remove(),{once:true});dialog.showModal();dialog.querySelector('#compare-title').focus({preventScroll:true});dialog.scrollTop=0;
  }
  function emptyState(view){
    if(view==='saved')return `<div class="empty empty-state"><svg class="empty-icon" viewBox="0 0 48 48" aria-hidden="true" focusable="false"><path d="M14 8h20a3 3 0 0 1 3 3v29l-13-8-13 8V11a3 3 0 0 1 3-3Z" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linejoin="round"/></svg><h3>لا شيء محفوظ بعد</h3><p>احفظ خبرًا أو مشروعًا أو فرصة بالضغط على «حفظ» لتعود إليه لاحقًا من أي جهاز في هذا المتصفح.</p><div class="empty-links"><a href="./">تصفّح الأخبار</a><a href="?section=projects">تصفّح المشاريع</a></div></div>`;
    return `<div class="empty empty-state"><img class="empty-art" src="./assets/icons/empty-search.svg" alt="" aria-hidden="true" width="120" height="96"><h3>لا توجد نتائج مطابقة</h3><p>جرّب كلمة أقصر، أو امسح التصفية لعرض كل العناصر، أو تصفّح قسمًا آخر.</p><div class="empty-links"><button type="button" class="text-button" data-clear-filters>مسح التصفية</button><a href="./">تصفّح الأخبار</a><a href="?section=projects">تصفّح المشاريع</a></div></div>`;
  }
  function countFilters(includeSearch=true){
    return [includeSearch&&!!state.q.trim(),state.days!=='all',state.period!==null,state.source!=='all',state.region!=='all',state.language!=='all',state.reviewedOnly,state.imagesOnly].filter(Boolean).length;
  }
  let notesOnly=false;
  function viewItems(){
    if(state.view===pendingStudies)return [];
    if(state.view==='saved')return allItems().filter(x=>notesOnly?window.NabdPersonal?.has(x.id):favoriteExists(x.id));
    if(state.view==='library')return state.library;
    const projects=state.items.filter(x=>x.kind==='project');
    if(state.view==='ideas')return makeIdeas(studiedItems());
    if(state.view==='religious')return makeReligionIdeas(studiedItems());
    if(state.view==='مفتوح المصدر')return projects;
    return state.items.filter(x=>x.kind==='news'&&(state.topic==='all'||x.category===state.topic||state.topic==='السعودية'&&x.region==='السعودية'));
  }
  function applyFilters(){
    const q=normalizeSearch(state.q).trim().split(/\s+/).filter(Boolean);
    const today=state.period===null?'':dayKey(new Date().toISOString());
    const cutoff=state.days==='all'?0:Date.now()-Number(state.days)*86400000;
    const items=viewItems().filter(x=>{
      const parent=x.kind==='idea'?projectById(x.parentId):null;
      const matchesExtra=()=>{
        if(state.view!=='saved'&&feedPrefs.muted.includes(x.source))return false;
        if(state.source!=='all'&&x.source!==state.source)return false;
        if(state.imagesOnly&&!verifiedMedia(x).length&&!safeUrl(x.image))return false;
        if(today&&(dayKey(x.publishedAt)!==today||detectSlot(x.publishedAt)!==state.period))return false;
        if(cutoff&&!(Date.parse(x.publishedAt)>=cutoff))return false;
        if(state.region!=='all'&&(x.region||parent?.region)!==state.region)return false;
        if(state.language!=='all'&&(x.language||parent?.language)!==state.language)return false;
        if(state.reviewedOnly&&!(parent?studyFor(parent).reviewed:editorialFor(x)||x.kind==='project'&&(editorialFor(x)?.hasStudy||studyFor(x).reviewed)))return false;
        if(!q.length)return true;
        const searchable=normalizeSearch([x.title,x.description,x.source,x.repo,x.language,x.parentName,x.originalTitle,x.originalDescription,...(x.topics||[])].filter(Boolean).join(' '));
        return q.every(term=>searchable.includes(term));
      };
      return matchesExtra();
    });
    const time=x=>Date.parse(x.publishedAt)||0;
    const score=x=>Number(x.score)||0;
    items.sort((a,b)=>Number(feedPrefs.pinned.includes(b.category))-Number(feedPrefs.pinned.includes(a.category))||(state.sort==='popular'?score(b)-score(a)||time(b)-time(a):time(b)-time(a)||score(b)-score(a)));
    state.filtered=items;
  }
  const sectionLabels={
    all:['أخبار التقنية','تابع أخبار التقنية والذكاء الاصطناعي من مصادرها.'],
    'مفتوح المصدر':['مشاريع مفتوحة المصدر','تصفّح المستودعات واكتشف كيف يمكنك البناء عليها.'],
    library:['مكتبة المشاريع','مستودعات مرجعية محفوظة خارج دورة الأخبار.'],
    ideas:['أفكار للمشاريع','دراسات مخصصة وقوالب استكشافية لمشاريع جديدة.'],
    religious:['استخدامات دينية','أفكار لتطبيق التقنية في مجالات تحتاج مصادر موثوقة ومراجعة بشرية.'],
    saved:['المحفوظات','عناصرك المحفوظة في هذا المتصفح.']
  };
  function setOptions(id,values,label,key){
    const options=[...new Set(values.filter(Boolean))].sort((a,b)=>a.localeCompare(b,'ar'));
    if(!options.includes(state[key]))state[key]='all';
    const select=$(id);
    select.replaceChildren(new Option(label,'all'),...options.map(value=>new Option(value,value)));
    select.value=state[key];
  }
  function updateFilterOptions(){
    const items=viewItems();
    setOptions('sourceFilter',items.map(x=>x.source),'جميع المصادر','source');
    setOptions('languageFilter',items.map(x=>x.language||projectById(x.parentId)?.language),'كل اللغات','language');
    $('languageField').hidden=$('languageFilter').options.length<2;
  }
  const savedNumber=new Intl.NumberFormat(NUMERALS);
  let displayedView;
  function render(){
    const active=document.activeElement;
    const key=active?.dataset.save?'save':active?.dataset.open?'open':null;
    applyFilters();
    $('compare-selected').hidden=state.view!=='مفتوح المصدر'||projectComparison.size===0;
    const board=$('personal-ideas-board'); if(board)board.hidden=state.view!=='ideas';
    const noteFilter=$('notes-filter'); if(noteFilter){noteFilter.hidden=state.view!=='saved';noteFilter.setAttribute('aria-pressed',String(notesOnly));}
    const [title,description]=sectionLabels[state.view];
    $('sectionTitle').textContent=title;
    $('sectionDescription').textContent=description;
    if(state.loaded&&state.view!==displayedView){
      displayedView=state.view;
      window.NabdMotion?.reveal([$('sectionTitle'),$('sectionDescription')]);
    }
    /* Reserve the chip row before the first render: it is part of the layout
       contract, and hiding/showing it after data arrives shifted the grid. */
    const topics=$('topics');
    topics.hidden=state.view!=='all';
    const periodField=$('periodField');
    periodField.hidden=state.view!=='all';
    /* Filters must be section aware: ideas and religious pages never carry a
       source image, so "بصور من المصدر" would only ever empty the grid. */
    const hasImages=['all','مفتوح المصدر','library','saved'].includes(state.view);
    $('imageOnly').closest('label').hidden=!hasImages;
    if(!hasImages&&state.imagesOnly){state.imagesOnly=false;$('imageOnly').checked=false;}
    document.querySelectorAll('[data-nav]').forEach(b=>{if(b.dataset.nav===state.view)b.setAttribute('aria-current','page');else b.removeAttribute('aria-current')});
    document.querySelectorAll('[data-topic],[data-layout]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.topic===state.topic||b.dataset.layout===state.layout)));
    $('feedGrid').classList.toggle('reading-list',state.layout==='list');
    /* Each section has its own card architecture, so the grid carries the
       section as a data attribute and the stylesheet keys off it. */
    $('feedGrid').dataset.section=state.view;
    const canRender=state.loaded||state.view==='library';
    /* The library arrives after the first paint on a cold load, so "nothing
       here" must not be claimed while its request is still open. Until it
       settles the grid shows shimmering skeletons, never "٠ نتيجة" and never
       the "لا توجد نتائج مطابقة" panel. */
    const libraryLoading=state.view==='library'&&libraryPending&&!state.library.length;
    const waiting=state.view===pendingStudies||libraryLoading;
    $('feedGrid').setAttribute('aria-busy',String((!canRender&&!feedUnavailable)||!!waiting));
    /* The hero and the digest own their stories, so the grid excludes them to
       avoid printing the same one twice on a screen. renderEdition() must run
       before this line: it is what rebuilds screenIds, and while it ran later
       the first render compared the grid against an empty set (duplicating the
       lead story) and every later render compared it against the *previous*
       pick set. A save then silently dropped the two stories whose hero slot
       had moved on, so the list looked like it jumped two places. Picking
       first makes the grid a pure function of the current pick set. */
    renderEdition();
    const visible=state.view==='all'&&state.topic==='all'&&countFilters()===0
      ? state.filtered.filter(item=>!screenIds.has(item.id))
      : state.filtered;
    const list=visible.slice(0,state.shown);
    $('resultSummary').textContent=canRender&&!waiting?`${arNumber(visible.length)} نتيجة · عرض ${arNumber(list.length)}`:'';
    const activeFilters=countFilters(false);
    $('filterCount').hidden=activeFilters===0;
    $('filterCount').textContent=arNumber(activeFilters);
    $('resetFilters').hidden=countFilters()===0&&state.topic==='all';
    if(canRender){
      if(waiting){
        $('feedGrid').innerHTML=skeletonGrid(state.view==='library'?'المكتبة':'الدراسات');
      }else if(state.view==='library'&&libraryUnavailable){
        $('feedGrid').innerHTML='<p class="empty">تعذّر تحميل المكتبة. استخدم زر فحص التحديثات لإعادة المحاولة.</p>';
      }else if(!list.length){
        $('feedGrid').innerHTML=emptyState(state.view);
      }else{
        $('feedGrid').innerHTML=list.map(renderCard).join('');
      }
    }else{
      const message=feedUnavailable?'تعذّر تحميل المحتوى. استخدم زر فحص التحديثات لإعادة المحاولة.':'جارٍ تحميل المحتوى…';
      $('feedGrid').innerHTML=`<p class="empty">${message}</p>`;
    }
    $('loadMore').hidden=!canRender||visible.length<=list.length;
    syncSavedCounter();
    if(canRender&&!waiting)window.NabdMotion?.watchCards?.($('feedGrid'),[state.view,state.topic,state.layout].join('/'));
    renderBrief();
    renderTicker();
    if(key&&!active.isConnected&&$('detailWrap').hidden){
      const replacement=[...document.querySelectorAll(`[data-${key}]`)].find(b=>b.dataset[key]===active.dataset[key]);
      (replacement||$('newsSection')).focus({preventScroll:true});
    }
  }
  function toggleSaved(id){
    if(favoriteExists(id)){for(const key of proposalKeys(id))state.saved.delete(key);toast('أُزيل من المحفوظات')}
    else if(state.saved.size<700){state.saved.add(id);toast('تمت الإضافة إلى المحفوظات','success')}
    else{toast('وصلت المحفوظات إلى الحد الأقصى');return}
    persistSaved();
    if(state.view==='saved')updateFilterOptions();
    render();
    return favoriteExists(id);
  }
  /* Reader sheet: the progress bar, the sticky section rail and Zen mode all
     read the same panel, so they are wired once per open rather than per item. */
  let sheetAbort=null;
  function readingTime(item){
    const entry=editorialFor(item)||{};
    const text=[item.title,item.description,entry.overview,entry.whyItMatters,entry.audience,entry.requirements,entry.quickStart,entry.limitations].filter(Boolean).join(' ');
    const minutes=Math.max(1,Math.ceil(text.trim().split(/\s+/).length/180));
    return minutes===1?'دقيقة قراءة':minutes===2?'دقيقتان قراءة':`${arNumber(minutes)} دقائق قراءة`;
  }
  function trackStreak(){
    const pill=$('reading-streak');if(!pill)return;
    const today=new Intl.DateTimeFormat('en-CA',{timeZone:'Asia/Riyadh',year:'numeric',month:'2-digit',day:'2-digit'}).format(new Date());
    try{
      const old=JSON.parse(localStorage.getItem('nabdh-streak-v1')||'null');
      const distance=old?.date?Math.round((Date.parse(today+'T00:00:00Z')-Date.parse(old.date+'T00:00:00Z'))/86400000):Infinity;
      const count=distance===0?old.count:distance===1?(old.count||0)+1:1;
      localStorage.setItem('nabdh-streak-v1',JSON.stringify({date:today,count}));
      pill.textContent=`سلسلة ${arNumber(count)} ${count===1?'يوم':count===2?'يومين':'أيام'}`;pill.hidden=false;
      if(distance===1)window.NabdMotion?.ringBurst?.(pill);
    }catch{};
  }
  async function copyDigest(event){
    const headlines=state.items.filter(x=>x.kind==='news'&&!feedPrefs.muted.includes(x.source)&&Date.parse(x.publishedAt)<=Date.now()).sort((a,b)=>Date.parse(b.publishedAt)-Date.parse(a.publishedAt)).slice(0,5);
    const {registrationState,timestamp}=await import('./opportunities/model.mjs');
    const opportunities=state.opportunities.filter(x=>['open','soon','today'].includes(registrationState(x,Date.now()))&&timestamp(x.registrationDeadline,true)>Date.now()).sort((a,b)=>timestamp(a.registrationDeadline,true)-timestamp(b.registrationDeadline,true)).slice(0,2);
    const lines=['موجز اليوم من نَبض','','أبرز الأخبار',...headlines.map(x=>`- ${displayTitle(x)} — ${x.url}`),'','فرص سعودية',...opportunities.map(x=>`- ${x.titleAr} — آخر التسجيل ${dateTime(x.registrationDeadline)} — ${x.officialUrl}`)];
    const value=lines.join('\n');let ok=false;try{await navigator.clipboard.writeText(value);ok=true}catch{ok=legacyCopy(value)}
    if(ok){window.NabdMotion?.confirm?.(event.currentTarget);toast('تم نسخ موجز اليوم','success')}else toast('تعذّر نسخ الموجز');
  }
  function initReaderSheet(){
    const panel=document.querySelector('.detail-panel');
    const body=$('detailContent');
    const fill=$('detailProgressFill');
    const rail=$('readerRail');
    if(!panel||!body)return;
    sheetAbort?.abort();
    sheetAbort=new AbortController();
    const signal=sheetAbort.signal;

    /* Section rail: every renderable heading becomes a chip. The current chip is
       the last heading whose top has passed the reading line. */
    const headings=[...body.querySelectorAll('h3')].filter(h=>h.textContent.trim());
    rail.replaceChildren();
    headings.forEach((heading,index)=>{
      if(!heading.id)heading.id='reader-section-'+index;
      const link=document.createElement('a');
      link.href='#'+heading.id;
      link.textContent=heading.textContent.trim().slice(0,26);
      link.addEventListener('click',event=>{
        event.preventDefault();
        heading.scrollIntoView({behavior:'smooth',block:'start'});
        heading.setAttribute('tabindex','-1');
        heading.focus({preventScroll:true});
      },{signal});
      rail.append(link);
    });

    const progress=()=>{
      const max=body.scrollHeight-body.clientHeight;
      const done=max>8?Math.min(1,Math.max(0,body.scrollTop/max)):0;
      if(fill)fill.style.transform=`scaleX(${done.toFixed(3)})`;
      /* The rail highlight follows the same scroll position. */
      const line=body.getBoundingClientRect().top+96;
      let current=-1;
      headings.forEach((heading,index)=>{if(heading.getBoundingClientRect().top<=line)current=index;});
      [...rail.children].forEach((link,index)=>link.setAttribute('aria-current',String(index===current)));
    };
    body.addEventListener('scroll',progress,{passive:true,signal});
    progress();
  }
  function toggleZen(force){
    const panel=document.querySelector('.detail-panel');
    const button=$('zenToggle');
    if(!panel||!button)return;
    const next=typeof force==='boolean'?force:panel.dataset.zen!=='true';
    panel.dataset.zen=String(next);
    button.setAttribute('aria-pressed',String(next));
    button.textContent=next?'وضع التركيز مفعّل':'وضع التركيز';
  }
  function openDetail(id){
    let item=state.items.find(x=>x.id===id) || state.library.find(x=>x.id===id);
    if(!item&&/^(idea|religious):/.test(id))item=allItems().find(x=>x.id===id);
    if(!item&&id.startsWith('proposal:')){const target=proposalTarget(id);if(target){if($('detailWrap').hidden)state.lastActive=document.activeElement;showProposal(target.parent,target.type,target.index);return true;}}
    if(!item)return false;
    if($('detailWrap').hidden)state.lastActive=document.activeElement;
    history.replaceState(null,'','#item='+encodeURIComponent(id));
    if(item.kind==='idea' && item.parentId){const parent=projectById(item.parentId);if(parent){showProposal(parent,item.proposalType,item.proposalIndex);return true;}}
    const isIdea=item.kind==='idea',isProj=item.kind==='project',url=safeUrl(item.url);
    /* main added editorial studies for news items as well as projects, so the
       study panel opens for either; the spec bar below stays project-only, with
       its drawn star icon and LTR-isolated figure. */
    const editorial=editorialFor(item);
    const hasStudy=editorial&&['improvements','spinoffs','religious'].some(k=>Array.isArray(editorial[k])&&editorial[k].length>0);
    const ideas=(isProj||hasStudy)?studyFor(item):null;
    const spec=isProj?`<div class="project-specs"><div><span>النجوم</span><b><span class="nabd-icon nabd-icon--star inline-icon" aria-hidden="true"></span> <bdi dir="ltr">${arNumber(item.stars)}</bdi></b></div><div><span>لغة البرمجة</span><b>${esc(item.language||'غير محدد')}</b></div><div><span>الرخصة</span><b>${esc(item.license||'غير محدد')}</b></div></div>`:'';
    const choices=mediaChoices(item);
    const gallery=choices.length>1?choices.map((choice,i)=>`<button type="button" data-gallery="${i}" aria-label="عرض صورة ${i+1}: ${esc(choice.caption)}"><img src="${esc(choice.src)}" loading="lazy" alt="${esc(choice.alt)}" referrerpolicy="no-referrer"></button>`).join(''):'';
    const translation=!isProj&&!isIdea&&url?`<a class="translate-link" href="https://translate.google.com/translate?sl=auto&tl=ar&u=${encodeURIComponent(url)}" target="_blank" rel="noopener noreferrer">اقرأ المصدر بترجمة عربية آلية</a>`:'';
    const lists=ideas&&!item.library?`<section class="research-context"><strong><span class="nabd-icon ${ideas.reviewed?'nabd-icon--dot':'nabd-icon--pending'} inline-icon" aria-hidden="true"></span> ${ideas.reviewed?'مقترحات خاصة بالمشروع':'مقترحات تحتاج تدقيق المستودع'}</strong><p>${esc(ideas.summary)}</p><small>${esc(ideas.verified)}</small></section>
    ${[['improvements','تطويرات للمشروع نفسه'],['spinoffs','مشاريع جديدة مستقلة'],['religious','استخدامات دينية نافعة']].map(([type,heading])=>`<section class="detail-section" id="study-${type}" data-reader-title="${heading}"><h3>${heading} <span class="count">${ideas[type]?.length||0}</span></h3><p class="detail-note">${type==='religious'?'أي نقل ديني يحتاج مصدرًا معتمدًا ومراجعة بشرية، ولا يُولد النص الشرعي آليًا.':'افتح المقترح لقراءة الخطوات والمصادر وحدود المراجعة.'}</p><div class="study-grid">${(ideas[type]||[]).map((idea,i)=>`<button type="button" class="study-entry" data-proposal-type="${type}" data-proposal-index="${i}"><span class="study-serial" hidden>${i+1}</span><span class="study-entry-copy"><b>${esc(idea.title)}</b><small>${esc(trimmed(idea.problem,125))}</small></span></button>`).join('')}</div></section>`).join('')}`:'';
    $('detailContent').innerHTML=`<div class="detail-heading"><span class="detail-kind">${esc(label(item))}</span> <span class="reading-time">${readingTime(item)}</span><h2 id="detailTitle" dir="${hasArabic(item.title)?'rtl':'ltr'}">${titleMarkup(displayTitle(item))}</h2><div class="detail-submeta"><span>${esc(item.source)}</span><span>•</span><span>${esc(dateTime(item.publishedAt,true))}</span>${isProj?`<span>•</span><span>${item.library?'تاريخ فحص البيانات':'آخر نشاط للمستودع'}</span>`:''}</div><p>${descriptionMarkup(item.description)}</p></div><div class="detail-links" data-reader-title="المصدر والحفظ">${url?`<a href="${esc(url)}" target="_blank" rel="noopener noreferrer">${isIdea?'افتح المشروع الملهم':isProj?'افتح المستودع على GitHub':'اقرأ الخبر من المصدر'}</a>`:''}${translation}<button type="button" id="shareItem">نسخ رابط التفاصيل</button><button type="button" id="shareCard">مشاركة كبطاقة</button><button type="button" id="saveInside" aria-pressed="${favoriteExists(item.id)}"><span class="nabd-icon nabd-icon--bookmark button-icon" aria-hidden="true"></span>${favoriteExists(item.id)?'محفوظ':'احفظ للقراءة لاحقًا'}</button></div>${getCover(gallery&&!safeUrl(item.image)?{...item,image:item.gallery.find(safeUrl)}:item,true)}${gallery?`<div class="gallery-strip">${gallery}</div>`:''}${spec}${item.library?`<section class="editorial-context" data-reader-title="المكتبة"><span class="quality-label">${item.archived?'مستودع مؤرشف':'بيانات وصفية'}</span><h3>لماذا يوجد في المكتبة؟</h3><p>${esc(libraryRationale(item))}</p><h3>مسار استكشاف مقترح</h3><p>${esc(item.buildSuggestion)}</p><p>لم تُراجع تعليمات التشغيل أو الترخيص تفصيليًا. راجع المصدر الرسمي قبل الاستخدام. لا يُعد تاريخ فحص البيانات تاريخ إصدار أو نشاط للمشروع.</p></section>`:`<div id="news-editorial" aria-live="polite" data-reader-title="الشرح">${renderEditorial(item)}</div>`}<section class="detail-section" data-reader-title="الأهمية والتأثير"><h3>${isIdea?'لماذا يمكن بناء هذه الفكرة؟':'الأهمية والتأثير'}</h3><p>${esc(impactText(item))}</p></section>${lists}${window.NabdPersonal?.markup(item,true)||''}<p class="detail-disclaimer">${isIdea?'هذه فكرة مقترحة وليست منتجًا منشورًا.':'العناوين والأوصاف مأخوذة من مصادر عامة. '}المؤشر الرائج تقريبي، والصور تظهر فقط عند توفرها في المصادر، وليست ضمانًا لصورة المنتج أو المشروع.</p>`;
    window.NabdMotion?.outlineReader?.($('detailContent'));
    initReaderSheet();
    $('overlay').hidden=false;$('detailWrap').hidden=false;document.querySelector('.app-shell').inert=true;document.body.classList.add('body-locked');document.querySelector('.detail-panel').scrollTop=0;$('closeDetail').focus();
    $('detailContent').querySelectorAll('[data-gallery]').forEach(b=>b.addEventListener('click',()=>{const choice=choices[+b.dataset.gallery],img=$('detailContent').querySelector('.detail-picture img');if(img&&choice){img.hidden=false;img.alt=choice.alt;img.src=choice.src;const figure=img.closest('figure');figure.classList.remove('has-avatar');const caption=figure.querySelector('figcaption');caption.textContent=choice.caption;if(choice.rights){const a=document.createElement('a');a.href=choice.rights;a.target='_blank';a.rel='noopener noreferrer';a.textContent=' حقوق الاستخدام';caption.append(a);}}}));
    $('shareItem').addEventListener('click',copyDetailLink);
    $('shareCard').addEventListener('click',()=>window.NabdShareCard.open({title:displayTitle(item),category:label(item),source:item.source}));
    $('saveInside').addEventListener('click',event=>{
      const control=event.currentTarget,saved=toggleSaved(item.id);
      control.replaceChildren(...saveButtonContent(saved,'احفظ للقراءة لاحقًا','محفوظ'));
      control.setAttribute('aria-pressed',String(!!saved));
      if(saved)window.NabdMotion?.confirm?.(control);
    });
    $('detailContent').querySelectorAll('[data-proposal-type]').forEach(b=>b.addEventListener('click',()=>showProposal(item,b.dataset.proposalType,+b.dataset.proposalIndex)));
    return true;
  }
  /* The async clipboard rejects without a user gesture, on an insecure origin,
     or when the permission is simply denied — all common in the field. A
     selection-based copy is the fallback that still puts the URL on the
     clipboard, so the success toast is not lost to a permission prompt. */
  function legacyCopy(text){
    const scratch=document.createElement('textarea');
    scratch.value=text;
    scratch.setAttribute('readonly','');
    scratch.style.cssText='position:fixed;inset-block-start:-1000px;inset-inline-start:-1000px;opacity:0';
    document.body.append(scratch);
    scratch.select();
    let ok=false;
    try{ok=document.execCommand('copy')}catch{ok=false}
    scratch.remove();
    return ok;
  }
  async function copyDetailLink(event){
    const control=event.currentTarget;
    let copied=false;
    try{await navigator.clipboard.writeText(location.href);copied=true}
    catch{copied=legacyCopy(location.href)}
    if(!copied){toast('يمكنك نسخ الرابط من شريط العنوان');return}
    window.NabdMotion?.copied?.(control);
    toast('تم نسخ رابط التفاصيل','success');
  }
  function showProposal(project,type,index){
    const report=studyFor(project);const idea=(report[type]||[])[index];if(!idea)return;
    const links=(idea.sources||[]).filter(x=>safeUrl(x.url)).map(x=>`<a href="${esc(safeUrl(x.url))}" target="_blank" rel="noopener noreferrer">${esc(x.title)}</a>`).join('');
    const steps=(idea.steps||[]).map(x=>`<li>${esc(x)}</li>`).join('');
    const proposalId=`proposal:${project.id}:${type}:${idea.proposalId||index}`;
    const noteId=type==='spinoffs'?`idea:${project.id}:${index}`:type==='religious'?`religious:${project.id}:${index}`:proposalId;
    history.replaceState(null,'','#item='+encodeURIComponent(proposalId));
    $('detailContent').innerHTML=`<div class="proposal-detail">
      <button type="button" class="proposal-back" id="backToProject">العودة إلى مشروع ${esc(project.title)}</button>
      <div class="proposal-header"><span>${esc(religiousLabels[type])} · ${index+1}/${report[type].length}</span><h2 id="detailTitle" dir="${hasArabic(idea.title)?'rtl':'ltr'}">${titleMarkup(idea.title)}</h2><p>${esc(idea.problem)}</p></div>
      <div class="proposal-status ${report.reviewed?'verified':'exploratory'}">${report.reviewed?'مقترح خاص بالمشروع؛ راجع نطاق المراجعة أدناه':'دراسة استكشافية غير مدققة على مستوى الكود'}</div>
      <div class="proposal-columns" data-reader-title="تفاصيل المقترح"><section class="proposal-box"><h3>المشكلة والمستخدم المستفيد</h3><p>${esc(idea.problem)}</p></section><section class="proposal-box"><h3>الحل والنسخة الأولية MVP</h3><p>${esc(idea.approach)}</p></section>
      <section class="proposal-box"><h3>التقنيات والاعتماديات</h3><p>${esc(idea.stack)}</p></section><section class="proposal-box"><h3>مؤشر نجاح قابل للتحقق</h3><p>${esc(idea.metric)}</p></section>
      <section class="proposal-box"><h3>الصعوبة وتقدير الجهد</h3><p>${esc(idea.difficulty)}</p></section><section class="proposal-box"><h3>المخاطر والقيود</h3><p>${esc(idea.risks)}</p></section></div>
      <section class="proposal-steps" data-reader-title="خطوات التنفيذ"><h3>خطة بدء التنفيذ والاختبار</h3><ol>${steps}</ol></section>
      <section class="proposal-evidence" data-reader-title="المصادر"><h3>ما الذي تحققنا منه؟</h3><p>${esc(idea.confidence||report.verified)}</p><div class="proposal-links">${links}</div></section>
      ${type==='religious'?'<p class="religious-note">تنبيه: لا يُعد هذا المقترح فتوى، ولا يجوز اعتبار استنتاج نموذج ذكاء اصطناعي توثيقًا شرعيًا. اعرض النص الأصلي ومصدره وتحقق من حقوق استخدامه واستعن بمختص عند الحاجة.</p>':''}
      ${window.NabdPersonal?.markup({id:noteId,title:idea.title,kind:'idea'},true)||''}
      <div class="proposal-bottom"><button type="button" id="shareProposal">نسخ رابط الدراسة</button><button type="button" id="saveProposal" aria-pressed="${favoriteExists(proposalId)}"><span class="nabd-icon nabd-icon--bookmark button-icon" aria-hidden="true"></span>${favoriteExists(proposalId)?'الفكرة محفوظة':'حفظ هذه الفكرة'}</button><a href="${esc(safeUrl(project.url))}" target="_blank" rel="noopener noreferrer">مستودع المشروع الملهم</a></div></div>`;
    window.NabdMotion?.outlineReader?.($('detailContent'));
    $('overlay').hidden=false;$('detailWrap').hidden=false;document.querySelector('.app-shell').inert=true;document.body.classList.add('body-locked');
    document.querySelector('.detail-panel').scrollTop=0;$('closeDetail').focus();
    $('backToProject').addEventListener('click',()=>{openDetail(project.id);const button=$(`study-${type}`)?.querySelector(`[data-proposal-index="${index}"]`);if(button)button.focus();});
    $('shareProposal').addEventListener('click',copyDetailLink);
    $('saveProposal').addEventListener('click',event=>{
      const control=event.currentTarget,saved=toggleSaved(proposalId);
      control.replaceChildren(...saveButtonContent(saved,'حفظ هذه الفكرة','الفكرة محفوظة'));
      control.setAttribute('aria-pressed',String(!!saved));
      if(saved)window.NabdMotion?.confirm?.(control);
    });
  }
  function closeDetail(){
    toggleZen(false);
    detailRequest++;
    if($('detailWrap').hidden)return;
    history.replaceState(null,'',location.pathname+location.search);
    $('overlay').hidden=$('detailWrap').hidden=true;
    document.querySelector('.app-shell').inert=false;
    document.body.classList.remove('body-locked');
    $('detailContent').replaceChildren();
    window.NabdMotion?.outlineReader?.($('detailContent'));
    const target=state.lastActive;
    const replacement=target?.dataset.open&&[...document.querySelectorAll('[data-open]')].find(b=>b.dataset.open===target.dataset.open);
    (target?.isConnected&&target!==document.body?target:replacement||$('newsSection')).focus({preventScroll:true});
  }
  let pendingStudies=null;
  async function setView(view,focus=true,updateUrl=true){
    if(view!==state.view){
      const previousView=state.view;
      if(updateUrl&&location.protocol!=='file:'){
        const url=new URL(location.href);
        const slug=viewSlugs.get(view);
        if(slug)url.searchParams.set('section',slug);else url.searchParams.delete('section');
        url.hash='';
        history.pushState(null,'',url);
      }
      state.view=view;
      const usesStudies=['ideas','religious'].includes(view)||
        (view==='saved'&&[...state.saved].some(id=>/^(idea|religious|proposal):/.test(id)));
      pendingStudies=usesStudies&&(!fullEditorial||researchRequest)?view:null;
      resetFilters();
      updateFilterOptions();
      render();
      window.NabdMotion?.sectionSwitch?.(previousView,view);
      /* A section change is a new page of content: leaving the reader parked
         half-way down the previous one is disorienting, and on a short section
         it left them staring at the footer. Respect the motion preference. */
      try{window.scrollTo({top:0,behavior:'instant'})}catch{window.scrollTo(0,0)}
    }
    if(focus)$('newsSection').focus({preventScroll:true});
    if(pendingStudies!==view)return;
    await Promise.all([loadFullEditorial(),researchRequest]);
    if(pendingStudies===view){
      pendingStudies=null;
      renderCurrentContent();
    }
  }
  async function readJson(file,tag){
    const inline=$(tag);
    if(inline)return JSON.parse(inline.textContent);
    if(window.NabdSnapshots)return window.NabdSnapshots.get(file);
    const response=await fetch('./data/'+file+'.json',{cache:'no-cache',signal:globalThis.AbortSignal?.timeout?.(15000)});
    if(!response.ok)throw Error('HTTP '+response.status);
    return response.json();
  }
  async function optionalJson(file,fallback){
    try{return await readJson(file,'bootstrap'+file[0].toUpperCase()+file.slice(1))}
    catch{return fallback}
  }
  let fullEditorial=false, fullRequest=null;
  async function loadFullEditorial(refresh=false){
    if(fullEditorial&&!refresh)return;
    fullRequest??=optionalJson('editorial',null).then(data=>{
      if(data?.items){state.editorial=data;detailEntries.clear();studyCache.clear();fullEditorial=true;}
    }).finally(()=>{fullRequest=null;});
    await fullRequest;
  }
  async function loadDetailEditorial(item){
    if(!item||fullEditorial)return;
    if(!editorialFor(item))await indexRequest;
    if(!editorialFor(item)||detailEntries.has(item.id))return;
    try{
      const entry=await window.NabdSnapshots?.detail(item.id,item.url);
      if(entry){detailEntries.set(item.id,entry);studyCache.delete(item.id);return;}
    }catch(error){console.warn('Lightweight detail unavailable',error);}
    await loadFullEditorial();
  }
  let detailRequest=0;
  async function requestDetail(id){
    const ticket=++detailRequest;
    const direct=state.items.find(item=>item.id===id);
    if(direct?.kind==='news'){
      const opened=openDetail(id);
      const editorial=$('news-editorial');
      mediaRequest?.then(()=>{
        if(ticket!==detailRequest||!opened||!verifiedMedia(direct).length)return;
        const cover=$('detailContent').querySelector('.detail-picture');
        if(cover)cover.outerHTML=getCover(direct,true);
        else $('detailContent').querySelector('.detail-links')?.insertAdjacentHTML('afterend',getCover(direct,true));
      });
      if(opened&&editorial&&!fullEditorial&&(indexRequest||editorialFor(direct))){
        editorial.textContent='جارٍ تحميل الشرح المخصص…';
        if(!editorialFor(direct))await indexRequest;
        if(editorialFor(direct))await loadDetailEditorial(direct);
        if(ticket===detailRequest&&editorial.isConnected){
          editorial.innerHTML=renderEditorial(direct);
          openDetail(id);
        }
      }
      return opened;
    }
    if(id.startsWith('library:'))await libraryRequest;
    else{
      const parent=direct||projectById(id.split(':')[1]);
      if(!parent||!editorialFor(parent))await indexRequest;
      if(parent)await loadDetailEditorial(parent);
      else await loadFullEditorial();
      await researchRequest;
      await mediaRequest;
    }
    if(ticket!==detailRequest)return true;
    return openDetail(id);
  }

  let mediaRequest=null;
  let rawFeed=[], indexRequest=null, libraryRequest=null, researchRequest=null, healthRequest=null;
  let libraryUnavailable=false;
  /* Stays true from the first attempt until the library payload has been
     applied. `libraryRequest` alone is useless here: its finally clause nulls it
     before the render that needs to know the data is still missing. */
  let libraryPending=true;
  function renderCurrentContent(){
    if(!state.loaded&&state.view!=='library')return;
    updateFilterOptions();
    render();
  }
  function applyEditorialTitles(){
    state.items=rawFeed.map(item=>{
      const entry=editorialFor(item);
      return entry?{...item,originalTitle:item.title,originalDescription:item.description,
        title:entry.titleAr||item.title,description:entry.summaryAr||item.description}:item;
    });
    studyCache.clear();
  }
  function loadSupplementalData(){
    optionalJson('opportunities',null).then(data=>{if(Array.isArray(data?.items)){state.opportunities=data.items;renderTicker();}});
    mediaRequest??=optionalJson('media',state.media).then(data=>{if(data?.items){state.media=data;renderCurrentContent();}}).finally(()=>{mediaRequest=null;});
    /* Bootstrap data already carries the titles, so the full editorial file is
       only fetched when a Reader actually asks for a body. */
    indexRequest??=(fullEditorial||$('bootstrapEditorial')?Promise.resolve():
      optionalJson('editorial-index',null).then(data=>{
        if(data?.items&&!fullEditorial)state.editorial=data;
      })).then(()=>{
      applyEditorialTitles();
      renderCurrentContent();
    }).finally(()=>{indexRequest=null;});
    libraryRequest??=optionalJson('library',null).then(data=>{
      libraryUnavailable=!Array.isArray(data?.entries);
      libraryPending=false;
      if(!libraryUnavailable){
        alternatives.clear();
        for(const entry of data.entries)for(const alt of entry.alternatives||[])if(typeof alt.repository==='string' && !alternatives.has(alt.repository.toLowerCase()))alternatives.set(alt.repository.toLowerCase(),entry.repository);
        state.library=data.entries.filter(entry=>safeUrl(entry?.url)&&typeof entry.repository==='string').map(entry=>({
          id:'library:'+entry.repository.toLowerCase(),kind:'project',library:true,title:entry.repository.split('/').pop(),
          repo:entry.repository,url:entry.url,description:entry.overviewShort||entry.repository,
          buildSuggestion:entry.proposedResearchOrBuild||'راجع التوثيق الرسمي',source:'مكتبة نبض',region:'عالمي',
          category:entry.category,stars:entry.starsMeasured||0,score:100-(entry.priority||0),
          license:entry.licenseApiValue==='NOASSERTION'?'يحتاج تحققًا':entry.licenseApiValue,
          language:entry.language||'غير محدد',
          publishedAt:entry.metricCapturedAt,image:'',archived:!!entry.archived
        }));
      }
    }).catch(()=>{libraryPending=false;}).finally(()=>{
      libraryRequest=null;
      if(['library','saved','مفتوح المصدر'].includes(state.view))renderCurrentContent();
    });
    {
      researchRequest??=optionalJson('research',null).then(data=>{
        state.research=data;
        studyCache.clear();
      }).finally(()=>{
        researchRequest=null;
        if(['ideas','religious','saved','مفتوح المصدر'].includes(state.view))renderCurrentContent();
      });
    }
    healthRequest??=optionalJson('status',state.health).then(health=>{
      state.health=health;
      if(health?.lastSuccessfulAt)state.generatedAt=health.lastSuccessfulAt;
      if(state.loaded)renderHealth();
    }).finally(()=>{healthRequest=null;});
  }
  let fetching=false, feedUnavailable=false;
  async function fetchFeed(notify=false){
    if(fetching)return;fetching=true;$('refreshButton').disabled=true;$('refreshButton').textContent='جارٍ الفحص…';
    if(!state.loaded&&notify){
      feedUnavailable=false;
      render();
      editionMessage('جارٍ تحميل الخبر الرئيسي…');
    }
    try{
      if(!$('bootstrapData')&&window.NabdSnapshots){
        await window.NabdSnapshots.refresh();
        const version=window.NabdSnapshots.fileVersion('editorial');
        if(!version||version!==editorialVersion){detailEntries.clear();studyCache.clear();editorialVersion=version;}
      }
      const feedRequest=readJson('feed','bootstrapData');
      loadSupplementalData();
      const data=await feedRequest;
      if(!Array.isArray(data.items))throw Error('Invalid feed');
      rawFeed=data.items.filter(item=>item&&['news','project'].includes(item.kind)&&
        typeof item.id==='string'&&typeof item.title==='string'&&safeUrl(item.url));
      applyEditorialTitles();
      state.generatedAt=state.health?.lastSuccessfulAt||data.generatedAt;
      state.demo=!!data.seedData;
      state.loaded=true;
      renderHealth();
      renderCurrentContent();
      const deepId=new URLSearchParams(location.hash.slice(1)).get('item');
      if(deepId&&$('detailWrap').hidden)requestDetail(deepId).then(opened=>{
        if(!opened&&new URLSearchParams(location.hash.slice(1)).get('item')===deepId)toast('هذا العنصر غير متاح في المحتوى الحالي');
      });
      if(notify)toast(state.demo?'تم تحميل البيانات الأولية':'تم فحص آخر البيانات المنشورة');
    }catch(e){
      console.error('Feed load failed:',e);
      if(!state.loaded){
        feedUnavailable=true;
        render();
        editionMessage('تعذّر تحميل الخبر الرئيسي.');
      }
      $('freshnessMessage').textContent='تعذر فحص التحديث؛ نحتفظ بآخر محتوى محمّل إن توفر.';
      toast('تعذّر تحديث الأخبار حاليًا');
    }finally{fetching=false;$('refreshButton').disabled=false;$('refreshButton').textContent='فحص التحديثات';lastFetch=Date.now()}
  }
  function clearFilters(){
    resetFilters();
    updateFilterOptions();
    render();
    $('searchInput').focus();
  }
  function bind(){
    trackStreak();renderFeedPrefs();
    $('feed-preferences-reset').addEventListener('click',()=>{feedPrefs={pinned:[],muted:[]};writeFeedPrefs()});
    window.addEventListener('storage',event=>{if(event.key===PREFS_KEY){feedPrefs=readFeedPrefs();renderFeedPrefs();render();}});
    $('copy-digest').addEventListener('click',copyDigest);
    const dock=document.querySelector('.reader-dock');
    if(matchMedia('(hover:hover) and (pointer:fine) and (prefers-reduced-motion:no-preference)').matches){dock.addEventListener('pointermove',event=>{if(document.documentElement.dataset.motion==='off')return;for(const button of dock.querySelectorAll('button')){const box=button.getBoundingClientRect(),distance=Math.abs(event.clientX-(box.left+box.width/2));button.style.setProperty('--dock-scale',String(1+0.1*Math.max(0,1-distance/100)));}});dock.addEventListener('pointerleave',()=>dock.querySelectorAll('button').forEach(button=>button.style.removeProperty('--dock-scale')));}
    dock.addEventListener('click',event=>{
      const action=event.target.closest('[data-dock]')?.dataset.dock;if(!action)return;
      const targets={save:'#saveInside',notes:'#detailContent [data-note-toggle]',link:'#shareItem',card:'#shareCard',zen:'#zenToggle'};
      const target=document.querySelector(targets[action]);if(!target){toast('هذا الإجراء غير متاح لهذا العنصر');return;}
      target.click();window.NabdMotion?.ringBurst?.(event.target);
    });
    const top=$('back-to-top'),ring=top.querySelector('.progress-ring');let scrolling=false;
    function updateTop(){scrolling=false;const max=document.documentElement.scrollHeight-innerHeight;const progress=max>0?Math.max(0,Math.min(100,100*scrollY/max)):0;top.hidden=scrollY<400;if(!(CSS.supports('animation-timeline: scroll()')&&CSS.supports('animation-range: 0% 100%')))ring.style.strokeDashoffset=String(100-progress);}
    window.addEventListener('scroll',()=>{if(!scrolling){scrolling=true;requestAnimationFrame(updateTop)}},{passive:true});
    top.addEventListener('click',()=>window.scrollTo({top:0,behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'auto':'smooth'}));updateTop();
    $('compare-selected').addEventListener('click',compareProjects);
    try{
      const preference=localStorage.getItem('nabdh-layout');
      if(['grid','list'].includes(preference))state.layout=preference;
    }catch{}
    $('brandHome').addEventListener('click',e=>{e.preventDefault();setView('all',false);clearFilters();window.scrollTo(0,0)});
    $('edition-overview')?.addEventListener('click',event=>{
      if(!event.target.closest('[data-return-overview]'))return;
      event.preventDefault();
      clearFilters();
      if(state.view!=='all')setView('all',false);
      render();
      window.scrollTo({top:0,behavior:'smooth'});
    });
    for(const link of document.querySelectorAll('[data-nav]'))link.addEventListener('click',event=>{
      if(event.metaKey||event.ctrlKey||event.shiftKey||event.altKey||event.button!==0)return;
      if(viewSlugs.has(link.dataset.nav)){event.preventDefault();setView(link.dataset.nav);}
    });
    for(const button of document.querySelectorAll('[data-topic]'))button.addEventListener('click',()=>{
      state.topic=button.dataset.topic;
      state.shown=15;
      updateFilterOptions();
      render();
      window.NabdMotion?.reveal?.([$('sectionTitle')]);
    });
    for(const button of document.querySelectorAll('[data-layout]'))button.addEventListener('click',()=>{
      const positions=window.NabdMotion?.captureCards?.($('feedGrid'));
      state.layout=button.dataset.layout;
      try{localStorage.setItem('nabdh-layout',state.layout)}catch{}
      render();
      window.NabdMotion?.moveCards?.($('feedGrid'),positions);
      window.NabdMotion?.refreshNav?.(document);
    });
    for(const [id,key] of [['sourceFilter','source'],['dateFilter','days'],['regionFilter','region'],['languageFilter','language'],['sortSelect','sort'],['periodFilter','period'],['reviewedFilter','reviewedOnly'],['imageOnly','imagesOnly']]){
      $(id).addEventListener('change',e=>{
        const {value,checked,type}=e.target;
        state[key]=key==='period'?(value==='all'?null:Number(value)):type==='checkbox'?checked:value;
        state.shown=15;
        render();
      });
    }
    $('resetFilters').addEventListener('click',clearFilters);
    let searchTimer;
    $('searchInput').addEventListener('input',e=>{
      state.q=e.target.value;
      clearTimeout(searchTimer);
      searchTimer=setTimeout(()=>{state.shown=15;render()},150);
    });
    $('edition-digest-toggle').addEventListener('click',event=>{
      const stories=$('edition-stories'),expanded=event.currentTarget.getAttribute('aria-expanded')!=='true';
      event.currentTarget.setAttribute('aria-expanded',String(expanded));
      stories.hidden=!expanded;
      if(expanded)window.NabdMotion?.reveal?.(stories.children);
    });
    $('loadMore').addEventListener('click',()=>{
      const firstNew=state.shown;
      state.shown=Math.min(state.shown+10, 50);
      render();
      $('feedGrid').querySelectorAll('[data-open]')[firstNew]?.focus();
    });
    $('exploreProjects').addEventListener('click',()=>setView('مفتوح المصدر'));
    $('refreshButton').addEventListener('click',()=>fetchFeed(true));
    $('overlay').addEventListener('click',closeDetail);
    $('closeDetail').addEventListener('click',closeDetail);
    $('zenToggle')?.addEventListener('click',()=>toggleZen());
    document.addEventListener('click',e=>{
      const pin=e.target.closest('[data-pin-topic]'),mute=e.target.closest('[data-mute-source]');
      if(pin){const topic=pin.dataset.pinTopic;feedPrefs.pinned=feedPrefs.pinned.includes(topic)?feedPrefs.pinned.filter(x=>x!==topic):[...feedPrefs.pinned,topic];writeFeedPrefs();return;}
      if(mute){if(!feedPrefs.muted.includes(mute.dataset.muteSource))feedPrefs.muted.push(mute.dataset.muteSource);writeFeedPrefs();return;}
      const compare=e.target.closest('[data-project-compare]');
      if(compare){const id=compare.dataset.projectCompare;if(projectComparison.has(id))projectComparison.delete(id);else if(projectComparison.size<3)projectComparison.add(id);else {toast('يمكن مقارنة ثلاثة مشاريع كحد أقصى');return;}compare.setAttribute('aria-pressed',String(projectComparison.has(id)));compare.textContent=projectComparison.has(id)?'أزل من المقارنة':'قارن المشروع';$('compare-selected').hidden=projectComparison.size===0;$('compare-selected').textContent=`قارن المشاريع (${arNumber(projectComparison.size)})`;return;}
      if(e.target.closest('#notes-filter')){notesOnly=!notesOnly;state.shown=15;render();if(notesOnly&&!fullEditorial)loadFullEditorial().then(()=>{if(notesOnly&&state.view==='saved'){updateFilterOptions();render();}});return;}
      if(e.target.closest('.personal-note'))return;
      if(e.target.closest('[data-clear-filters]')){clearFilters();return}
      const button=e.target.closest('[data-open],[data-save]');
      if(button?.dataset.open){if(button.classList.contains('live-ticker-item'))e.preventDefault();requestDetail(button.dataset.open);return}
      if(button?.dataset.save){
        /* The counter bumps immediately; the mark pops after the re-render, on
           the fresh node, because this one is about to be replaced. The card
           itself stays put: only the toggle and its pressed state change. */
        window.NabdMotion?.confirm?.($('saved-count'));
        const id=button.dataset.save;
        /* toggleSaved re-renders the grid, so the burst is attached to the
           freshly rendered card, not the node that is about to be replaced. */
        if(toggleSaved(id)){
          const saved=$('feedGrid').querySelector(`[data-save="${CSS.escape(id)}"]`);
          window.NabdMotion?.confirm?.(saved?.querySelector('.nabd-icon')||saved);
          window.NabdMotion?.burst?.(saved?.closest('.article-card')||saved);
        }
        return;
      }
      /* The whole card opens the Reader, except interactive children. */
      const card=e.target.closest('[data-card-open]');
      if(card&&!e.target.closest('button,a,input,select,summary,[data-save]'))requestDetail(card.dataset.cardOpen);
    });
    document.addEventListener('keydown',event=>{
      if(event.defaultPrevented||event.ctrlKey||event.metaKey||event.altKey||event.target.closest?.('input,textarea,select,[contenteditable]'))return;
      if(document.querySelector('dialog[open]')||!$('detailWrap').hidden)return;
      const key=event.key.toLowerCase(),cards=[...$('feedGrid').querySelectorAll('[data-card-open]')];
      const current=document.activeElement.closest?.('[data-card-open]');
      if(key==='j'||key==='k'){
        if(!cards.length)return;event.preventDefault();const index=cards.indexOf(current),next=key==='j'?Math.min(index+1,cards.length-1):Math.max(index<0?0:index-1,0);
        cards[next].focus({preventScroll:true});cards[next].scrollIntoView({block:'nearest',behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'auto':'smooth'});return;
      }
      if(key==='s'&&current){event.preventDefault();current.querySelector('[data-save]')?.click();return;}
      if(key==='n'&&current){event.preventDefault();const note=current.querySelector('[data-note-toggle]');if(note)note.click();else requestDetail(current.dataset.cardOpen).then(()=>{const note=document.querySelector('#detailContent [data-note-toggle]');note?.scrollIntoView({block:'nearest'});document.querySelector('#detailContent .personal-note textarea')?.focus()});return;}
      if(/^[1-7]$/.test(key)){event.preventDefault();const views=['all','مفتوح المصدر','opportunities','library','ideas','religious','saved'],view=views[Number(key)-1];if(view==='opportunities')location.href='./opportunities/';else setView(view);return;}
      if(key==='?'||key==='؟'||(event.shiftKey&&event.code==='Slash')){
        event.preventDefault();const dialog=document.createElement('dialog');dialog.className='project-compare';dialog.setAttribute('aria-labelledby','shortcuts-title');dialog.innerHTML='<h2 id="shortcuts-title">اختصارات لوحة المفاتيح</h2><p><kbd>J</kbd> / <kbd>K</kbd> التنقل بين البطاقات · <kbd>Enter</kbd> فتح · <kbd>S</kbd> حفظ · <kbd>N</kbd> ملاحظاتي</p><p><kbd>1</kbd>–<kbd>7</kbd> الانتقال بين الأقسام · <kbd>?</kbd> هذه القائمة</p><button type="button">إغلاق</button>';document.body.append(dialog);dialog.querySelector('button').onclick=()=>dialog.close();dialog.addEventListener('close',()=>dialog.remove(),{once:true});dialog.showModal();
      }
    });
    /* Keyboard parity for the full-card target. */
    document.addEventListener('keydown',e=>{
      if(e.key!=='Enter'&&e.key!==' ')return;
      const card=e.target.closest?.('[data-card-open]');
      if(!card||e.target!==card)return;
      e.preventDefault();
      requestDetail(card.dataset.cardOpen);
    });
    /* A decoded photo marks itself loaded so the inline Sadu fallback beneath
       it can step aside. Nothing used to set this attribute, so every card kept
       painting the fallback even after its image had arrived — which is why a
       saved card looked like an empty green rectangle while the same image
       showed correctly in the Reader. */
    const markLoaded=image=>{
      if(!image.isConnected)return;
      image.removeAttribute('data-pending');
      image.dataset.loaded='true';
      const frame=image.closest('.card-image');
      if(frame){frame.classList.add('has-photo');frame.removeAttribute('data-skeleton');}
    };
    document.addEventListener('load',e=>{
      const image=e.target;
      /* Only a real photograph marks a frame as loaded. A Sadu cover is an
         <img> too, and treating its load as a photo hid the cover behind an
         empty surface — the artificial "green box" the covers exist to avoid. */
      if(image.tagName!=='IMG'||!image.classList.contains('photo'))return;
      markLoaded(image);
    },true);
    /* Images that finished before this listener attached (cache hits). */
    const sweepLoaded=()=>{
      for(const image of document.querySelectorAll('.card-image img.photo'))
        if(image.complete&&image.naturalWidth>0)markLoaded(image);
      /* A frame that already carries a photo class but no photo node keeps its
         cover; nothing to retire. */
      /* A photo slot that has not decoded yet keeps its shimmer; one that has
         never had a photo to load (a Sadu cover card) must not shimmer. */
      for(const frame of document.querySelectorAll('.card-image'))
        if(frame.querySelector('img.photo:not([hidden])')&&!frame.classList.contains('has-photo')
           &&!frame.classList.contains('is-fallback'))frame.dataset.skeleton='true';
    };
    sweepLoaded();
    new MutationObserver(sweepLoaded).observe(document.body,{childList:true,subtree:true});
    document.addEventListener('error',e=>{
      const image=e.target;
      if(image.tagName!=='IMG')return;
      /* A dead thumbnail must not take its frame with it: the frame is what
         paints the generative Sadu cover, so hiding it left an empty box.
         Drop the photo and let the fallback underneath show through. */
      if(image.classList.contains('media-fallback'))return;
      image.hidden=true;image.removeAttribute('data-loaded');
      const card=image.closest('.card-image');
      if(card){card.classList.remove('has-photo');card.classList.add('is-fallback');card.hidden=false;card.removeAttribute('data-skeleton');}
      const thumb=image.closest('[data-gallery]');if(thumb){thumb.hidden=true;thumb.disabled=true;}
      const caption=image.closest('.detail-picture')?.querySelector('figcaption');
      if(caption)caption.textContent='تعذّر تحميل صورة المصدر';
    },true);
    window.addEventListener('popstate',()=>setView(locationView(),false,false));
    window.addEventListener('hashchange',async()=>{
      const id=new URLSearchParams(location.hash.slice(1)).get('item');
      if(id&&state.loaded){
        if(!await requestDetail(id))toast('هذا العنصر غير متاح في المحتوى الحالي');
      }else if(!id)closeDetail();
    });
    document.addEventListener('keydown',e=>{
      if($('detailWrap').hidden||document.querySelector('dialog[open]'))return;
      if(e.key==='Escape'){closeDetail();return}
      if(e.key!=='Tab')return;
      const controls=[...document.querySelectorAll('.detail-panel button:not([disabled]),.detail-panel a[href]')].filter(x=>!x.closest('[hidden]')&&x.getClientRects().length);
      const first=controls[0],last=controls.at(-1);
      if(e.shiftKey&&document.activeElement===first){e.preventDefault();last.focus()}
      else if(!e.shiftKey&&document.activeElement===last){e.preventDefault();first.focus()}
    });
    document.addEventListener('visibilitychange',()=>{if(!document.hidden&&Date.now()-lastFetch>=REFRESH_MS)fetchFeed()});
  }
  let lastFetch=0;
  loadSaved();
  bind();
  render();
  fetchFeed();
  setView(locationView(),false,false);
  {const year=$('currentYear');if(year)year.textContent=new Intl.NumberFormat(NUMERALS,{useGrouping:false}).format(new Date().getFullYear());}
  if(!$('bootstrapData'))setInterval(()=>{if(!document.hidden)fetchFeed()},REFRESH_MS);
})();
