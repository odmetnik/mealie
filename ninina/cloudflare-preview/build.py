"""Prepare the approved Premium V4 reference for the private D1 preview."""
import base64
import io
import json
from pathlib import Path
import re

from PIL import Image, ImageOps

root = Path(__file__).parent
app = root / "app"
original = (root / "source/Ninina-Premium-Reference-v4.html").read_text()
images = []


def save_image(match):
    index = len(images)
    with Image.open(io.BytesIO(base64.b64decode(match[1]))) as source:
        image = ImageOps.exif_transpose(source)
        width = 1520 if index == 2 else 800 if index < 14 else 360
        image.thumbnail((width, width), Image.Resampling.LANCZOS)
        result = io.BytesIO()
        image.save(result, "WEBP", quality=83 if index == 2 else 78, method=6)
    images.append(base64.b64encode(result.getvalue()).decode())
    return f"/slike/{index}.webp"


html = re.sub(r"data:image/[^,]+,([A-Za-z0-9+/=]+)", save_image, original)
assert len(images) == 22
html, js = html.split("<script>", 1)
js, closing = js.split("</script>", 1)


def edit(script, start, end, new):
    begin = script.index(start)
    finish = script.index(end, begin + len(start))
    return script[:begin] + new + script[finish:]


html = html.replace(
    "Funkcionalni prototip · 10 recepata iz magazinskog izdanja",
    "Privatna testna verzija",
).replace(
    '<p class="count" id="count"></p><div id="cards"></div>',
    '<p class="count" id="count" role="status"></p><div id="cards"></div>'
    '<nav id="pages" aria-label="Stranice recepata" hidden>'
    '<button id="previous">Prethodna</button> <span id="pageStatus"></span> '
    '<button id="next">Sljedeća</button></nav>',
).replace(
    "Izdvojeni recepti</h2><p>Svježi okusi iz Ninine zbirke.",
    "Recepti</h2><p>Deset salata iz magazina i zbirka recepata na hrvatskom.",
).replace("</style>", """
#pages{text-align:center;margin:0 0 48px}#pages button{margin:5px}
#pageStatus{padding:0 .5em}.dish-placeholder{display:grid;place-items:center;
background:#ece3d1;color:#294237;font:42px Georgia;aspect-ratio:4/3}
#body a{color:#294237;text-decoration:underline}#body .source{font-size:.86em}
</style>""")
js = edit(js, "const cats=", "function filters()", """
const magazine = [...rows];
const byId = new Map(rows.map(r => [r.id, r]));
const cats = [];
let dbCount = 0, photoCandidates = 0, generatedPhotos = 0, page = 0, queryRevision = 0, loadState = 'loading';
const perPage = 24;
const number = n => n.toLocaleString('hr-HR');
const fold = s => s.toLowerCase().normalize('NFD').replace(/\\p{M}/gu, '').replaceAll('đ', 'd');
async function request(path) {
  const response = await fetch(path);
  if (!response.ok) throw Error('Recepti trenutačno nisu dostupni.');
  return response.json();
}
function updateCategories() {
  const select = $('cat');
  const active = select.value;
  cats.splice(0, cats.length, ...new Set(rows.map(row => row.cat)));
  cats.sort((a,b) => a.localeCompare(b, 'hr'));
  while (select.options.length > 1) select.remove(1);
  for (const cat of cats) {
    const option = el('option', cat);
    option.value = cat;
    select.append(option);
  }
  select.value = cats.includes(active) ? active : '';
  chapters();
}
function lines(value) {
  return (Array.isArray(value) ? value : [value]).flatMap(item => {
    if (typeof item === 'string') return item.trim() ? [item.trim()] : [];
    if (item && typeof item.text === 'string') return [item.text.trim()].filter(Boolean);
    return item?.itemListElement ? lines(item.itemListElement) : [];
  });
}
function httpsLink(value) {
  try { const u = new URL(value); return u.protocol === 'https:' ? u.href : ''; }
  catch { return ''; }
}
function photoDetails(photo) {
  const credit = photo?.credit || photo?.author;
  if (!credit || !photo?.license) return {};
  return { photo: httpsLink(photo.url), photoCredit: credit + ' · ' + photo.license };
}
async function details(row) {
  if (row.ingredients) return row;
  const { recipe, source, license, photo } = await request('/api/recept?id=' + encodeURIComponent(row.id));
  if (!recipe) throw Error('Recept trenutačno nije dostupan.');
  const description = String(recipe.description || '').split(/\\n\\s*Izvor:/)[0].trim();
  return Object.assign(row, {
    ingredients: lines(recipe.recipeIngredient), steps: lines(recipe.recipeInstructions),
    portion: Array.isArray(recipe.recipeYield) ? recipe.recipeYield.join(', ') : String(recipe.recipeYield || ''),
    description, author: source?.attribution || '', source: httpsLink(source?.url || recipe.url),
    history: httpsLink(source?.history_url), license: typeof license === 'string' ? license : '',
    ...(!row.photo ? photoDetails(photo) : {})
  });
}
async function loadCatalog() {
  try {
    const { recipes } = await request('/api/zbirka');
    if (!Array.isArray(recipes) || !recipes.length) throw Error();
    for (const [id, name, cat, candidate, generated] of recipes) {
      const row = { id, name, cat, meta: cat };
      if (generated) {
        row.photo = '/slike/recepta?id=' + encodeURIComponent(id);
        row.photoCredit = 'AI ilustracija prema receptu';
        generatedPhotos++;
      }
      rows.push(row);
      byId.set(id, row);
      if (candidate && !generated) photoCandidates++;
    }
    dbCount = recipes.length;
    loadState = 'ready';
    updateCategories();
    dashboard();
    render();
  } catch {
    loadState = 'error';
    render();
  }
}
""")
js = edit(js, "function render(){", "function modal(t)", """
async function render() {
  const revision = ++queryRevision;
  const query = $('q').value.trim();
  const terms = fold(query).split(/\\s+/).filter(Boolean);
  const category = $('cat').value;
  let matches = selected().filter(row => !category || row.cat === category);
  if (terms.length) {
    $('count').textContent = 'Pretražujem…';
    const localOnly = matches.every(row => typeof row.id === 'number');
    let ids = new Set();
    if (!localOnly) {
      try {
        const found = await request('/api/pretraga?q=' + encodeURIComponent(query));
        ids = new Set(found.ids);
      } catch {
        if (revision === queryRevision) $('count').textContent = 'Pretraga nije dostupna. Pokušaj ponovno.';
        return;
      }
    }
    if (revision !== queryRevision) return;
    matches = matches.filter(row => typeof row.id === 'number'
      ? terms.every(term => fold(row.name + ' ' + row.ingredients.join(' ')).includes(term))
      : ids.has(row.id));
  }
  const pageCount = Math.ceil(matches.length / perPage);
  page = Math.min(page, Math.max(0, pageCount - 1));
  const countText = number(matches.length) + (matches.length === 1 ? ' recept' : ' recepata');
  const status = loadState === 'loading' ? ' · učitavam zbirku…'
    : loadState === 'error' ? ' · baza nije dostupna. Osvježi stranicu.'
    : !query && !category && !$('filter').value ? ' · ' + number(dbCount) + ' iz baze i ' + magazine.length + ' iz magazina' : '';
  $('count').textContent = countText + status;
  $('cards').replaceChildren();
  $('pages').hidden = pageCount <= 1;
  $('previous').disabled = page === 0;
  $('next').disabled = page >= pageCount - 1;
  $('pageStatus').textContent = (page + 1) + ' / ' + pageCount;
  if (!matches.length) $('cards').append(el('p', 'Nema recepata za odabrane filtre.'));
  for (const row of matches.slice(page * perPage, (page + 1) * perPage)) {
    const card = el('article', '');
    const picture = row.photo ? el('img', '') : el('div', '♨');
    if (row.photo) {
      picture.src = row.photo;
      picture.alt = row.name;
      picture.loading = 'lazy';
    } else picture.setAttribute('aria-hidden','true');
    picture.className = row.photo ? 'dish' : 'dish dish-placeholder';
    picture.onclick = () => show(row);
    const favorite = btn(p.fav.includes(row.id) ? '♥' : '♡', () => {
      p.fav = p.fav.includes(row.id) ? p.fav.filter(id => id !== row.id) : [...p.fav, row.id];
      save();
      render();
    });
    favorite.setAttribute('aria-label', (p.fav.includes(row.id) ? 'Ukloni iz favorita: ' : 'Dodaj u favorite: ') + row.name);
    card.append(picture, favorite, el('h2', row.name), el('p', row.meta), btn('Otvori recept', () => show(row)));
    $('cards').append(card);
  }
}
let searchTimer;
function firstPage() { page = 0; render(); }
$('previous').onclick = () => { page--; render(); $('count').scrollIntoView(); };
$('next').onclick = () => { page++; render(); $('count').scrollIntoView(); };
""")
js = js.replace(
    "function show(r){let b=modal(r.name),photo=el('img','');photo.src=r.photo;photo.alt=r.name;photo.className='detail-photo';b.append(photo,el('p',r.portion));",
    """let detailRevision = 0;
async function show(r) {
  const revision = ++detailRevision;
  let b = modal(r.name);
  if (!r.ingredients) {
    b.append(el('p', 'Učitavam recept…'));
    try { await details(r); }
    catch { if (revision === detailRevision && $('dialog').open) b.replaceChildren(el('h2',r.name),el('p','Recept trenutačno nije dostupan.')); return; }
    if (revision !== detailRevision || !$('dialog').open || b.firstChild?.textContent !== r.name) return;
    b = modal(r.name);
  }
  if (r.photo) {
    const photo = el('img','');
    photo.src = r.photo;
    photo.alt = r.name;
    photo.className = 'detail-photo';
    b.append(photo);
    if (r.photoCredit) b.append(el('p', r.photoCredit));
  }
  if (r.description) b.append(el('p',r.description));
  if (r.portion) b.append(el('p', typeof r.id === 'number' ? r.portion : 'Porcije: ' + r.portion));
""")
js = js.replace("list(b,'Priprema',r.steps);b.append", """list(b,'Priprema',r.steps);
if (r.source || r.author || r.license) {
  const credit = el('p', '');
  credit.className = 'source';
  if (r.source) { const link = el('a','Izvor recepta'); link.href = r.source; link.target = '_blank'; link.rel = 'noopener noreferrer'; credit.append(link); }
  if (r.author) credit.append(' · ' + r.author);
  if (r.license) credit.append(' · ' + r.license + ' · Hrvatski prijevod i prilagodba');
  if (r.history) { const link = el('a','Povijest autora'); link.href = r.history; link.target = '_blank'; link.rel = 'noopener noreferrer'; credit.append(' · ',link); }
  b.append(credit);
}
b.append""", 1)
js = js.replace("$('q').oninput=$('cat').onchange=$('filter').onchange=render;", """
$('cat').onchange = $('filter').onchange = firstPage;
$('q').oninput = () => { queryRevision++; clearTimeout(searchTimer); searchTimer = setTimeout(firstPage, 220); };
""")
js = edit(js, "$('stats').onclick=", "$('planner').onclick=", """
$('stats').onclick = () => {
  const b = modal('Statistika zbirke');
  const grid = el('div','');
  grid.className = 'metrics';
  for (const [label, value] of [
    ['Recepti iz baze',dbCount], ['Salate iz magazina',magazine.length],
    ['Ukupno u kuharici',rows.length], ['Kategorije',cats.length],
    ['Generirane slike',generatedPhotos], ['Fotografije za provjeru',photoCandidates],
    ['Recepti iz baze bez prikazane slike',dbCount - generatedPhotos]
  ]) {
    const card = el('article','');
    card.append(el('h2',number(value)),el('p',label));
    grid.append(card);
  }
  b.append(grid,el('h3','Recepti po kategorijama'));
  for (const cat of cats) {
    const total = rows.filter(row => row.cat === cat).length;
    const bar = el('progress','');
    bar.max = rows.length;
    bar.value = total;
    b.append(btn(cat + ' · ' + number(total), () => { reset(); $('cat').value = cat; firstPage(); $('dialog').close(); }),bar);
  }
};
""")
js = js.replace("rows[e.id].name", "(byId.get(e.id)?.name || 'Recept nije dostupan')")
js = edit(js, "$('shopping').onclick=", "$('backup').onclick=", """
$('shopping').onclick = async () => {
  const b = modal('Popis za kupnju');
  if (!p.plan.length) { b.append(el('p','Dodaj obroke u planer kako bi se pojavio popis sastojaka.')); return; }
  const status = el('p','Učitavam sastojke…');
  b.append(status);
  const recipes = await Promise.allSettled(p.plan.map(async entry => {
    const row = byId.get(entry.id);
    return row ? details(row) : Promise.reject(Error('Recept nije dostupan.'));
  }));
  if (!status.isConnected || !$('dialog').open) return;
  status.remove();
  recipes.forEach((result, index) => {
    const entry = p.plan[index];
    if (result.status === 'rejected') { b.append(el('p','Sastojci jednog planiranog recepta nisu dostupni.')); return; }
    const row = result.value;
    b.append(el('h3',row.name));
    row.ingredients.forEach((ingredient,i) => {
      const label = el('label',ingredient), checkbox = document.createElement('input'), key = entry.key + ':' + i;
      checkbox.type = 'checkbox';
      checkbox.checked = !!p.checked[key];
      checkbox.onchange = () => { p.checked[key] = checkbox.checked; save(); };
      label.prepend(checkbox);
      b.append(label, el('div',''));
    });
  });
};
$('book').onclick = async () => {
  const b = modal('Osobna kuharica');
  const filter = $('filter').value;
  const ids = filter ? selected().map(r => r.id) : [...new Set([...p.fav,...p.collections.flatMap(c => c.ids)])];
  if (!ids.length) { b.append(el('p','Spremi recepte u favorite ili zbirku za ispis osobne kuharice.')); return; }
  const status = el('p','Učitavam recepte…');
  b.append(status);
  const results = await Promise.allSettled(ids.map(async id => byId.has(id) ? details(byId.get(id)) : Promise.reject(Error())));
  if (!status.isConnected || !$('dialog').open) return;
  status.remove();
  for (const result of results) {
    if (result.status !== 'fulfilled') continue;
    const row = result.value;
    b.append(el('h2',row.name));
    list(b,'Sastojci',row.ingredients);
    list(b,'Priprema',row.steps);
  }
  if (results.some(result => result.status === 'rejected')) b.append(el('p','Dio spremljenih recepata nije dostupan.'));
  b.append(btn('Ispiši / PDF',() => print()));
};
""")
js = js.replace("ninina-demo.json", "ninina-osobni-podaci.json").replace("Zamijeniti demonstracijske podatke?", "Zamijeniti spremljene osobne podatke?")
js = js.replace("}};render();$('favorites')", "}};$('favorites')").replace(
    "$('q').value='';render();document.getElementById('recepti')", "$('q').value='';firstPage();document.getElementById('recepti')"
).replace("$('q').value='';render()}$('home')", "$('q').value='';firstPage()}$('home')")
js = edit(js, "for(let c of ['Salate'", "$('help').onclick=", """
const art = new Map([
  ['Salate',14], ['Juhe i variva',15], ['Glavna jela',16], ['Tjestenine',17],
  ['Kolači i slastice',18], ['Zimnica',19], ['Kruh i peciva',20], ['Pića',21],
]);
function chapters() {
  $('chapters').replaceChildren();
  for (const cat of [...art.keys(), ...cats.filter(cat => !art.has(cat))]) {
    if (!cats.includes(cat)) continue;
    const button = btn('', () => { reset(); $('cat').value = cat; firstPage(); });
    button.className = 'chapter';
    const cover = art.has(cat) ? '/slike/' + art.get(cat) + '.webp'
      : cat === 'Ostalo' ? byId.get('orc:plws:547967')?.photo : null;
    if (cover) {
      const img = el('img','');
      img.src = cover;
      img.alt = '';
      button.append(img);
    }
    button.append(el('span',cat));
    $('chapters').append(button);
  }
}
updateCategories();
dashboard();
render();
loadCatalog();
""")
js = js.replace("Lokalni prototip s deset salata. Ostale kategorije još nemaju recepte.", "Privatna testna verzija s magazinskim receptima i zbirkom na hrvatskom.")
assert "async function show" in js
assert "rows[e.id]" not in js
assert js.count("loadCatalog();") == 1
assert "prototipu" not in js
app.mkdir(exist_ok=True)
(app / "page.mjs").write_text("export default " + json.dumps(html + '<script src="/kuharica.js" defer></script>' + closing, ensure_ascii=False) + ";\n")
(app / "client.mjs").write_text("export default " + json.dumps(js, ensure_ascii=False) + ";\n")
(app / "images.mjs").write_text("export default " + json.dumps(images) + ";\n")
(app / "client-check.js").write_text(js)
print("Prepared", len(images), "images and", sum(len(i) for i in images), "base64 bytes.")
