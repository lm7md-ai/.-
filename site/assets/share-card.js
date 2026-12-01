/* Local-only share images: no network requests and no user data leaves the page. */
(() => {
  function wrap(ctx, text, width, limit) {
    const lines=[]; let line='';
    for (const word of String(text || '').split(/\s+/)) {
      const next=line ? line+' '+word : word;
      if (line && ctx.measureText(next).width>width) { lines.push(line); line=word; }
      else line=next;
    }
    if(line) lines.push(line);
    if(lines.length>limit) { lines.length=limit; lines[limit-1]+='…'; }
    return lines;
  }
  async function open({title, category, source, deadline}) {
    await document.fonts.ready;
    const dialog=document.createElement('dialog');
    dialog.className='share-card-dialog';dialog.setAttribute('aria-labelledby','share-card-title');
    const heading=document.createElement('h2');heading.id='share-card-title';heading.textContent='بطاقة مشاركة لنَبض';
    const canvas=document.createElement('canvas');canvas.width=1200;canvas.height=675;
    canvas.setAttribute('aria-label', 'معاينة بطاقة المشاركة: '+title);canvas.setAttribute('role','img');
    const actions=document.createElement('div');actions.className='share-card-actions';
    const button=(text)=>{const b=document.createElement('button');b.type='button';b.textContent=text;actions.append(b);return b;};
    const download=button('تحميل PNG'), copy=button('نسخ الصورة'), close=button('إغلاق');
    dialog.append(heading,canvas,actions);document.body.append(dialog);
    const ctx=canvas.getContext('2d');ctx.fillStyle='#0d3028';ctx.fillRect(0,0,1200,675);
    ctx.fillStyle='#e9bb79';ctx.fillRect(0,0,1200,12);
    for(let x=0;x<1200;x+=40){ctx.fillStyle=x%80?'#71b29d':'#e9bb79';ctx.beginPath();ctx.moveTo(x,625);ctx.lineTo(x+20,605);ctx.lineTo(x+40,625);ctx.lineTo(x+20,645);ctx.closePath();ctx.fill();}
    ctx.direction='rtl';ctx.textAlign='right';ctx.fillStyle='#f5d59b';ctx.font='700 45px "IBM Plex Sans Arabic", sans-serif';ctx.fillText('نَبض',1125,95);
    ctx.fillStyle='#b5d8cb';ctx.font='600 28px "IBM Plex Sans Arabic", sans-serif';ctx.fillText([category,deadline].filter(Boolean).join('  ·  '),1125,165);
    ctx.fillStyle='#fffaf0';ctx.font='700 54px "IBM Plex Sans Arabic", sans-serif';wrap(ctx,title,1050,4).forEach((line,i)=>ctx.fillText(line,1125,250+i*75));
    ctx.fillStyle='#c3d9cf';ctx.font='400 28px "IBM Plex Sans Arabic", sans-serif';ctx.fillText(String(source||'نَبض'),1125,570,1000);
    const blob=()=>new Promise(resolve=>canvas.toBlob(resolve,'image/png'));
    download.onclick=async()=>{const data=await blob();if(!data)return;const url=URL.createObjectURL(data),a=document.createElement('a');a.href=url;a.download='nabdh-card.png';a.click();setTimeout(()=>URL.revokeObjectURL(url),3000);};
    copy.onclick=async()=>{try{const data=await blob();if(!data||!navigator.clipboard?.write||!window.ClipboardItem)throw Error('unsupported');await navigator.clipboard.write([new ClipboardItem({'image/png':data})]);window.NabdMotion?.notice('تم نسخ الصورة','success');}catch{window.NabdMotion?.notice('تعذّر نسخ الصورة؛ استخدم تحميل PNG');}};
    close.onclick=()=>dialog.close();dialog.addEventListener('close',()=>dialog.remove(),{once:true});dialog.showModal();close.focus();
  }
  window.NabdShareCard={open};
})();
