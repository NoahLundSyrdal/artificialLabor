'use strict';
const el=id=>document.getElementById(id), msg=t=>el('msg').textContent=t;
async function api(query,body){
 const res=await fetch('api.php?'+query,body?{method:'POST',headers:{'X-Event-Editor':'1'},body}:{}),
 data=await res.json(); if(!res.ok) throw Error(data.error||'Request failed');return data;
}
function options(select,rows,first){
 select.replaceChildren(new Option(first,''),...rows.map(r=>new Option(r.label,r.id)));
}
async function start(){
 const l=await api('action=lookups'), f=el('editor');
 if(f){
  const c=f.elements, box=f.querySelector('fieldset');
  options(c.event_type_id,l.event_types,'Select category…');
  options(c.celestial_body_id,l.celestial_bodies,'Not specified');
  options(c.zodiac_sign_id,l.zodiac_signs,'Not specified');
  const id=new URLSearchParams(location.search).get('id');
  if(id!==null){
   const row=await api('action=get&id='+encodeURIComponent(id));
   for(const [k,v] of Object.entries(row)) if(c.namedItem(k)) c.namedItem(k).value=v??'';
   el('del').hidden=false;el('mode').textContent='Record #'+id;
  }
  box.disabled=false;msg(id?'Editing an existing record.':'Ready for a new record.');
  async function send(action){
   const data=new FormData(f);box.disabled=true;
   try{
    const result=await api('action='+action,data);
    if(action==='delete'){location.replace('search.html');return;}
    c.namedItem('id').value=result.id;history.replaceState(null,'','?id='+encodeURIComponent(result.id));
    el('mode').textContent='Record #'+result.id;el('del').hidden=false;msg('Saved record #'+result.id+'.');
   }catch(e){msg(e.message)}finally{box.disabled=false}
  }
  f.onsubmit=e=>{e.preventDefault();send('save')};
  el('del').onclick=()=>{if(confirm('Permanently delete this event?'))send('delete')};
 }else{
  const form=el('filters'),tbody=el('results'),more=el('more');let seq=0,last=null;
  options(form.elements.type,l.event_types,'All categories');
  async function search(next=false){
   const token=++seq,p=new URLSearchParams(new FormData(form));p.set('action','search');
   if(next && last){p.set('after',last.id);p.set('day',last.event_date);p.set('clock',last.event_time??'')}
   more.hidden=true;tbody.replaceChildren();msg('Searching…');
   try{
    const data=await api(p);if(token!==seq)return;
    for(const r of data.rows){
     const tr=tbody.insertRow(),a=document.createElement('a');a.href='index.html?id='+encodeURIComponent(r.id);
     a.textContent='#'+r.id;tr.insertCell().append(a);
     for(const k of ['event_date','event_time','type_name','body_name','sign_name','description','significance','visibility'])
      tr.insertCell().textContent=r[k]??'—';
    }
    last=data.rows[data.rows.length-1];more.hidden=!data.more;
    msg(last?data.rows.length+' record(s) on this page'+(data.more?' · More available.':'.'):'No matching events.');
   }catch(e){if(token===seq)msg(e.message)}
  }
  form.onchange=()=>search();form.onsubmit=e=>{e.preventDefault();search()};more.onclick=()=>search(true);await search();
 }
}
start().catch(e=>msg('Unable to load register: '+e.message));
