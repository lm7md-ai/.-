export const categories = {
  hackathon:'الهاكثونات', competition:'المسابقات التقنية', bootcamp:'المعسكرات البرمجية',
  ai:'برامج الذكاء الاصطناعي', cyber:'برامج الأمن السيبراني', training:'البرامج التدريبية',
  accelerator:'مسرعات الأعمال', incubator:'حاضنات المشاريع', entrepreneurship:'برامج ريادة الأعمال',
  innovation:'برامج الابتكار', student:'الفرص الطلابية', grant:'المنح التقنية',
  conference:'المؤتمرات والفعاليات التقنية', workshop:'ورش العمل', funding:'برامج التمويل والدعم'
};
export const statuses = {
  open:'التسجيل مفتوح', upcoming:'التسجيل سيبدأ قريبًا', soon:'التسجيل ينتهي قريبًا',
  today:'آخر يوم للتسجيل', closed:'التسجيل مغلق', running:'البرنامج جارٍ الآن',
  ended:'البرنامج منتهٍ', postponed:'البرنامج مؤجل', cancelled:'البرنامج ملغى',
  unknown:'الموعد غير معلن'
};
export const modes = {onsite:'حضوري', online:'عن بعد', hybrid:'هجين'};
export const levels = {beginner:'مبتدئ', intermediate:'متوسط', advanced:'متقدم', all:'جميع المستويات'};
export const costs = {free:'مجاني', paid:'مدفوع', unknown:'غير معلن'};
export const day = 86400000;
/* Week order matches Intl's week start for en-US, which is what monthItems
   pads with, so the header row and the padded grid always agree. */
export const WEEKDAYS = ['الأحد','الإثنين','الثلاثاء','الأربعاء','الخميس','الجمعة','السبت'];
/* A day number is an integer 1..31 and is never concatenated with anything
   else, so "٣٠ نوفمبر" can never become "٣٠٠ نوفمبر". */
export function dayNumber(day) {
  return new Intl.NumberFormat('ar-SA',{useGrouping:false,maximumFractionDigits:0}).format(Number(day));
}
const zone = 'Asia/Riyadh';
const dateOnly = /^\d{4}-\d{2}-\d{2}$/;
const saudiDay = new Intl.DateTimeFormat('sv-SE', {timeZone:zone, year:'numeric',month:'2-digit',day:'2-digit'});
const NUMERALS = 'ar-SA';
const displayDate = new Intl.DateTimeFormat(NUMERALS, {timeZone:zone,calendar:'gregory',dateStyle:'medium'});
const displayTime = new Intl.DateTimeFormat(NUMERALS, {timeZone:zone,calendar:'gregory',dateStyle:'medium',timeStyle:'short'});
export function dayKey(value) {
  const ts = typeof value === 'number' ? value : timestamp(value);
  return Number.isFinite(ts) ? saudiDay.format(ts) : '';
}
export function timestamp(value, end=false) {
  if (!value) return NaN;
  return Date.parse(dateOnly.test(value) ? value + (end ? 'T23:59:59.999+03:00' : 'T00:00:00+03:00') : value);
}
export const readableDate = value => {
  const ts = timestamp(value);
  return Number.isFinite(ts) ? (dateOnly.test(value) ? displayDate : displayTime).format(ts) : 'غير معلن';
};

export function registrationState(item, now=Date.now()) {
  if (['postponed','cancelled'].includes(item.status)) return item.status;
  const start = timestamp(item.startDate);
  const end = timestamp(item.endDate, true);
  const deadline = timestamp(item.registrationDeadline, true);
  const opens = timestamp(item.registrationStart);
  const fresh = now - timestamp(item.reviewedAt) <= 7 * day;
  if (now > end) return 'ended';
  if (now >= start && now <= end) return 'running';
  if (now < opens) return 'upcoming';
  if (now > deadline) return 'closed';
  if (fresh && item.status === 'closed') return 'closed';
  if (Number.isFinite(deadline) && (now >= opens || fresh && item.status === 'open')) {
    if (dayKey(deadline) === dayKey(now)) return 'today';
    return deadline - now <= 3 * day ? 'soon' : 'open';
  }
  if (fresh && item.status === 'open') return 'open';
  return 'unknown';
}

