// Oracle: npm @actions/workflow-parser. stdin: JSON lines {ID,Kind,B64}; stdout: JSON lines {id,ok,msg,model}.
// Usage: PXNPM=<dir with node_modules> node oracle.mjs < cases.jsonl
// The schema of the package has no cache-mode: add it (allowed-values read, write, write-only, none) to workflow-root, job-factory and workflow-job.
// Node needs an import attribute for the JSON schema files of the package:
//   grep -rlE "from .*\.json" --include=*.js node_modules/@actions/*/dist | xargs sed -i -E "s/(from [^;]*\.json.);/\1 with { type: 'json' };/"
import {createRequire} from 'module'; import {pathToFileURL} from 'url'; import path from 'path'; import readline from 'readline'
const base = path.join(process.env.PXNPM, 'node_modules/@actions/workflow-parser/dist/')
const imp = p => import(pathToFileURL(base + p).href)
const {parseWorkflow, convertWorkflowTemplate, NoOperationTraceWriter} = await imp('index.js')
const {FeatureFlags} = await import(pathToFileURL(path.join(process.env.PXNPM, 'node_modules/@actions/expressions/dist/features.js')).href)
const {TemplateContext, TemplateValidationErrors} = await imp('templates/template-context.js')
const {getWorkflowSchema} = await imp('workflows/workflow-schema.js')
// Kind action: the template reader of the package with the runner's own action_yaml.json (env PXACTION), then the checks of ActionManifestManager (using, main, steps).
import fs from 'fs'
const {TemplateSchema} = await imp('templates/schema/index.js')
const {JSONObjectReader} = await imp('templates/json-object-reader.js')
const templateReader = await imp('templates/template-reader.js')
const {YamlObjectReader} = await imp('workflows/yaml-object-reader.js')
const actionSchema = process.env.PXACTION ? TemplateSchema.load(new JSONObjectReader(undefined, fs.readFileSync(process.env.PXACTION, 'utf8').replace(/^\uFEFF/, ''))) : null
function action(buf) {
  const ctx = new TemplateContext(new TemplateValidationErrors(), actionSchema, new NoOperationTraceWriter())
  const id = ctx.getFileId('a.yml')
  const rd = new YamlObjectReader(id, buf.toString('utf8'))
  if (rd.errors.length) return {ok: false, msg: 'YAML ' + rd.errors[0].message}
  const v = templateReader.readTemplate(ctx, 'action-root', rd, id)
  const errs = ctx.errors.getErrors()
  if (errs.length) return {ok: false, msg: errs[0].message}
  const get = (m, k) => { for (let i = 0; m && m.count !== undefined && i < m.count; i++) { const p = m.get(i); if (p.key.toString().toLowerCase() === k) return p.value } }
  const runs = get(v, 'runs')
  if (!runs) return {ok: false, msg: "Top level 'runs:' section is required"}
  const u = String(get(runs, 'using') ?? '').toLowerCase()
  if (u === 'composite') return get(runs, 'steps') ? {ok: true, model: {using: u, steps: get(runs, 'steps').count}} : {ok: false, msg: 'You are using a composite action but there are no steps provided in action.yml.'}
  if (/^node(12|16|20|24)$/.test(u)) return get(runs, 'main') ? {ok: true, model: {using: u}} : {ok: false, msg: 'no entry JavaScript file provided'}
  if (u === 'docker') return get(runs, 'image') ? {ok: true, model: {using: u}} : {ok: false, msg: 'no image provided'}
  return {ok: false, msg: `'using: ${u}' is not supported`}
}
const flags = new FeatureFlags({all: true})
for await (const line of readline.createInterface({input: process.stdin})) {
  if (!line) continue
  const c = JSON.parse(line)
  const o = {id: c.ID, ok: false}
  try {
    const buf = Buffer.from(c.B64, 'base64')
    if (c.Kind === 'action') { Object.assign(o, action(buf)); console.log(JSON.stringify(o)); continue }
    const ctx = new TemplateContext(new TemplateValidationErrors(), getWorkflowSchema(), new NoOperationTraceWriter())
    ctx.state.featureFlags = flags
    const r = parseWorkflow({name: 'w.yml', content: buf.toString('utf8')}, ctx)
    if (!r.value) o.msg = (r.context.errors.getErrors()[0] || {}).message || 'no value'
    else {
      const t = await convertWorkflowTemplate(r.context, r.value, undefined, {errorPolicy: 0, featureFlags: flags})
      const errs = r.context.errors.getErrors()
      if (errs.length) o.msg = errs.slice(0, 3).map(e => e.message).join(' | ')
      else {
        o.ok = true
        const jobs = {}
        for (const j of t.jobs || []) jobs[j.id.value] = {needs: (j.needs || []).map(n => n.value), steps: (j.steps || []).length, uses: j.ref ? j.ref.value : ''}
        const ev = {}; for (const k of Object.keys(t.events || {})) ev[k] = true
        o.model = {events: ev, jobs}
      }
    }
  } catch (e) { o.msg = 'THROW ' + e.message; o.thrown = true }
  console.log(JSON.stringify(o))
}
