import html from './page.mjs'
import client from './client.mjs'
import images from './images.mjs'

const headers = {
  'Cache-Control': 'private, no-store',
  'Referrer-Policy': 'no-referrer',
  'X-Content-Type-Options': 'nosniff',
  'X-Robots-Tag': 'noindex, nofollow, noarchive',
  'Content-Security-Policy': "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' https:; object-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'",
}

const category = `CASE json_extract(recipe_json, '$.recipeCategory')
  WHEN 'Glavno jelo' THEN 'Glavna jela'
  WHEN 'Juha' THEN 'Juhe i variva'
  WHEN 'Desert' THEN 'Kolači i slastice'
  WHEN 'Deserti' THEN 'Kolači i slastice'
  WHEN 'Kolači' THEN 'Kolači i slastice'
  WHEN 'Keksi' THEN 'Kolači i slastice'
  WHEN 'Umak' THEN 'Umaci'
  WHEN 'Prilog' THEN 'Prilozi'
  WHEN 'Napitak' THEN 'Pića'
  WHEN 'Napitci' THEN 'Pića'
  WHEN 'Salata' THEN 'Salate'
  WHEN 'Međuobrok' THEN 'Međuobroci'
  ELSE COALESCE(json_extract(recipe_json, '$.recipeCategory'), 'Ostalo')
END`

const loginPage = `<!doctype html><html lang="hr"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Ninina kuharica</title>
<style>body{background:#f7f2e9;color:#20362b;font:18px system-ui;margin:12vh auto;padding:0 22px;max-width:34rem}h1{font:46px Georgia}</style>
<h1>Ninina kuharica</h1><p id="message">Otvori osobnu poveznicu za pristup testnoj kuharici.</p>
<script src="/pristup.js" defer></script></html>`

const loginScript = `(async () => {
  const key = new URLSearchParams(location.hash.slice(1)).get('pristup');
  if (!key) return;
  history.replaceState(null, '', '/');
  const status = document.querySelector('#message');
  status.textContent = 'Otvaram kuharicu…';
  try {
    const response = await fetch('/pristup', {
      method: 'POST', headers: { Authorization: 'Bearer ' + key }
    });
    if (!response.ok) throw Error();
    location.replace('/');
  } catch {
    status.textContent = 'Pristup nije uspio. Ponovno otvori osobnu poveznicu.';
  }
})();`

function send(body, type, status = 200, extra = {}) {
  return new Response(body, { status, headers: { ...headers, 'Content-Type': type, ...extra } })
}

const json = (value, status = 200) => send(JSON.stringify(value), 'application/json; charset=utf-8', status)
const htmlResponse = (value) => send(value, 'text/html; charset=utf-8')
const jsResponse = (value) => send(value, 'text/javascript; charset=utf-8')

async function hasAccess(key, digest) {
  if (!key || !/^[a-f0-9]{64}$/.test(key) || !digest) return false
  const hash = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(key))
  const bytes = new Uint8Array(hash)
  let mismatch = 0
  for (let i = 0; i < bytes.length; i++) mismatch |= bytes[i] ^ parseInt(digest.slice(i * 2, i * 2 + 2), 16)
  return mismatch === 0
}

function normalized(column) {
  const letters = [['č','c'], ['ć','c'], ['đ','d'], ['š','s'], ['ž','z']]
  return letters.reduce((sql, [letter, latin]) =>
    `replace(replace(${sql}, '${letter}', '${latin}'), '${letter.toUpperCase()}', '${latin}')`,
  `lower(${column})`)
}

function parse(value) {
  try { return JSON.parse(value) } catch { return null }
}

