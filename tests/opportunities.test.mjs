import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import test from 'node:test';
import {calendarFile,countdown,dayKey,match,monthItems,nearestOpenDeadline,upcomingOpenDeadlines,order,registrationState,timestamp} from '../site/opportunities/model.mjs';

const day = date => Date.parse(date+'+03:00');
const item = {
  id:'example-2026', titleAr:'فرصةُ الذكاء الاصطناعي', titleEn:'Example AI', category:'ai',
  startDate:'2026-12-10', endDate:'2026-12-12', registrationStart:'2026-11-30', registrationDeadline:'2026-12-06',
  reviewedAt:'2026-11-29T08:00:00+03:00',updatedAt:'2026-11-29T08:00:00+03:00', city:'الرياض',region:'الرياض',
  organizer:'المنظم',technicalFields:['البرمجة'],targetAudience:['طلاب'],officialUrl:'https://example.org/official',
  cost:{type:'free'},prizes:{amount:500,currency:'SAR'},attendanceMode:'onsite',
};
test('Saudi calendar deadline stays open through 23:59',()=>{
  assert.equal(registrationState(item,day('2026-11-29T12:00:00')),'upcoming');
  assert.equal(registrationState(item,day('2026-11-30T12:00:00')),'open');
  assert.equal(registrationState(item,day('2026-12-04T12:00:00')),'soon');
  assert.equal(registrationState(item,day('2026-12-06T23:59:59')),'today');
  assert.equal(registrationState(item,day('2026-12-07T00:00:00')),'closed');
  assert.equal(registrationState(item,day('2026-12-10T00:00:00')),'running');
  assert.equal(registrationState(item,day('2026-12-13T00:00:00')),'ended');
});
test('explicit changes and missing dates preserve uncertainty',()=>{
  const t=day('2026-11-29T12:00:00');
  assert.equal(registrationState({...item,status:'postponed'},t),'postponed');
  assert.equal(registrationState({...item,status:'cancelled'},t),'cancelled');
  assert.equal(registrationState({...item,registrationStart:null,registrationDeadline:null},t),'unknown');
  assert.equal(registrationState({...item,registrationStart:null,registrationDeadline:null,status:'open'},t),'open');
  assert.equal(registrationState({...item,registrationStart:null,registrationDeadline:null,status:'open'},day('2026-12-09T12:00:00')),'unknown');
});
test('countdown and date keys use Riyadh time',()=>{
  assert.equal(countdown('2026-12-01',day('2026-11-30T23:58:00')),'دقيقتان');
  assert.equal(countdown('2026-12-05T00:00:00+03:00',day('2026-12-01T00:00:00')), '4 أيام · 0 ساعة');
  assert.equal(countdown('2026-12-01',day('2026-12-01T00:00:00')),'');
  assert.equal(dayKey('2026-11-30T22:05:00Z'),'2026-12-01');
});
test('search, dates, budgets and relevance',()=>{
  const t=day('2026-12-05T12:00:00');
  assert(match(item,{q:'فرصة الذكاء الاصطناعي',city:'الرياض',minPrize:'300',status:'soon',startFrom:'2026-12-01',cost:'free'},t));
  assert(!match(item,{technicalField:'البيانات'},t));
  assert(!match(item,{minPrize:'700'},t));
  assert(!match(item,{deadlineTo:'2026-12-05'},t));
  const other={...item,id:'other',organizer:'أخرى',technicalFields:[],prizes:{amount:850,currency:'SAR'}};
  const prefs={organizers:['المنظم'],fields:[]};
  assert.equal(order([other,item],'relevant',t,prefs)[0].id,item.id);
  assert.equal(order([other,item],'prize',t,prefs)[0].id,other.id);
});
test('ICS exports safe folded Arabic text, UTC deadline, all-day dates and reminder',()=>{
  const ics=calendarFile({...item,titleAr:item.titleAr.repeat(12)},'start',timestamp(item.updatedAt));
  assert(ics.includes('DTSTART;VALUE=DATE:20261210\r\nDTEND;VALUE=DATE:20261213'));
  assert(ics.includes('TRIGGER:-P1D'));
  assert(ics.split('\r\n').every(line=>Buffer.byteLength(line)<=75));
  const date=calendarFile(item,'deadline',timestamp(item.updatedAt));
  assert(date.includes('DTSTART:20261206T205959Z'));
  assert.equal(calendarFile({...item,registrationDeadline:null},'deadline'),'');
});
test('calendar entries and shipped snapshot',()=>{
  assert.equal(monthItems([item],2026,11).find(x=>x?.day===6).events[0].type,'deadline');
  assert.equal(monthItems([item],2026,11).find(x=>x?.day===10).events[0].type,'start');
  const data=JSON.parse(readFileSync(new URL('../site/data/opportunities.json',import.meta.url)));
  assert.equal(data.timeZone,'Asia/Riyadh');
  assert.equal(new Set(data.items.map(x=>x.id)).size,data.items.length);
  assert(data.items.every(x=>registrationState(x)));
});

test('nearest open deadline excludes closed, future, stale and undated records',()=>{
  const now=day('2026-11-30T10:00:00');
  const entries=[
    {...item,id:'later',registrationDeadline:'2026-12-30'},
    {...item,id:'closed',status:'closed',registrationDeadline:'2026-12-01'},
    {...item,id:'not-yet',registrationStart:'2026-12-01',registrationDeadline:'2026-12-02'},
    {...item,id:'telethon',registrationStart:null,status:'open',registrationDeadline:'2026-12-03'},
    {...item,id:'undated',registrationDeadline:null},
  ];
  assert.equal(nearestOpenDeadline(entries,now).id,'telethon');
  assert.equal(nearestOpenDeadline([entries[2],entries[3]],day('2026-12-04T00:00:00')),null);
});

test('calendar export identifies the Riyadh timezone, organizer and URL',()=>{
  const file=calendarFile({...item,organizer:'جهة الاختبار',officialUrl:'https://example.com/'},'deadline',day('2026-11-30T10:00:00'));
  assert.match(file,/X-WR-TIMEZONE:Asia\/Riyadh/);
  assert.match(file,/URL:https:\/\/example.com\//);
  assert.match(file,/جهة الاختبار/);
  assert.match(file,/TRIGGER:-P1D/);
});


test('sorted open deadlines share Saudi end-of-day and exclude invalid dates',()=>{
  const now=day('2026-12-01T12:00:00');
  const rows=[{...item,id:'late',registrationDeadline:'2026-12-30'},
    {...item,id:'early',registrationDeadline:'2026-12-03'},
    {...item,id:'invalid',registrationDeadline:'not-a-date'},
    {...item,id:'closed',status:'closed',registrationDeadline:'2026-12-02'}];
  assert.deepEqual(upcomingOpenDeadlines(rows,now).map(x=>x.id),['early','late']);
  assert.equal(nearestOpenDeadline(rows,now).id,'early');
  const end=timestamp('2026-12-03',true);
  assert.equal(nearestOpenDeadline([rows[1]],end).id,'early');
  assert.equal(nearestOpenDeadline([rows[1]],end+1),null);
});