/* Only a currently open registration with a future, valid deadline belongs in
   the nearest-deadline summary. Unknown/stale status is not advertised open. */
export function upcomingOpenDeadlines(items, now=Date.now()) {
  return items.filter(item=>['open','today','soon'].includes(registrationState(item,now)) && timestamp(item.registrationDeadline,true)>=now)
    .sort((a,b)=>timestamp(a.registrationDeadline,true)-timestamp(b.registrationDeadline,true));
}
export function nearestOpenDeadline(items, now=Date.now()) {
  return upcomingOpenDeadlines(items,now)[0] || null;
}

/* Returns plain ASCII digits on purpose: the model layer stays locale-free and
   testable, and the render layer decides which numeral system to display. */
export function countdown(value, now=Date.now(), end=false) {
  const ms = timestamp(value,end)-now;
  if (!Number.isFinite(ms) || ms <= 0) return '';
  const minutes = Math.ceil(ms/60000);
  const [d,h,m] = [Math.floor(minutes/1440),Math.floor(minutes%1440/60),minutes%60];
  /* Arabic counts 1, 2, 3-10 and 11+ differently, and the wrong form is
     immediately visible to a reader («٤ يوم» instead of «٤ أيام»). */
  return d ? `${amount(d,'يوم','يومان','أيام','يومًا')} · ${amount(h,'ساعة','ساعتان','ساعات','ساعة')}`
    : h ? `${amount(h,'ساعة','ساعتان','ساعات','ساعة')} · ${amount(m,'دقيقة','دقيقتان','دقائق','دقيقة')}`
    : amount(m,'دقيقة','دقيقتان','دقائق','دقيقة');
}

/* The dual already carries the number, so «٢ يومان» says two twice. It prints
   bare; every other count keeps its numeral. */
function amount(count, one, two, few, many) {
  return Math.abs(Math.round(count)) === 2 ? two : `${count} ${plural(count, one, two, few, many)}`;
}

/* Arabic plural forms for a count: singular (1), dual (2), paucal (3-10), and
   the accusative singular used from 11 up. */
export function plural(count, one, two, few, many) {
  const n = Math.abs(Math.round(count));
  if (n === 1) return one;
  if (n === 2) return two;
  if (n >= 3 && n <= 10) return few;
  return many;
}
export const normalize = value => String(value ?? '').normalize('NFKD').replace(/[\u064b-\u065f\u0670\u0640]/g,'').replace(/[أإآٱ]/g,'ا').replace(/ى/g,'ي').toLowerCase();
export const isArchive = (item, now) => ['ended','cancelled'].includes(registrationState(item,now));
export function match(item, filters, now) {
  const single = ['category','organizer','city','region','attendanceMode','cost','experienceLevel'];
  if (single.some(key => filters[key] && (key==='cost' ? item.cost?.type??'unknown' : item[key]) !== filters[key])) return false;
  if (filters.status && registrationState(item,now) !== filters.status) return false;
  if (filters.technicalField && !item.technicalFields.includes(filters.technicalField)) return false;
  if (filters.targetAudience && !item.targetAudience.includes(filters.targetAudience)) return false;
  if (filters.minPrize && !(item.prizes?.currency === 'SAR' && item.prizes.amount >= Number(filters.minPrize))) return false;
  for (const [field,low,high] of [['startDate','startFrom','startTo'],['registrationDeadline','deadlineFrom','deadlineTo']]) {
    const date = dayKey(item[field]);
    if (filters[low] && (!date || date < filters[low]) || filters[high] && (!date || date > filters[high])) return false;
  }
  const query = normalize(filters.q).trim().split(/\s+/).filter(Boolean);
  const corpus = normalize([item.titleAr,item.titleEn,categories[item.category],item.organizer,item.city,item.region,item.summaryAr,...item.technicalFields,...item.targetAudience].join(' '));
  return query.every(word=>corpus.includes(word));
}
export function order(items, sort, now, prefs) {
  const next = item => {
    const dates=[timestamp(item.registrationDeadline,true),timestamp(item.startDate)].filter(ts=>ts>=now);
    return dates.length ? Math.min(...dates) : Infinity;
  };
  const relevance = item => Number(prefs.organizers.includes(item.organizer))*2 + item.technicalFields.filter(x=>prefs.fields.includes(x)).length + Number(['today','soon','open'].includes(registrationState(item,now)));
  const total = item => item.prizes?.currency==='SAR' ? item.prizes.amount||0 : 0;
  const newest = (a,b) => timestamp(b.updatedAt)-timestamp(a.updatedAt);
  return [...items].sort((a,b)=>{
    const rank = sort==='nearest' ? next(a)-next(b) : sort==='prize' ? total(b)-total(a) : sort==='relevant' ? relevance(b)-relevance(a) : 0;
    return rank || newest(a,b) || a.id.localeCompare(b.id);
  });
}