export default {
  async fetch(request, env) {
    const { pathname, searchParams } = new URL(request.url)
    if (pathname === '/pristup.js' && request.method === 'GET') return jsResponse(loginScript)
    if (pathname === '/pristup' && request.method === 'POST') {
      const key = request.headers.get('Authorization')?.match(/^Bearer ([a-f0-9]{64})$/)?.[1]
      if (!await hasAccess(key, env.PREVIEW_KEY_HASH)) return json({ error: 'Pristup odbijen.' }, 403)
      return new Response(null, { status: 204, headers: {
        ...headers, 'Set-Cookie': `__Host-ninina=${key}; Path=/; Secure; HttpOnly; SameSite=Strict; Max-Age=2592000`,
      } })
    }

    if (request.method !== 'GET' && request.method !== 'HEAD') {
      return send(null, 'text/plain', 405, { Allow: 'GET, HEAD' })
    }

    const key = request.headers.get('Cookie')?.match(/(?:^|;\s*)__Host-ninina=([a-f0-9]{64})(?:;|$)/)?.[1]
    const authorized = await hasAccess(key, env.PREVIEW_KEY_HASH)
    if (pathname === '/') return htmlResponse(authorized ? html : loginPage)
    if (!authorized) return json({ error: 'Otvori osobnu poveznicu za pristup.' }, 401)
    if (pathname === '/kuharica.js') return jsResponse(client)

    const image = pathname.match(/^\/slike\/(\d+)\.webp$/)?.[1]
    if (image && images[Number(image)]) {
      return send(Uint8Array.from(atob(images[Number(image)]), (char) => char.charCodeAt(0)), 'image/webp')
    }

    try {
      if (pathname === '/slike/recepta') {
        const id = searchParams.get('id') ?? ''
        if (!id || id.length > 240) return json({ error: 'Nedostaje ID recepta.' }, 400)
        const row = await env.RECIPES.prepare(
          'SELECT webp_base64 FROM generated_recipe_images WHERE recipe_id = ?'
        ).bind(id).first()
        if (!row) return json({ error: 'Slika nije pronađena.' }, 404)
        return send(Uint8Array.from(atob(row.webp_base64), char => char.charCodeAt(0)), 'image/webp')
      }
      if (pathname === '/api/zbirka') {
        const result = await env.RECIPES.prepare(
          `SELECT source_id, name, ${category} AS category,
            CASE WHEN json_valid(photo_json) THEN json_type(photo_json) = 'object' ELSE 0 END AS photo_candidate,
            g.recipe_id IS NOT NULL AS generated_image
            FROM recipes LEFT JOIN generated_recipe_images g ON g.recipe_id = recipes.source_id
            ORDER BY source_id`
        ).raw()
        return json({ recipes: result })
      }
      if (pathname === '/api/pretraga') {
        const query = (searchParams.get('q') ?? '').slice(0, 160).trim()
        if (!query) return json({ ids: [] })
        const terms = query.toLowerCase().normalize('NFD').replace(/\p{M}/gu, '').replaceAll('đ', 'd').split(/\s+/).slice(0, 10)
        const content = normalized("name || ' ' || COALESCE(json_extract(recipe_json, '$.recipeIngredient'), '')")
        const conditions = terms.map(() => `instr(${content}, ?) > 0`).join(' AND ')
        const rows = await env.RECIPES.prepare(`SELECT source_id FROM recipes WHERE ${conditions}`).bind(...terms).raw()
        return json({ ids: rows.map(([id]) => id) })
      }
      if (pathname === '/api/recept') {
        const id = searchParams.get('id') ?? ''
        if (!id || id.length > 240) return json({ error: 'Nedostaje ID recepta.' }, 400)
        const row = await env.RECIPES.prepare(
          'SELECT recipe_json, source, license, photo_json FROM recipes WHERE source_id = ?'
        ).bind(id).first()
        if (!row) return json({ error: 'Recept nije pronađen.' }, 404)
        const photo = parse(row.photo_json)
        return json({ recipe: parse(row.recipe_json), source: parse(row.source), license: parse(row.license) ?? row.license, photo: photo?.reviewed === true ? photo : null })
      }
      return json({ error: 'Stranica nije pronađena.' }, 404)
    } catch (error) {
      console.error('Upit kuharice nije uspio', { pathname, message: error.message })
      return json({ error: 'Recepti trenutačno nisu dostupni.' }, 503)
    }
  },
}
