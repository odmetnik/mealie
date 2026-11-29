"""Build a private, offline HTML preview of the Croatian staging collection."""
import argparse
import json
from pathlib import Path

def build(rows):
    data = json.dumps([{"id": r["source_id"], "recipe": r["recipe"]} for r in rows], ensure_ascii=False).replace("<", "\\u003c")
    return """<!doctype html><html lang="hr"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Ninina kuharica – pregled zbirke</title>
<style>body{margin:0;background:#f7f2e9;color:#192e25;font:17px system-ui}header,main{max-width:1100px;margin:auto;padding:24px}h1,h2{font-family:Georgia,serif}h1{font-size:clamp(36px,7vw,70px);margin:0}input,select,button{font:inherit;padding:12px;border:1px solid #876a36;border-radius:8px;background:white;color:inherit}input{width:min(90%,550px)}#cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));gap:16px;margin:20px 0}article{background:white;padding:20px;border:1px solid #d6b780;border-radius:12px}dialog{max-width:min(700px,85vw);max-height:85vh;overflow:auto;border:1px solid #876a36;border-radius:12px}li{margin:8px 0}</style>
<header><p>PRIVATNI RADNI PREGLED · NEPROVJERENA ZBIRKA</p><h1>Ninina kuharica</h1><p>Zdravo, fino i zasitno</p></header><main><input id="q" placeholder="Pretraži naziv ili sastojak" aria-label="Pretraži recepte"><select id="cat" aria-label="Kategorija"><option value="">Sve kategorije</option></select><p><label>Prikaz <select id="savedFilter"><option value="">Svi recepti</option><option value="favorites">Favoriti</option></select></label> <button id="newCollection">Nova kolekcija</button></p><p><button id="planner">Tjedni planer</button> <button id="shopping">Popis za kupnju</button></p><dialog id="planDialog"><button id="planClose">Zatvori</button><div id="planBody"></div></dialog><p id="storageStatus" role="status"></p><p id="count"></p><div id="cards"></div><button id="prev">Prethodna</button> <button id="next">Sljedeća</button><dialog id="detail"><button id="close">Zatvori</button><div id="body"></div></dialog></main>
<script type="application/json" id="data">""" + data + """</script><script>
const rows=JSON.parse(document.getElementById('data').textContent), $=id=>document.getElementById(id);
const arr=x=>Array.isArray(x)?x:x?[x]:[], norm=x=>String(x??'').toLocaleLowerCase('hr');
const categories=r=>arr(r.recipeCategory).map(String);
const el=(tag,text)=>{const n=document.createElement(tag);n.textContent=text;return n};
for(const c of [...new Set(rows.flatMap(x=>categories(x.recipe)))].sort((a,b)=>a.localeCompare(b,'hr'))){const o=el('option',c);o.value=c;$('cat').append(o)}
let page=0;const size=24;
const key='ninina.personal.v1';
let personal={favorites:[],collections:[],notes:{}};
try{const saved=JSON.parse(localStorage.getItem(key)||'null');if(saved&&Array.isArray(saved.favorites)&&Array.isArray(saved.collections)&&saved.notes)personal=saved}catch(e){$('storageStatus').textContent='Lokalni podaci nisu dostupni.'}
personal.plan=Array.isArray(personal.plan)?personal.plan:[];personal.checked=personal.checked||{};
function save(){try{localStorage.setItem(key,JSON.stringify(personal));$('storageStatus').textContent='Osobni odabiri spremljeni.'}catch(e){$('storageStatus').textContent='Spremanje nije uspjelo; odabiri vrijede samo u ovoj sesiji.'}}
function refreshCollections(){const f=$('savedFilter'),old=f.value;while(f.options.length>2)f.remove(2);for(const c of personal.collections){const o=el('option',c.name);o.value='collection:'+c.id;f.append(o)}f.value=old;if(f.selectedIndex<0)f.selectedIndex=0}
function favorite(id){return personal.favorites.includes(id)}
function toggleFavorite(id){personal.favorites=favorite(id)?personal.favorites.filter(x=>x!==id):[...personal.favorites,id];save();render()}
$('newCollection').onclick=()=>{const name=prompt('Naziv nove kolekcije:')?.trim();if(!name)return;personal.collections.push({id:Date.now().toString(36)+Math.random().toString(36).slice(2),name,ids:[]});save();refreshCollections()};
$('savedFilter').onchange=()=>{page=0;render()};
refreshCollections();
function localDate(d){return d.getFullYear()+'-'+String(d.getMonth()+1).padStart(2,'0')+'-'+String(d.getDate()).padStart(2,'0')}
let week=new Date();week.setHours(12,0,0,0);week.setDate(week.getDate()-(week.getDay()+6)%7);
const byId=new Map(rows.map(r=>[r.id,r.recipe]));
function weekDates(){return Array.from({length:7},(_,i)=>{const d=new Date(week);d.setDate(d.getDate()+i);return localDate(d)})}
function weekControls(body,draw){const prev=el('button','Prethodni tjedan'),next=el('button','Sljedeći tjedan');prev.onclick=()=>{week.setDate(week.getDate()-7);draw()};next.onclick=()=>{week.setDate(week.getDate()+7);draw()};body.append(prev,next,el('p',weekDates()[0]+' – '+weekDates()[6]))}
function drawPlan(){const b=$('planBody');b.replaceChildren(el('h2','Tjedni planer'));weekControls(b,drawPlan);for(const day of weekDates()){b.append(el('h3',new Date(day+'T12:00:00').toLocaleDateString('hr-HR',{weekday:'long',day:'numeric',month:'long'})));for(const entry of personal.plan.filter(x=>x.date===day)){const line=el('p',entry.meal+': '+(byId.get(entry.id)?.name||'Nedostupan recept')+' '),remove=el('button','Ukloni');remove.onclick=()=>{personal.plan=personal.plan.filter(x=>x.key!==entry.key);save();drawPlan()};line.append(remove);b.append(line)}}}
function drawShopping(){const b=$('planBody');b.replaceChildren(el('h2','Popis za kupnju'));weekControls(b,drawShopping);b.append(el('p','Količine su iz izvornih recepata; različite mjere nisu automatski zbrojene.'));for(const entry of personal.plan.filter(x=>weekDates().includes(x.date))){const r=byId.get(entry.id);if(!r)continue;b.append(el('h3',r.name+' · '+entry.date));arr(r.recipeIngredient).forEach((i,index)=>{const k=entry.key+':'+index,label=el('label',''),check=document.createElement('input');check.type='checkbox';check.style.width='auto';check.checked=!!personal.checked[k];check.onchange=()=>{personal.checked[k]=check.checked;save()};label.append(check,document.createTextNode(typeof i==='string'?i:i.text??JSON.stringify(i)));b.append(label,el('div',''))})}}
$('planner').onclick=()=>{drawPlan();$('planDialog').showModal()};$('shopping').onclick=()=>{drawShopping();$('planDialog').showModal()};$('planClose').onclick=()=>$('planDialog').close();
function show(r,id){const b=$('body');b.replaceChildren(el('h2',r.name),el('h3','Sastojci'));const ul=el('ul','');for(const i of arr(r.recipeIngredient))ul.append(el('li',typeof i==='string'?i:i.text??JSON.stringify(i)));b.append(ul,el('h3','Priprema'));const ol=el('ol','');for(const i of arr(r.recipeInstructions))ol.append(el('li',typeof i==='string'?i:i.text??JSON.stringify(i)));b.append(ol,el('p',r.description??''));const fav=el('button',favorite(id)?'Ukloni iz favorita':'Dodaj u favorite');fav.onclick=()=>{toggleFavorite(id);fav.textContent=favorite(id)?'Ukloni iz favorita':'Dodaj u favorite'};b.append(fav,el('h3','Moje kolekcije'));for(const c of personal.collections){const label=el('label',''),check=document.createElement('input');check.type='checkbox';check.style.width='auto';check.checked=c.ids.includes(id);check.onchange=()=>{c.ids=check.checked?[...new Set([...c.ids,id])]:c.ids.filter(x=>x!==id);save();render()};label.append(check,document.createTextNode(c.name));b.append(label,el('div',''))}b.append(el('h3','Moja bilješka'));const note=document.createElement('textarea');note.setAttribute('aria-label','Moja bilješka');note.value=personal.notes[id]||'';note.rows=4;note.style.width='95%';note.oninput=()=>{personal.notes[id]=note.value;save()};b.append(note);const date=document.createElement('input');date.type='date';date.value=localDate(new Date());const meal=document.createElement('select');for(const m of ['Doručak','Ručak','Večera','Međuobrok'])meal.append(el('option',m));const add=el('button','Dodaj u planer');add.onclick=()=>{if(!date.value)return;personal.plan.push({id,date:date.value,meal:meal.value,key:Date.now().toString(36)+Math.random().toString(36).slice(2)});save()};b.append(el('h3','Planiranje obroka'),date,meal,add);$('detail').showModal()}
function render(){const q=norm($('q').value).trim(),c=$('cat').value;const found=rows.filter(({recipe:r,id})=>{const f=$('savedFilter').value;return (!f||(f==='favorites'?favorite(id):personal.collections.find(x=>'collection:'+x.id===f)?.ids.includes(id)))&&(!c||categories(r).includes(c))&&norm(r.name+' '+arr(r.recipeIngredient).join(' ')).includes(q)});page=Math.max(0,Math.min(page,Math.ceil(found.length/size)-1));$('count').textContent=found.length+' recepata · stranica '+(page+1)+' / '+Math.max(1,Math.ceil(found.length/size));$('cards').replaceChildren();for(const {recipe:r,id} of found.slice(page*size,(page+1)*size)){const a=el('article',''),b=el('button','Otvori recept');b.onclick=()=>show(r,id);const star=el('button',favorite(id)?'★ Favorit':'☆ Dodaj u favorite');star.onclick=()=>toggleFavorite(id);a.append(star);a.append(el('h2',r.name),el('p',categories(r).join(' · ')),b);$('cards').append(a)}$('prev').disabled=page===0;$('next').disabled=(page+1)*size>=found.length}
$('q').oninput=$('cat').onchange=()=>{page=0;render()};$('prev').onclick=()=>{page--;render()};$('next').onclick=()=>{page++;render()};$('close').onclick=()=>$('detail').close();render();
</script></html>"""

def main():
    p=argparse.ArgumentParser()
    p.add_argument("source", type=Path)
    p.add_argument("output", type=Path)
    a=p.parse_args()
    rows=json.loads(a.source.read_text(encoding="utf-8"))
    a.output.write_text(build(rows), encoding="utf-8")
    print(f"Privatni pregled: {len(rows)} recepata; {a.output}")

if __name__=="__main__":
    main()
