// Oracle: npm @actions/expressions 0.3.62 with the runner's rules patched in where the package is known to differ
// (G15 numbers, -0, lazy arguments, one-for-one upper case, Newtonsoft escapes in toJSON, last case-variant key wins).
// Patch the package first: lexer.js value.replaceAll("''", "'") (it unescapes only one quote), result.js toUpperSpecial one-for-one per character.
// Usage: NANPM=<dir with node_modules> node oracle.mjs <ctx.json> [server] < exprs.jsonl   ({id,e} -> {id,v,err})
import {pathToFileURL} from 'url'; import path from 'path'; import fs from 'fs'; import readline from 'readline'
const base = path.join(process.env.NANPM, 'node_modules/@actions/expressions/dist/')
const imp = p => import(pathToFileURL(base + p).href)
const {Lexer} = await imp('lexer.js'), {Parser} = await imp('parser.js'), {Evaluator} = await imp('evaluator.js')
const {wellKnownFunctions: F} = await imp('funcs.js'), R = await imp('result.js')
const {Kind} = await imp('data/expressiondata.js'), {NumberData} = await imp('data/number.js'), {StringData} = await imp('data/string.js')
const {BooleanData} = await imp('data/boolean.js'), {Null} = await imp('data/null.js'), {Dictionary} = await imp('data/dictionary.js'), {Array: DArray} = await imp('data/array.js')
const server = process.argv[3] === 'server'
// .NET Double.ToString("G15")
export function g15(n) {
  if (Number.isNaN(n)) return 'NaN'
  if (!Number.isFinite(n)) return n > 0 ? 'Infinity' : '-Infinity'
  if (n === 0) return Object.is(n, -0) && !server ? '-0' : '0'
  const [m, e] = n.toExponential(14).split('e'); const x = +e, neg = m[0] === '-'
  let d = m.replace('-', '').replace('.', '').replace(/0+$/, '')
  let o
  if (x >= 15 || x < -4) { o = d[0] + (d.length > 1 ? '.' + d.slice(1) : '') + 'E' + (x < 0 ? '-' : '+') + String(Math.abs(x)).padStart(2, '0') }
  else if (x < 0) o = '0.' + '0'.repeat(-x - 1) + d
  else o = d.length <= x + 1 ? d + '0'.repeat(x + 1 - d.length) : d.slice(0, x + 1) + '.' + d.slice(x + 1)
  return (neg ? '-' : '') + o
}
NumberData.prototype.coerceString = function () { return g15(this.value) }
StringData.prototype.number = function () { // ParseNumber
  const s = this.value.trim()
  if (s === '') return 0
  if (/^[+-]?(\d+\.?\d*|\.\d+)([eE][+-]?\d+)?$/.test(s)) return Number(s)
  if (/^0x[0-9a-fA-F]+$/.test(s)) { const v = parseInt(s.slice(2), 16); return server ? v : v > 0xFFFFFFFF ? NaN : v | 0 }
  if (/^0o[0-7]+$/.test(s)) return parseInt(s.slice(2), 8)
  if (s === 'Infinity' || s === '+Infinity') return Infinity
  if (s === '-Infinity') return -Infinity
  return NaN
}
const up = s => [...s].map(c => { const u = c.toUpperCase(); return u.length === c.length && c !== 'ı' ? u : c }).join('')
function conv(v) { // JS value (from an order-keeping reader) -> data
  if (v === null || v === undefined) return new Null()
  if (typeof v === 'string') return new StringData(v)
  if (typeof v === 'number') return new NumberData(v)
  if (typeof v === 'boolean') return new BooleanData(v)
  if (Array.isArray(v)) return new DArray(...v.map(conv))
  return dict((v instanceof Pairs ? v.p : Object.entries(v)).map(([k, x]) => ({key: k, value: conv(x)})))
}
function dict(ps) {
  const out = []
  for (const p of ps) { const i = out.findIndex(q => q.key === p.key); if (i < 0) out.push({...p}); else if (!server) out[i].value = p.value }
  const o2 = []
  for (const p of out) { const i = o2.findIndex(q => up(q.key) === up(p.key)); if (i < 0) o2.push(p); else if (!server) o2[i].value = p.value }
  const d = new Dictionary(); for (const p of o2) { d.keys.push(p.key); d.v.push(p.value); d.indexMap[p.key.toLowerCase()] = d.v.length - 1 }
  return d
}
class Pairs { constructor(p) { this.p = p } }
function readJSON(s) { // strict JSON that keeps the order of integer-like keys and duplicates
  let i = 0; const ws = () => { while (/[ \t\r\n]/.test(s[i] ?? '')) i++ }
  const bad = () => { throw new Error('JSON ' + i) }
  const val = () => {
    ws(); const c = s[i]
    if (c === '{') { i++; const p = []; ws(); if (s[i] === '}') { i++; return new Pairs(p) }
      for (;;) { ws(); if (s[i] !== '"') bad(); const k = str(); ws(); if (s[i++] !== ':') bad(); p.push([k, val()]); ws(); if (s[i] === ',') { i++; continue } if (s[i++] === '}') return new Pairs(p); bad() } }
    if (c === '[') { i++; const a = []; ws(); if (s[i] === ']') { i++; return a }
      for (;;) { a.push(val()); ws(); if (s[i] === ',') { i++; continue } if (s[i++] === ']') return a; bad() } }
    if (c === '"') return str()
    if (!server) { const k = /^(NaN|-?Infinity)/.exec(s.slice(i)); if (k) { i += k[0].length; return Number(k[0]) } }
    const m = /^(true|false|null|-?(0|[1-9]\d*)(\.\d+)?([eE][+-]?\d+)?)/.exec(s.slice(i)); if (!m) bad(); i += m[0].length
    const n = JSON.parse(m[0]); return Object.is(n, -0) && m[0] === '-0' ? 0 : n
  }
  const str = () => { const m = /^"(?:[^"\\]|\\.)*"/s.exec(s.slice(i)); if (!m) bad(); i += m[0].length; return JSON.parse(m[0].replace(/[\x00-\x1f]/g, c => '\\u' + c.charCodeAt(0).toString(16).padStart(4, '0'))) }
  const v = val(); ws(); if (i < s.length) bad(); return v
}