function icsEscape(value) {
  return String(value??'').replace(/\\/g,'\\\\').replace(/\r?\n|\r/g,'\\n').replace(/[;,]/g,'\\$&');
}
function fold(line) {
  const encoder = new TextEncoder();
  let current = '', bytes = 0;
  const parts = [];
  for (const char of line) {
    const size = encoder.encode(char).length;
    if (bytes+size>75) { parts.push(current); current=' '; bytes=1; }
    current+=char;
    bytes+=size;
  }
  return [...parts,current].join('\r\n');
}
function compactDate(value) {
  return new Date(value).toISOString().replace(/[-:]/g,'').replace(/\.\d{3}/,'');
}
export function calendarFile(item, type, now=Date.now()) {
  const deadline = type==='deadline';
  const value = deadline ? item.registrationDeadline : item.startDate;
  const start = timestamp(value, deadline);
  if (!Number.isFinite(start)) return '';
  const allDay = !deadline && dateOnly.test(value);
  const end = timestamp(item.endDate,true);
  const dates = allDay ? ['DTSTART;VALUE=DATE:'+value.replaceAll('-',''),'DTEND;VALUE=DATE:'+dayKey((end>=start?end:start)+day).replaceAll('-','')] :
    ['DTSTART:'+compactDate(start),...(deadline||!(end>start)?[]:['DTEND:'+compactDate(end)])];
  const title = (deadline?'آخر موعد للتسجيل · ':'')+item.titleAr;
  return ['BEGIN:VCALENDAR','VERSION:2.0','PRODID:-//Nabd//Saudi Opportunities//AR','CALSCALE:GREGORIAN','X-WR-TIMEZONE:Asia/Riyadh','BEGIN:VEVENT',
    `UID:${icsEscape(item.id)}-${type}@nabd.github.io`,'DTSTAMP:'+compactDate(now),...dates,
    'SUMMARY:'+icsEscape(title),'DESCRIPTION:'+icsEscape([item.organizer,item.officialUrl].filter(Boolean).join('\n')),'URL:'+icsEscape(item.officialUrl),'LOCATION:'+icsEscape(item.city),
    'BEGIN:VALARM','TRIGGER:-P1D','ACTION:DISPLAY','DESCRIPTION:'+icsEscape(title),'END:VALARM','END:VEVENT','END:VCALENDAR',''].map(fold).join('\r\n');
}

export function monthItems(items, year, month) {
  const monthStart = Date.UTC(year,month,1);
  const days = new Date(Date.UTC(year,month+1,0)).getUTCDate();
  const slots = Array.from({length:new Date(monthStart).getUTCDay()},()=>null);
  for (let d=1;d<=days;d++) {
    const date = new Date(Date.UTC(year,month,d)).toISOString().slice(0,10);
    slots.push({date, day:d, events:items.flatMap(item=>{
      const result=[];
      if(dayKey(item.startDate)===date)result.push({item,type:'start'});
      if(dayKey(item.registrationDeadline)===date)result.push({item,type:'deadline'});
      return result;
    })});
  }
  return slots;
}
