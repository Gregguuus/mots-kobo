'use strict';
// Dicos : dictionnaires espagnol et anglais hors ligne. Les données sont téléchargées une fois, puis stockées dans IndexedDB.
const DICTS = [
  { id: 'es-total', label: 'Español', hint: 'Espagnol → français + définitions en espagnol' },
  { id: 'en-total', label: 'English', hint: 'Anglais → français + définitions en anglais' },
];
const $ = id => document.getElementById(id);
const el = { tabs: $('tabs'), q: $('q'), clear: $('clear'), setup: $('setup'), results: $('results'), view: $('view'), entry: $('entry'), home: $('home'), back: $('back') };
let cur = localStorage.getItem('dico') || DICTS[0].id;
const open = {};            // id -> dictionnaire ouvert
let token = 0;

// ---------------------------------------------------------------- normalisation (identique à pack_web.py)
function norm(s) {
  s = s.replace(/’/g, "'").normalize('NFD').toLowerCase().replace(/[̀-ͯ]/g, '');
  return s.replace(/[^\p{L}\p{N} '-]/gu, '');
}

// ---------------------------------------------------------------- IndexedDB
let dbp;
function db() {
  return dbp || (dbp = new Promise((res, rej) => {
    const r = indexedDB.open('dicos', 1);
    r.onupgradeneeded = () => r.result.createObjectStore('files');
    r.onsuccess = () => res(r.result); r.onerror = () => rej(r.error);
  }));
}
async function idb(mode, fn) {
  const d = await db();
  return new Promise((res, rej) => {
    const tx = d.transaction('files', mode); const st = tx.objectStore('files');
    const r = fn(st); tx.oncomplete = () => res(r && r.result); tx.onerror = () => rej(tx.error); tx.onabort = () => rej(tx.error);
  });
}
const getF = k => idb('readonly', s => s.get(k));
const putF = (k, v) => idb('readwrite', s => s.put(v, k));
const delF = k => idb('readwrite', s => s.delete(k));

// ---------------------------------------------------------------- décompression
async function gunzip(blob) {
  const s = blob.stream().pipeThrough(new DecompressionStream('gzip'));
  return new Response(s).arrayBuffer();
}

// ---------------------------------------------------------------- dictionnaire
async function openDict(id) {
  if (open[id]) return open[id];
  const meta = await getF(id + '/meta'); if (!meta) return null;
  const [etab, index, blocks] = await Promise.all([getF(id + '/etab'), getF(id + '/index'), getF(id + '/blocks')]);
  if (!etab || !index || !blocks) return null;
  const T = new Uint32Array(await gunzip(etab));
  return (open[id] = { id, meta, T, index, blocks, shards: new Map() });
}

async function shard(d, sh) {
  if (d.shards.has(sh)) { const v = d.shards.get(sh); d.shards.delete(sh); d.shards.set(sh, v); return v; }
  const p = d.meta.shards[sh]; if (!p) return [];
  const rows = JSON.parse(new TextDecoder().decode(await gunzip(d.index.slice(p[0], p[0] + p[1]))));
  for (const r of rows) r.n = norm(r[0]);
  d.shards.set(sh, rows); if (d.shards.size > 24) d.shards.delete(d.shards.keys().next().value);
  return rows;
}

async function search(d, q) {
  const k = norm(q.trim()); if (!k) return [];
  const sh = (k + '  ').slice(0, 2);
  const rows = await shard(d, sh); if (!rows.length) return [];
  let lo = 0, hi = rows.length;
  while (lo < hi) { const m = (lo + hi) >> 1; if (rows[m].n < k) lo = m + 1; else hi = m; }
  const exact = [], pref = [];
  for (let i = lo; i < rows.length && rows[i].n.startsWith(k) && pref.length + exact.length < 400; i++) {
    (rows[i].n === k ? exact : pref).push(rows[i]);
  }
  const lq = q.trim().toLowerCase();
  exact.sort((a, b) => (b[0].toLowerCase() === lq) - (a[0].toLowerCase() === lq));
  pref.sort((a, b) => a[0].length - b[0].length || (a[0] < b[0] ? -1 : 1));
  const out = [];
  for (const r of exact.concat(pref)) {
    for (let j = 1; j < r.length; j++) out.push({ key: r[0], id: r[j][0], head: r[j][1] || '' });
    if (out.length >= 60) break;
  }
  return out;
}

async function entryHTML(d, id) {
  const blk = d.T[id * 3], off = d.T[id * 3 + 1], size = d.T[id * 3 + 2];
  const offs = d.meta.blockOffsets;
  const buf = new Uint8Array(await gunzip(d.blocks.slice(offs[blk], offs[blk + 1])));
  return new TextDecoder().decode(buf.subarray(off, off + size));
}

// ---------------------------------------------------------------- affichage
const host = el.entry; const root = host.attachShadow({ mode: 'open' });
const BASE = `:host{display:block}.e{font-family:Georgia,"Times New Roman",serif;font-size:17px;line-height:1.4;color:var(--fg);overflow-wrap:anywhere}
a{color:var(--acc);text-decoration:none}img{max-width:100%}
@media(prefers-color-scheme:dark){.e,.e *{color:var(--fg)!important;background:transparent!important;border-color:var(--line)!important}.e a,.e a *{color:var(--acc)!important}}`;
root.addEventListener('click', ev => {
  const a = ev.target.closest && ev.target.closest('a'); if (!a) return;
  ev.preventDefault();
  const h = a.getAttribute('href') || '';
  if (h.startsWith('bword://')) { const w = decodeURIComponent(h.slice(8)); lookup(w, true); }
});

function show(name) {
  for (const k of ['setup', 'results', 'view', 'home']) el[k].hidden = k !== name;
  el.clear.hidden = !el.q.value;
}

async function openEntry(d, id, label) {
  const html = (await entryHTML(d, id)).replace(/<script[\s\S]*?<\/script>/gi, '');
  root.innerHTML = `<style>${d.meta.css || ''}</style><style>${BASE}</style><div class="e">${html}</div>`;
  show('view'); window.scrollTo(0, 0);
  history.pushState({ v: 1 }, '');
  remember(d.id, id, label);
}
function leaveEntry() { show(el.q.value.trim() ? 'results' : 'home'); }
el.back.onclick = () => history.back();
addEventListener('popstate', () => { if (!el.view.hidden) leaveEntry(); });

function remember(did, id, label) {
  const k = 'rec-' + did; let l = []; try { l = JSON.parse(localStorage.getItem(k) || '[]'); } catch (e) {}
  l = [{ id, label }].concat(l.filter(x => x.id !== id)).slice(0, 30);
  localStorage.setItem(k, JSON.stringify(l));
}

async function lookup(word, fromLink) {
  const d = await openDict(cur); if (!d) return;
  el.q.value = word; el.clear.hidden = false;
  const r = await search(d, word);
  if (r.length) { await openEntry(d, r[0].id, r[0].head || r[0].key); if (fromLink) renderResults(r); }
  else { renderResults(r); }
}

function renderResults(r) {
  el.results.innerHTML = '';
  if (!r.length) { const li = document.createElement('li'); li.innerHTML = '<span class="empty">Aucun résultat.</span>'; el.results.append(li); }
  for (const x of r) {
    const li = document.createElement('li');
    const w = document.createElement('span'); w.className = 'w'; w.textContent = x.key;
    li.append(w);
    if (x.head && x.head !== x.key) { const t = document.createElement('span'); t.className = 'to'; t.textContent = '→ ' + x.head; li.append(t); }
    li.onclick = async () => { const d = open[cur]; await openEntry(d, x.id, x.head || x.key); };
    el.results.append(li);
  }
  show('results');
}

let timer;
el.q.addEventListener('input', () => {
  el.clear.hidden = !el.q.value;
  clearTimeout(timer); timer = setTimeout(runSearch, 60);
});
el.clear.onclick = () => { el.q.value = ''; el.clear.hidden = true; renderHome(); el.q.focus(); };
el.q.addEventListener('keydown', e => { if (e.key === 'Enter') { e.preventDefault(); el.q.blur(); const f = el.results.firstElementChild; if (f && f.onclick) f.onclick(); } });

async function runSearch() {
  const my = ++token; const q = el.q.value;
  if (!q.trim()) return renderHome();
  const d = await openDict(cur); if (!d) return renderSetup();
  const r = await search(d, q); if (my !== token) return;
  renderResults(r);
}

// ---------------------------------------------------------------- accueil / installation
function renderTabs() {
  el.tabs.innerHTML = '';
  for (const x of DICTS) {
    const b = document.createElement('button'); b.textContent = x.label; if (x.id === cur) b.className = 'on';
    b.onclick = () => { cur = x.id; localStorage.setItem('dico', cur); token++; renderTabs(); el.q.value ? runSearch() : renderHome(); };
    el.tabs.append(b);
  }
}
const mo = n => Math.round(n / 1048576);

async function renderHome() {
  token++;
  const d = await openDict(cur).catch(() => null); if (!d) return renderSetup();
  const info = DICTS.find(x => x.id === cur);
  let l = []; try { l = JSON.parse(localStorage.getItem('rec-' + cur) || '[]'); } catch (e) {}
  el.home.innerHTML = '';
  const intro = document.createElement('p'); intro.style.color = 'var(--mut)'; intro.textContent = info.hint + ' · ' + d.meta.count.toLocaleString('fr-FR') + ' entrées. Tape un mot, même conjugué ou au pluriel.';
  el.home.append(intro);
  if (l.length) {
    const h = document.createElement('h2'); h.textContent = 'Récents'; el.home.append(h);
    const c = document.createElement('div'); c.className = 'chips';
    for (const x of l) { const b = document.createElement('button'); b.textContent = x.label; b.onclick = () => openEntry(d, x.id, x.label); c.append(b); }
    el.home.append(c);
  }
  const h2 = document.createElement('h2'); h2.textContent = 'Stockage'; el.home.append(h2);
  const del = document.createElement('button'); del.className = 'btn sec'; del.textContent = 'Supprimer ce dictionnaire de l’iPhone';
  del.onclick = async () => { if (!confirm('Supprimer ' + info.label + ' ? Tu pourras le retélécharger.')) return; for (const e of ['meta', 'etab', 'index', 'blocks']) await delF(cur + '/' + e); delete open[cur]; renderHome(); };
  el.home.append(del);
  show('home');
}

async function renderSetup() {
  const info = DICTS.find(x => x.id === cur);
  let size = '≈ 55 Mo';
  el.setup.innerHTML = `<div class="card"><h3>${info.label}</h3><p>${info.hint}.</p><p>À télécharger une seule fois (${size}, Wi-Fi conseillé). Ensuite, tout marche sans internet.</p><button class="btn" id="dl">Télécharger</button><div id="prog" hidden><div class="bar"><i></i></div><p id="ptxt"></p></div></div>`;
  show('setup');
  $('dl').onclick = () => download(cur);
}

async function download(id) {
  const info = DICTS.find(x => x.id === id);
  const btn = $('dl'); btn.disabled = true; $('prog').hidden = false;
  const bar = el.setup.querySelector('.bar i'), txt = $('ptxt');
  try {
    if (!('DecompressionStream' in window)) throw new Error('Ton iPhone doit avoir iOS 16.4 ou plus récent.');
    if (navigator.storage && navigator.storage.persist) navigator.storage.persist();
    txt.textContent = 'Préparation…';
    const meta = await (await fetch(`data/${id}.meta.json`, { cache: 'no-cache' })).json();
    const total = meta.sizes.blocks + meta.sizes.etab + meta.sizes.index; let done = 0;
    for (const ext of ['etab', 'index', 'blocks']) {
      const resp = await fetch(`data/${id}.${ext}`); if (!resp.ok) throw new Error('Téléchargement impossible (' + resp.status + ')');
      const rd = resp.body.getReader(); const parts = [];
      for (;;) {
        const { done: fin, value } = await rd.read(); if (fin) break;
        parts.push(value); done += value.length;
        bar.style.width = (100 * done / total).toFixed(1) + '%'; txt.textContent = mo(done) + ' / ' + mo(total) + ' Mo';
      }
      await putF(id + '/' + ext, new Blob(parts));
    }
    await putF(id + '/meta', meta);
    delete open[id]; txt.textContent = 'Terminé.';
    await renderHome();
  } catch (e) {
    txt.textContent = 'Erreur : ' + (e.message || e) + ' Réessaie.'; btn.disabled = false;
  }
}

// ---------------------------------------------------------------- démarrage
renderTabs(); renderHome();
if ('serviceWorker' in navigator) navigator.serviceWorker.register('sw.js').catch(() => {});
