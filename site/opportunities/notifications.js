self.addEventListener('notificationclick',event=>{
  event.notification.close();
  const target=new URL(event.notification.data.url,self.registration.scope);
  if(target.origin!==self.location.origin||!target.href.startsWith(self.registration.scope))return;
  event.waitUntil(clients.matchAll({type:'window',includeUncontrolled:true}).then(async windows=>{
    const existing=windows.find(client=>client.url.startsWith(self.registration.scope));
    if(existing){await existing.navigate(target.href);await existing.focus();}
    else await clients.openWindow(target.href);
  }));
});