F.fromjson = {...F.fromjson, call: a => { const s = a.coerceString(); if (s.trim() === '') throw new Error('empty'); return conv(readJSON(s)) }}
function toj(d, ind) {
  switch (d.kind) {
    case Kind.Null: return 'null'
    case Kind.Boolean: return String(d.value)
    case Kind.Number: return g15(d.value)
    case Kind.String: { let t = JSON.stringify(d.value).replace(/[\u0085\u2028\u2029]/g, c => server && c === '\u0085' ? c : '\\u' + c.charCodeAt(0).toString(16).padStart(4, '0'))
      return server ? t.replace(/[<>&]/g, c => '\\u00' + c.charCodeAt(0).toString(16)) : t }
    case Kind.Array: { const v = d.values(); return v.length ? '[\n' + v.map(x => ind + '  ' + toj(x, ind + '  ')).join(',\n') + '\n' + ind + ']' : '[]' }
    default: { const v = d.pairs(); return v.length ? '{\n' + v.map(p => ind + '  ' + toj(new StringData(p.key), '') + ': ' + toj(p.value, ind + '  ')).join(',\n') + '\n' + ind + '}' : '{}' }
  }
}
F.tojson = {...F.tojson, call: a => new StringData(toj(a, ''))}
const B = v => new BooleanData(v)
F.contains = {...F.contains, call: (l, r) => {
  if (l.primitive) return B(r.primitive && (server ? l.coerceString().toLowerCase().includes(r.coerceString().toLowerCase()) : up(l.coerceString()).includes(up(r.coerceString()))))
  return B(l.kind === Kind.Array && l.values().some(v => R.equals(r, v))) }}
