// NO: second opinion for the static pass: matrix legs, leg names, runs-on and job if: per workflow file, by the GitHub rules, with npm yaml + @actions/expressions.
// Usage: PXNPM=<dir> node expand.mjs <col-dir> > legs.jsonl
import {pathToFileURL} from 'url'; import path from 'path'; import fs from 'fs'; import {createRequire} from 'module'
const nm = path.join(process.env.PXNPM, 'node_modules/'); const YAML = createRequire(nm)('yaml')
const base = nm + '@actions/expressions/dist/'; const imp = p => import(pathToFileURL(base + p).href)
const {Lexer} = await imp('lexer.js'), {Parser} = await imp('parser.js'), {Evaluator} = await imp('evaluator.js'), {wellKnownFunctions: F} = await imp('funcs.js')
const {NumberData} = await imp('data/number.js'), {StringData} = await imp('data/string.js'), {BooleanData} = await imp('data/boolean.js'), {Null} = await imp('data/null.js'), {Dictionary} = await imp('data/dictionary.js'), {Array: DA} = await imp('data/array.js')
const conv = v => v == null ? new Null() : typeof v === 'string' ? new StringData(v) : typeof v === 'number' ? new NumberData(v) : typeof v === 'boolean' ? new BooleanData(v) : Array.isArray(v) ? new DA(...v.map(conv)) : new Dictionary(...Object.entries(v).map(([key, x]) => ({key, value: conv(x)})))
const back = d => { switch (d.constructor.name) { case 'Null': return null; case 'Dictionary': { const o = {}; for (const p of d.pairs()) o[p.key] = back(p.value); return o } case 'Array': return d.values().map(back); default: return d.value } }
class Skip extends Error {}
const FN = new Map(['success', 'failure', 'always', 'cancelled'].map(n => [n, {name: n, description: '', minArgs: 0, maxArgs: 9, call: () => new BooleanData(n === 'success' || n === 'always')}]))
const names = ['github', 'needs', 'strategy', 'matrix', 'inputs', 'vars', 'env', 'secrets', 'runner', 'steps', 'job']
function ev(x, ctx, st) {
  for (const n of ['needs', 'strategy', 'inputs', 'vars', 'env', 'secrets', 'runner', 'steps', 'job']) if (!(n in ctx)) if (new RegExp('\\b' + n + '\\s*[.\\[]').test(x)) throw new Skip(n)
  if ((st ? /\bhashFiles\s*\(/i : /\b(success|failure|always|cancelled|hashFiles)\s*\(/i).test(x)) throw new Skip('fn')
  if (/github\.event\b(?!_)/.test(x)) throw new Skip('event')
  const t = new Lexer(x).lex(), e = new Parser(t.tokens, names, [...FN.values()]).parse()
  const c = new Dictionary(); for (const k of Object.keys(ctx)) c.add(k, conv(ctx[k]))
  return new Evaluator(e, c, new Map([...Object.entries(F), ...FN])).evaluate()
}
function tpl(s, ctx) { // whole expression keeps its type
  if (typeof s !== 'string') return s
  const m = /^\s*\$\{\{((?:[^}']|'[^']*'|\}(?!\}))*)\}\}\s*$/.exec(s); if (m) return back(ev(m[1], ctx))
  return s.replace(/\$\{\{((?:[^}']|'[^']*'|\}(?!\}))*)\}\}/g, (_, x) => ev(x, ctx).coerceString())
}
const deep = (v, c) => typeof v === 'string' ? tpl(v, c) : Array.isArray(v) ? v.map(x => deep(x, c)) : v && typeof v === 'object' ? Object.fromEntries(Object.entries(v).map(([k, x]) => [k, deep(x, c)])) : v
const eq = (a, b) => { if (a && typeof a === 'object') { if (!b || typeof b !== 'object') return false; const ka = Object.keys(a), kb = Object.keys(b); return Array.isArray(a) === Array.isArray(b) && ka.every(k => k in b && eq(a[k], b[k])) } return conv(a ?? null).coerceString().toLowerCase() === conv(b ?? null).coerceString().toLowerCase() }
function legs(mx) {
  const inc = mx.include || [], exc = mx.exclude || [], ks = Object.keys(mx).filter(k => k !== 'include' && k !== 'exclude')
  let L = ks.length ? [{}] : []
  for (const k of ks) { if (!Array.isArray(mx[k])) throw new Skip('axis'); L = L.flatMap(l => mx[k].map(v => ({...l, [k]: v}))) }
  L = L.filter(l => !exc.some(x => Object.keys(x).every(k => k in l && eq(x[k], l[k]))))
  const orig = L.map(l => ({...l})), extra = []
  for (const x of inc) { let hit = false
    L.forEach((l, i) => { if (Object.keys(x).every(k => !(k in orig[i]) || eq(x[k], orig[i][k])) ) { hit = true; for (const k of Object.keys(x)) if (!(k in orig[i])) l[k] = x[k] } })
    if (!hit) extra.push({...x}) }
  return [...L.map((l, i) => ({m: l, n: orig[i]})), ...extra.map(x => ({m: x, n: x}))]
}
const flat = v => v == null ? [''] : Array.isArray(v) ? v.flatMap(flat) : typeof v === 'object' ? Object.values(v).flatMap(flat) : [conv(v).coerceString()]
const C = process.argv[2]
for (const d of fs.readdirSync(C + '/src').sort()) for (const f of fs.readdirSync(`${C}/src/${d}/.github/workflows`).sort()) {
  if (!/\.ya?ml$/.test(f)) continue
  let y; try { y = YAML.parse(fs.readFileSync(`${C}/src/${d}/.github/workflows/${f}`, 'utf8'), {merge: false, maxAliasCount: -1}) } catch (e) { console.log(JSON.stringify({f: d + '/' + f, err: String(e.message).slice(0, 200)})); continue }
  const br = fs.readFileSync(`${C}/src/${d}/.git/HEAD`, 'utf8').trim().replace('ref: refs/heads/', '')
  const gh = {event_name: 'push', ref: 'refs/heads/' + br, ref_name: br, ref_type: 'branch', repository: '', repository_owner: '', actor: '', head_ref: '', base_ref: '', workflow: y.name}
  for (const [id, j] of Object.entries(y.jobs || {})) {
    const o = {f: d + '/' + f, id}
    try {
      let mx = j.strategy?.matrix; if (mx !== undefined) mx = deep(mx, {github: gh})
      const L = mx ? legs(mx) : [null]; if (mx && !L.length) L.push(null); o.legs = []
      for (const q0 of L) { const l = q0 && q0.m, sfx = q0 ? ' (' + flat(q0.n).filter(s => s !== '').join(', ') + ')' : ''; const c = {github: gh, matrix: l || {}}; const q = {matrix: l || {}}
        try { let nm = j.name != null ? conv(tpl(j.name, c)).coerceString().trim() : id; if (j.name == null || !/\$\{\{/.test(j.name)) nm += sfx === ' ()' ? '' : sfx; q.name = nm.length > 100 ? nm.slice(0, 97) + '...' : nm } catch (e) { q.name = null; q.ne = e.message }
        try { const r = deep(j['runs-on'], c); q.ro = r == null ? null : typeof r === 'string' ? [r] : Array.isArray(r) ? r : r } catch (e) { q.ro = null }
        q.coe = null; try { if ('continue-on-error' in j) q.coe = deep(j['continue-on-error'], c) } catch {}
        const S = {...c, runner: {os: 'Linux'}}; q.steps = (j.steps || []).map(st => { const r = {}
          const nm = st.name != null ? String(st.name) : st.uses != null ? 'Run ' + st.uses : 'Run ' + String(st.run ?? '').replace(/^\s+/, '').split(/\r?\n/)[0]
          try { r.n = String(tpl(nm.includes('${{') ? nm.replace(/^/, '\u0001') : nm, S)).replace('\u0001', '').trim() } catch { r.n = null }
          if ('if' in st) try { const x = typeof st.if === 'string' ? st.if.replace(/^\s*\$\{\{([\s\S]*)\}\}\s*$/, '$1') : String(st.if); const v = back(ev(x, S, 1)); r.i = !(v === null || v === false || v === 0 || v === '' || Number.isNaN(v)) } catch (e) { r.ie = e.message }
          return r })
        o.legs.push(q) }
    } catch (e) { o.skip = e.message }
    if ('if' in j) try { const s = typeof j.if === 'string' ? j.if.replace(/^\s*\$\{\{([\s\S]*)\}\}\s*$/, '$1') : null; if (s == null) o.if = String(j.if); else { const r = ev(s, {github: gh}); o.if = String(!r.falsy?.() ?? null); const v = back(r); o.if = String(!(v === null || v === false || v === 0 || v === '' || Number.isNaN(v))) } } catch (e) { o.ifskip = e.message }
    console.log(JSON.stringify(o))
  }
}