F.startswith = {...F.startswith, call: (l, r) => B(l.primitive && r.primitive && up(l.coerceString()).startsWith(up(r.coerceString())))}
F.endswith = {...F.endswith, call: (l, r) => B(l.primitive && r.primitive && up(l.coerceString()).endsWith(up(r.coerceString())))}
const ctxRaw = fs.readFileSync(process.argv[2], 'utf8'), ctx = conv(readJSON(ctxRaw))
const names = ctx.keys
F.hashfiles = {name: 'hashFiles', minArgs: 1, maxArgs: 255, call: (...a) => new StringData(a.some(x => ['h.txt','h.*'].includes(x.coerceString())) ? process.env.NAHASH ?? 'H' : '')}
// Lazy arguments and a null receiver, as the runner.
const {default: _x, ...ev} = {}; void ev
const proto = Evaluator.prototype, oldIdx = proto.visitIndexAccess, oldCall = proto.visitFunctionCall
if (!server) {
  proto.visitIndexAccess = function (ia) {
    const o = this.eval(ia.expr); if (o.primitive && ia.index.constructor.name !== 'Star') return new Null()
    const keep = ia.expr; const res = oldIdx.call(new Proxy(this, {get: (t, k) => k === 'eval' ? n => n === keep ? o : t.eval(n) : t[k]}), ia); return res
  }
  proto.visitFunctionCall = function (fc) {
    const n = fc.functionName.lexeme.toLowerCase(), a = fc.args
    if (n === 'case') { for (let i = 0; i + 1 < a.length; i += 2) { const p = this.eval(a[i]); if (p.kind !== Kind.Boolean) throw new Error('case'); if (p.value) return this.eval(a[i + 1]) } return this.eval(a[a.length - 1]) }
    if (n === 'join' && a.length === 2) { const l = this.eval(a[0]); if (l.primitive || l.kind !== Kind.Array || l.values().length < 2) return F.join.call(l) }
    if (n === 'contains') { const l = this.eval(a[0]); if (!l.primitive && (l.kind !== Kind.Array || !l.values().length)) return B(false) }
    if ((n === 'startswith' || n === 'endswith') && !this.eval(a[0]).primitive) return B(false)
    if (n === 'format') { const f = this.eval(a[0]).coerceString(); const used = new Set([...f.replace(/\{\{|\}\}/g, '').matchAll(/\{(\d+)\}/g)].map(m => +m[1])); const vals = a.map((x, i) => i === 0 ? new StringData(f) : used.has(i - 1) ? this.eval(x) : new Null()); return F.format.call(...vals) }
    return oldCall.call(this, fc)
  }
}
const cache = new Map()
for await (const line of readline.createInterface({input: process.stdin})) {
  const {id, e} = JSON.parse(line); let o = {id}
  try {
    const lx = new Lexer(e).lex(), ast = new Parser(lx.tokens, names, [F.hashfiles]).parse()
    const fn = new Map([['hashfiles', F.hashfiles]])
    const r = new Evaluator(ast, ctx, fn).evaluate()
    o.v = r.kind === Kind.String ? 's:' + r.value : r.primitive ? 'x:' + r.coerceString() : 'x:' + min(r)
  } catch (x) { o.v = ''; o.err = String(x.message).slice(0, 200) }
  process.stdout.write(JSON.stringify(o) + '\n')
}
function min(d) { // compact JSON with sorted keys
  if (d.primitive) return d.kind === Kind.Number ? g15(d.value) : toj(d, '')
  if (d.kind === Kind.Array) return '[' + d.values().map(min).join(',') + ']'
  return '{' + d.pairs().sort((a, b) => a.key < b.key ? -1 : 1).map(p => JSON.stringify(p.key) + ':' + min(p.value)).join(',') + '}'
}
