#!/usr/bin/env python3
"""LN: mutation testing of workflows. Twelve green base repositories (findings/ln_bases), one small edit each, GitHub against lci.

ln_mut.py list                 mutants per operator and base (no files written)
ln_mut.py gen [seed]           writes fixtures/ln-bNN (m000 = base, then the sampled mutants) and findings/ln_mutants.json
ln_mut.py gh <fixture>...      waits for the runs of out/<fixture>/meta.json, reads jobs and log archives -> out/<fixture>/ln-gh.json
ln_mut.py run <fixture> <mode>[,old] [m001,m002]   lci (default | isolate | hosted) -> $LN/res/<fixture>-<mode>.json
ln_mut.py cmp <fixture>...     compares; $LN/res/cmp.json
ln_mut.py table                detection table and ranking of the known issues, from cmp.json
Publish with: harness/linux_host.py publish <fixture>. Env: LN = scratch folder, LCI = binary, LCI_OLD = old binary.
"""
import copy, fcntl, glob, hashlib, io, json, os, random, re, shutil, subprocess, sys, time, zipfile
import concurrent.futures as cf
import yaml
LOADER = getattr(yaml, 'CSafeLoader', yaml.SafeLoader)
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HERE = os.path.dirname(os.path.abspath(__file__))
BASES = os.path.join(HERE, 'ln_bases')
MAIN = '.github/workflows/main.yml'

# ---------------------------------------------------------------- operators: name -> who makes the edit
OPS = {
 'step-del': 'person removes a step that looks unused', 'step-dup': 'copy and paste of a step, not adapted', 'step-swap': 'steps reordered in a clean-up', 'step-move': 'step moved to the end or the start of the job',
 'job-del': 'job removed, the other jobs still name it', 'job-dup': 'job copied under a new name',
 'needs-del': 'agent removes needs to run jobs in parallel', 'needs-drop': 'one item of a needs list removed', 'id-del': 'id removed as noise', 'if-del': 'condition removed to test something',
 'with-del': 'one input removed', 'env-del': 'one env line removed', 'output-del': 'one outputs line removed', 'strategy-del': 'matrix key, include, exclude or fail-fast removed',
 'dir-shell-del': 'defaults, working-directory or shell removed', 'perm-edit': 'permission dropped, misspelled or lowered', 'coe-edit': 'continue-on-error, timeout or fail-fast changed',
 'secrets-del': 'secrets line of a call removed', 'decl-del': 'required, type or default of an input removed', 'body-del': 'run or uses line removed, block of with or env removed', 'on-edit': 'trigger or branch filter edited',
 'typo-id': 'letter lost in a step id (one place)', 'typo-output': 'letter lost in an output name (one place)', 'typo-job': 'letter lost in a job name (one place)', 'typo-input': 'letter lost in an input name (one place)',
 'typo-matrix': 'letter lost in a matrix key (one place)', 'typo-env': 'letter lost in a variable name (one place)', 'typo-secret': 'letter lost in a secret name (one place)', 'typo-artifact': 'letter lost in an artifact name or cache prefix (one place)',
 'sep-swap': 'hyphen for underscore or the other way (one place)', 'case-name': 'wrong letter case of a name (one place)', 'case-value': 'wrong letter case of a value',
 'op-eq': '== for != or the other way', 'op-andor': '&& for || or the other way', 'op-not': '! lost', 'fn-status': 'always(), failure(), success(), cancelled() exchanged', 'fn-typo': 'function name misspelled',
 'ctx-typo': 'context or property misspelled (output for outputs)', 'ctx-swap': 'outcome for conclusion, result for outcome', 'lit-quote': "'true' for true in an expression, or the other way", 'dquote': 'double quotes in an expression',
 'dollar-del': '$ before {{ forgotten', 'brace-del': 'one brace of }} lost', 'expr-part': '${{ }} around a part of a condition', 'expr-wrap': '${{ }} removed or added around a value', 'var-expr': '$VAR for ${{ env.VAR }} or the other way',
 'quote-flip': 'quotes added to or removed from a value', 'bool-flip': 'true for false', 'bool-word': 'yes, on, True for true', 'num-edit': 'number changed',
 'glob-edit': 'glob made narrower or wider', 'cachekey-edit': 'cache key or restore key changed', 'path-edit': 'path with or without ./, trailing slash, absolute', 'decl-edit': 'type, default or required flag changed',
 'uses-ver': 'version of an action changed', 'uses-form': 'form of uses changed (no ./, no owner, .yml lost)', 'matrix-val': 'matrix list value added or removed', 'fmt-key': 'key misspelled (need, step, run_on)',
 'indent': 'a line or block indented by 2 more or less', 'scalar-style': '| for > or no block sign', 'list-scalar': 'list written as text', 'dup-key': 'line duplicated in a mapping', 'dash-del': 'dash of a list item lost',
 'script-del': 'line of a script removed', 'script-redirect': '>> for > on a command file', 'script-file': 'GITHUB_ENV for GITHUB_OUTPUT, or misspelled', 'script-quote': 'single for double quotes in a script, or quotes lost',
 'env-move': 'env moved to another level', 'conc-edit': 'concurrency group or cancel-in-progress edited',
}


class Doc:
    """Lines of one YAML file with indentation, YAML path and block scalars."""
    def __init__(s, text):
        s.text = text; s.L = text.split('\n'); s.info = []
        stack, block, cnt = [], None, {}
        for i, l in enumerate(s.L):
            st = l.strip(); ind = len(l) - len(l.lstrip(' '))
            if block is not None and (not st or ind > block):
                s.info.append(dict(ind=ind, script=True, key=None, val=st, item=False, path=stack and stack[-1][1] or ())); continue
            block = None
            if not st or st.startswith('#'):
                s.info.append(dict(ind=ind, script=False, key=None, val='', item=False, path=())); continue
            item = st.startswith('- ')
            while stack and stack[-1][0] >= ind: stack.pop()
            par = stack[-1][1] if stack else ()
            kind, body = ind, st
            if item:
                n = cnt.get((par, ind), 0); cnt[(par, ind)] = n + 1
                par = par + (n,); stack.append((ind, par)); body = st[2:]; kind = ind + 2
            m = re.match(r'^("?[\w${}. -]+?"?):(?: +(.*))?$', body)
            if m and not body.startswith(('"', "'")):
                key, val = m.group(1), m.group(2) or ''; p = par + (key,); stack.append((kind, p))
            else:
                key, val, p = None, body, par
            if re.match(r'^[|>][+-]?$', val): block = kind
            s.info.append(dict(ind=ind, script=False, key=key, val=val, item=item, path=p))

    def end(s, i):
        """First line after the block that starts at line i."""
        n = s.info[i]['ind'] + (2 if s.info[i]['item'] and False else 0); j = i + 1
        while j < len(s.L) and (not s.L[j].strip() or s.info[j]['ind'] > n) and not (j == len(s.L) - 1 and not s.L[j]): j += 1
        return j

    def kend(s, i):
        """End of the key block at line i (first key of an item: the rest of the item is not part of it)."""
        x = s.info[i]
        if not x['item']: return s.end(i)
        n = x['ind'] + 2; j = i + 1
        while j < len(s.L) and s.L[j].strip() and s.info[j]['ind'] > n: j += 1
        return j

    def drop(s, i):
        """Text without the key at line i."""
        x = s.info[i]; j = s.kend(i); L = list(s.L)
        if x['item']:
            if j >= len(L) or s.info[j]['ind'] != x['ind'] + 2 or not L[j].strip(): return '\n'.join(L[:i] + L[j:])
            L[j] = ' ' * x['ind'] + '- ' + L[j].lstrip()
        L = L[:i] + L[j:]
        # an empty parent mapping goes too
        d = Doc('\n'.join(L)); k = i - 1
        while k >= 0 and not L[k].strip(): k -= 1
        if k >= 0 and d.info[k]['key'] and not d.info[k]['val'] and not d.info[k]['script'] and d.kend(k) == k + 1 and d.info[k]['key'] not in ('push', 'pull_request', 'workflow_dispatch') and not (d.info[k]['path'][:1] == ('on',)):
            return d.drop(k)
        return '\n'.join(L)

    def sub(s, i, new): L = list(s.L); L[i] = new; return '\n'.join(L)


def steps_of(d):
    """[(job, start, end)] of the step items, by job."""
    out = {}
    for i, x in enumerate(d.info):
        p = x['path']
        if x['item'] and not x['script'] and len(p) >= 2 and 'steps' in p:
            k = p.index('steps')
            if len(p) in (k + 2, k + 3) and isinstance(p[k + 1], int) and (len(p) == k + 2 or isinstance(p[k + 2], str)): out.setdefault(p[:k], []).append((i, d.end(i)))
    return out


def spans(line):
    """Parts of a line that are expressions."""
    m = [(a.start(), a.end()) for a in re.finditer(r'\$\{\{.*?\}\}', line)]
    if not m and re.match(r'^\s*(- )?if: ', line): m = [(line.index('if: ') + 4, len(line))]
    return m


def names(d):
    """kind -> names that the file defines or uses."""
    N = {k: set() for k in ('id', 'output', 'job', 'input', 'matrix', 'env', 'secret', 'artifact')}
    for x in d.info:
        p, k = x['path'], x['key']
        if x['script'] or not k: 
            continue
        if k == 'id': N['id'].add(x['val'])
        if len(p) == 2 and p[0] == 'jobs': N['job'].add(k)
        if len(p) >= 2 and p[-2] == 'outputs': N['output'].add(k)
        if len(p) >= 2 and p[-2] == 'env': N['env'].add(k)
        if len(p) >= 2 and p[-2] in ('with', 'inputs'): N['input'].add(k)
        if len(p) >= 2 and p[-2] == 'secrets': N['secret'].add(k)
        if len(p) >= 2 and (p[-2] == 'matrix' or p[-2] in ('include', 'exclude') or isinstance(p[-2], int) and len(p) > 3 and p[-3] in ('include', 'exclude')) and k not in ('include', 'exclude'): N['matrix'].add(k)
    N['output'] |= set(re.findall(r'\.outputs\.([\w-]+)', d.text)) - {'cache-hit', 'cache-primary-key', 'cache-matched-key', 'result'}
    N['env'] |= set(re.findall(r'"([A-Z_]+)=', d.text))
    N['artifact'] = set(re.findall(r'^\s+name: ([a-z]+(?:-)?)(?=$|\$)', d.text, re.M)) & {'site', 'report-'} | set(re.findall(r'@ID@-([a-z]+)-', d.text))
    for k in N: N[k] = {n for n in N[k] if n and re.match(r'^[A-Za-z_][\w-]*$', n)}
    return N


OCC = {'id': r'(?:id: |steps\.)({n})(?![\w-])', 'job': r'(?:^  |needs\.|jobs\.|needs: \[?|(?<=[\w], )|- )({n})(?=[\],:.\s]|$)', 'input': r'(?:^\s+|inputs\.)({n})(?=: |:$|[\s}})]|$)', 'matrix': r'(?:^\s+(?:- )?|matrix\.)({n})(?![\w-])',
       'secret': r'(?:^\s+|secrets\.)({n})(?![\w-])', 'output': r'(?:outputs\.|^\s+|"|name=)({n})(?=[=:\s}}]|$|\s)', 'env': r'(?:^\s+|env\.|\$\{{?|\$|")({n})(?![\w-])', 'artifact': r'(?:name: |pattern: |@ID@-)({n})'}


def occurrences(d, kind, n):
    rx = re.compile(OCC[kind].format(n=re.escape(n)), re.M)
    for i, l in enumerate(d.L):
        x = d.info[i]
        for m in rx.finditer(l):
            a, b = m.span(1); pre = l[:a]
            if kind == 'job' and pre.strip().endswith('-') and x['path'][-1:] != () and 'needs' not in x['path']: continue
            if kind == 'job' and re.match(r'^  $', pre) and x['path'][:1] != ('jobs',): continue
            if kind == 'input' and not pre.endswith('inputs.') and not (len(x['path']) >= 2 and x['path'][-2] in ('with', 'inputs')): continue
            if kind == 'secret' and not pre.endswith('secrets.') and not (len(x['path']) >= 2 and x['path'][-2] == 'secrets'): continue
            if kind == 'output' and pre.strip() == '' and not (len(x['path']) >= 2 and x['path'][-2] == 'outputs'): continue
            if kind == 'output' and pre.endswith('"') and l[b:b + 1] != '=' and l[b:b + 2] != '<<': continue
            if kind == 'env' and pre.strip() == '' and not (len(x['path']) >= 2 and x['path'][-2] == 'env'): continue
            if kind == 'env' and pre.endswith('"') and l[b:b + 1] != '=': continue
            if kind == 'matrix' and not pre.endswith('matrix.') and 'matrix' not in x['path']: continue
            yield i, a, b


def mutants(text, fname):
    """[(op, line, description, new text)]"""
    d = Doc(text); R = []
    is_action = fname.endswith('action.yml')

    def add(op, i, desc, new):
        if new != text: R.append((op, i, desc, new))

    def rep(op, i, a, b, new, desc=None):
        l = d.L[i]; add(op, i, desc or f'{l[a:b]!r} -> {new!r}', d.sub(i, l[:a] + new + l[b:]))

    # --- steps and jobs
    for job, S in steps_of(d).items():
        for n, (a, b) in enumerate(S):
            blk = d.L[a:b]; what = d.L[a].strip()[2:]
            add('step-del', a, f'step deleted: {what}', '\n'.join(d.L[:a] + d.L[b:]))
            add('step-dup', a, f'step duplicated: {what}', '\n'.join(d.L[:b] + blk + d.L[b:]))
            if n + 1 < len(S):
                a2, b2 = S[n + 1]; add('step-swap', a, f'step swapped with the next: {what}', '\n'.join(d.L[:a] + d.L[a2:b2] + blk + d.L[b2:]))
            if n + 2 < len(S): e = S[-1][1]; add('step-move', a, f'step moved to the end: {what}', '\n'.join(d.L[:a] + d.L[b:e] + blk + d.L[e:]))
            if n >= 2: s0 = S[0][0]; add('step-move', a, f'step moved to the start: {what}', '\n'.join(d.L[:s0] + blk + d.L[s0:a] + d.L[b:]))
    for i, x in enumerate(d.info):
        l, p, k, v = d.L[i], x['path'], x['key'], x['val']
        if x['script'] or not l.strip():
            continue
        ingrp = lambda *g: len(p) >= 2 and p[-2] in g
        if len(p) == 2 and p[0] == 'jobs' and not x['item']:
            e = d.end(i); add('job-del', i, f'job deleted: {k}', '\n'.join(d.L[:i] + d.L[e:])); add('job-dup', i, f'job duplicated: {k}', '\n'.join(d.L[:e] + [f'  {k}-2:'] + d.L[i + 1:e] + d.L[e:]))
        if not k:
            if x['item'] and 'needs' in p: add('needs-drop', i, f'needs item dropped: {v}', '\n'.join(d.L[:i] + d.L[i + 1:]))
            if x['item'] and l.strip().startswith('- '):
                add('dash-del', i, f'dash lost: {v}', d.sub(i, l.replace('- ', '  ', 1)))
                if 'on' in p[:1]:
                    q = v.strip("'\""); add('glob-edit', i, f'{v} -> *', d.sub(i, l.replace(v, "'*'"))); add('glob-edit', i, f'{v} -> {q.replace("**", "*")}', d.sub(i, l.replace(v, "'" + q.replace('**', '*') + "'")))
                    add('on-edit', i, f'filter item deleted: {v}', '\n'.join(d.L[:i] + d.L[i + 1:]))
            continue
        D = lambda op, desc=None: add(op, i, desc or f'deleted: {".".join(map(str, p[-2:]))}: {v[:40]}', d.drop(i))
        if k == 'needs':
            D('needs-del')
            for it in re.findall(r'[\w-]+', v) if v.startswith('[') else []:
                rest = [q for q in re.findall(r'[\w-]+', v) if q != it]; add('needs-drop', i, f'needs: {v} -> [{", ".join(rest)}]', d.sub(i, l.replace(v, '[' + ', '.join(rest) + ']')))
        if k == 'id': D('id-del')
        if k == 'if' or k == 'post-if': D('if-del')
        if ingrp('with'): D('with-del')
        if ingrp('env'): D('env-del')
        if ingrp('outputs'): D('output-del')
        if 'strategy' in p and k not in ('strategy', 'fail-fast', 'max-parallel'): D('strategy-del')
        if k in ('defaults', 'working-directory', 'shell'): D('dir-shell-del')
        if k == 'strategy' or k == 'services' or k == 'outputs' and len(p) == 3: D('body-del')
        if k in ('run', 'uses', 'with', 'env', 'steps', 'using', 'main', 'post', 'value', 'runs-on'): D('body-del')
        if k in ('secrets', ) or ingrp('secrets') : D('secrets-del')
        if len(p) >= 3 and p[-3] in ('inputs', 'secrets', 'outputs') and k in ('required', 'type', 'default', 'description') and (is_action or p[0] == 'on'): D('decl-del')
        if ingrp('permissions'):
            D('perm-edit'); add('perm-edit', i, f'{k}: {v} -> none', d.sub(i, l.replace(v, 'none'))); add('perm-edit', i, f'{k}: {v} -> reed', d.sub(i, l.replace(v, 'reed')))
            if k == 'contents': add('perm-edit', i, 'contents -> content', d.sub(i, l.replace('contents', 'content')))
        if k == 'permissions': add('perm-edit', i, 'permissions: {}', '\n'.join(d.L[:i] + ['permissions: {}'] + d.L[d.end(i):])); add('perm-edit', i, 'permissions: read-only', '\n'.join(d.L[:i] + ['permissions: read-only'] + d.L[d.end(i):]))
        if k == 'continue-on-error': D('coe-edit')
        if k == 'timeout-minutes':
            for w in ('0', '-1', '5m', '1', "'5'"): add('coe-edit', i, f'timeout-minutes: {v} -> {w}', d.sub(i, l.replace(v, w)))
        if k in ('fail-fast', 'max-parallel'): D('coe-edit'); add('coe-edit', i, f'{k}: {v} -> 0', d.sub(i, l.replace(v, '0')))
        if k == 'fail-fast': add('coe-edit', i, 'fail-fast flipped', d.sub(i, l.replace(v, 'true' if v == 'false' else 'false')))
        if k == 'run' and p[0] == 'jobs' and p[2:3] == ('steps',) and 'Name' not in v: add('coe-edit', i, 'continue-on-error: true added to a step', '\n'.join(d.L[:i] + [' ' * (x['ind'] + (2 if x['item'] else 0)) + 'continue-on-error: true'] + d.L[i:]) if not x['item'] else text)
        # --- triggers
        if p[:1] == ('on',) and not is_action and 'workflow_call' not in p:
            if len(p) == 3: D('on-edit')
            if k == 'push': add('on-edit', i, 'push -> pull_request', d.sub(i, l.replace('push', 'pull_request'))); add('on-edit', i, 'push -> pushed', d.sub(i, l.replace('push', 'pushed')))
            if k in ('branches', 'tags', 'branches-ignore', 'paths', 'paths-ignore', 'tags-ignore'):
                add('on-edit', i, f'{k} -> branch', d.sub(i, l.replace(k, 'branch'))); add('on-edit', i, f'{k} -> flipped', d.sub(i, l.replace(k, k[:-7] if k.endswith('-ignore') else k + '-ignore')))
                if v.startswith('['): add('glob-edit', i, f'{v} -> main', d.sub(i, l.replace(v, '[main]'))); add('glob-edit', i, f'{v} ** -> *', d.sub(i, l.replace('**', '*')))
            if k == 'on' and v: add('on-edit', i, f'on: {v} -> on: [push, pull-request]', d.sub(i, l.replace(v, '[push, pull-request]'))); add('on-edit', i, f'on: {v} -> pull_request', d.sub(i, 'on: pull_request'))
        # --- values
        if re.match(r'^(true|false)$', v):
            o = 'false' if v == 'true' else 'true'; add('bool-flip', i, f'{k}: {v} -> {o}', d.sub(i, l[:len(l) - len(v)] + o))
            for w in ({'true': ('yes', 'True', 'on', '1'), 'false': ('no', 'False', 'off', '0')}[v]): add('bool-word', i, f'{k}: {v} -> {w}', d.sub(i, l[:len(l) - len(v)] + w))
        if re.match(r'^-?[\d.]+$', v) and k != 'timeout-minutes':
            pre = l[:len(l) - len(v)]
            for w in ('0', '-1', '99', v + '.5' if '.' not in v else v[:-1]): add('num-edit', i, f'{k}: {v} -> {w}', d.sub(i, pre + w))
        if re.match(r"^(['\"]).*\1$", v) and k != 'run': add('quote-flip', i, f'{k}: {v} unquoted', d.sub(i, l[:len(l) - len(v)] + v[1:-1]))
        elif re.match(r'^(true|false|[\d.]+)$', v): add('quote-flip', i, f"{k}: '{v}'", d.sub(i, l[:len(l) - len(v)] + "'" + v + "'"))
        elif v.startswith('[') and re.search(r"\d|'", v): add('quote-flip', i, f'{k}: quotes in list flipped', d.sub(i, l.replace(v, v.replace("'", '') if "'" in v else re.sub(r'(\d+)', r"'\1'", v))))
        elif v and not re.match(r'^[\[|>&*{]', v) and k in ('runs-on', 'needs', 'uses', 'if') and "'" not in v: add('quote-flip', i, f'{k}: "{v}"', d.sub(i, l[:len(l) - len(v)] + '"' + v + '"'))
        if v.startswith('[') and ingrp('matrix'):
            it = [q.strip() for q in v[1:-1].split(',')]
            if k != 'os':
                add('matrix-val', i, f'{k}: first value removed', d.sub(i, l.replace(v, '[' + ', '.join(it[1:]) + ']'))); add('matrix-val', i, f'{k}: last value removed', d.sub(i, l.replace(v, '[' + ', '.join(it[:-1]) + ']')))
                add('matrix-val', i, f'{k}: value repeated', d.sub(i, l.replace(v, '[' + ', '.join(it + it[-1:]) + ']')))
            add('matrix-val', i, f'{k}: empty list', d.sub(i, l.replace(v, '[]'))); add('list-scalar', i, f'{k}: {v} as text', d.sub(i, l.replace(v, ', '.join(it))))
        elif v.startswith('['): add('list-scalar', i, f'{k}: {v} as text', d.sub(i, l.replace(v, v[1:-1])))
        elif k in ('needs', 'branches') and v: add('list-scalar', i, f'{k}: [{v}]', d.sub(i, l.replace(v, '[' + v + ']')))
        if x['item'] is False and v and '{{' not in v and k not in ('name', 'description', 'timeout-minutes') and not v.startswith(('|', '>', '[')): add('dup-key', i, f'line duplicated: {l.strip()[:50]}', '\n'.join(d.L[:i + 1] + d.L[i:]))
        if x['item'] and k: add('dash-del', i, f'dash lost: {l.strip()[2:42]}', d.sub(i, l.replace('- ', '  ', 1)))
        if k in ('needs', 'steps', 'runs-on', 'outputs', 'strategy', 'matrix', 'with', 'env', 'run', 'uses', 'if', 'defaults', 'working-directory', 'continue-on-error', 'services', 'secrets', 'using', 'inputs', 'include', 'exclude', 'fail-fast', 'options', 'ports', 'required', 'default', 'shell', 'value'):
            bad = {'needs': 'need', 'steps': 'step', 'runs-on': 'runs_on', 'outputs': 'output', 'strategy': 'strategies', 'matrix': 'matrics', 'with': 'wiht', 'env': 'envs', 'run': 'runs', 'uses': 'use', 'if': 'when', 'defaults': 'default', 'working-directory': 'working_directory',
                   'continue-on-error': 'continue_on_error', 'services': 'service', 'secrets': 'secret', 'using': 'use', 'inputs': 'input', 'include': 'includes', 'exclude': 'excludes', 'fail-fast': 'failfast', 'options': 'option', 'ports': 'port', 'required': 'require', 'default': 'defaults', 'shell': 'Shell', 'value': 'values'}[k]
            add('fmt-key', i, f'key {k} -> {bad}', d.sub(i, l.replace(k, bad, 1)))
        # --- indentation
        e = d.kend(i) if not x['item'] else d.end(i)
        for a, b, w in ((i, e, 'block'), (i, i + 1, 'line')):
            if w == 'line' and e == i + 1: continue
            add('indent', i, f'{w} indented 2 more: {l.strip()[:40]}', '\n'.join(d.L[:a] + ['  ' + q if q else q for q in d.L[a:b]] + d.L[b:]))
            if x['ind'] >= 2: add('indent', i, f'{w} indented 2 less: {l.strip()[:40]}', '\n'.join(d.L[:a] + [q[2:] if q.startswith('  ') else q for q in d.L[a:b]] + d.L[b:]))
        if v in ('|', '>-', '|-', '>'):
            for w in {'|': ('>', '|-', ''), '>-': ('|', '>', '')}.get(v, ()): add('scalar-style', i, f'{k}: {v} -> {w or "nothing"}', d.sub(i, l[:len(l) - len(v)].rstrip() + (' ' + w if w else '')))
        # --- uses
        if k == 'uses':
            m = re.match(r'^(actions/[\w/-]+)@(v)(\d+)$', v); pre = l[:len(l) - len(v)]
            if m:
                g = int(m[3])
                for w in (f'@v{g - 1}', '@v99', '@main', '@latest', f'@{g}', f'@v{g}.0.0', ''): add('uses-ver', i, f'{v} -> {m[1]}{w}', d.sub(i, pre + m[1] + w))
                for w in (v.replace('actions/', 'action/'), v.split('/', 1)[1], v.replace('-', '_'), v.replace('@', ' @')): add('uses-form', i, f'{v} -> {w}', d.sub(i, pre + w)) if w != v else None
            elif v.startswith('./'):
                for w in (v[2:], v + '/', v + '@v1', v.replace('.yml', ''), v[1:], v.replace('.github/', 'github/'), v + '/action.yml' if 'actions' in v else v.replace('.yml', '.yaml')): add('uses-form', i, f'{v} -> {w}', d.sub(i, pre + w)) if w != v else None
        # --- paths, globs, keys
        if k in ('path', 'working-directory', 'go-version-file', 'main', 'post', 'cache-dependency-path') and v and v != '|':
            pre = l[:len(l) - len(v)]; c = v.rstrip('/')
            W = ['./' + c, c + '/' if v == c else c, c + '/sub', '../' + c]
            if k != 'path' or 'upload' in d.text[max(0, d.text.find(l) - 120):d.text.find(l)]: W.append('/' + c)
            for w in W: add('path-edit', i, f'{k}: {v} -> {w}', d.sub(i, pre + w)) if w != v else None
        if k == 'pattern' and v:
            for w in ('report', '*', 'report-?', 'reports-*', 'report-[0-9]'): add('glob-edit', i, f'{v} -> {w}', d.sub(i, l.replace(v, w)))
        if k == 'key' and 'cache' in d.text:
            for a, w in (('hashFiles(', 'hashFiles(\'nope\', '), ("**/deps.lock", 'deps.lock'), (' ', '  ', ), ('github.sha', 'github.run_id'), ('runner.os', 'runner.arch'), ('v1', 'v2'), ('-none', '')):
                if a in v and a != ' ': add('cachekey-edit', i, f'key: {a} -> {w}', d.sub(i, l.replace(a, w)))
            add('cachekey-edit', i, 'key: suffix added', d.sub(i, l + '-new')); add('cachekey-edit', i, 'key: comma', d.sub(i, l + ',x'))
        if k == 'restore-keys': add('cachekey-edit', i, 'restore-keys deleted', d.drop(i)); add('cachekey-edit', i, 'restore-keys as text', '\n'.join(d.L[:i] + [l.replace(' |', ' ' + d.L[i + 1].strip())] + d.L[d.end(i):]))
        # --- declarations
        if len(p) >= 3 and p[-3] in ('inputs', 'secrets') and (is_action or p[0] == 'on'):
            pre = l[:len(l) - len(v)]
            if k == 'type':
                for w in ('string', 'boolean', 'number', 'choice', 'bool', 'String'): add('decl-edit', i, f'type: {v} -> {w}', d.sub(i, pre + w)) if w != v else None
            if k == 'required': o = 'false' if v == 'true' else 'true'; add('decl-edit', i, f'{p[-2]}.required -> {o}', d.sub(i, pre + o))
            if k == 'default':
                for w in ("''", 'other', '3', 'true'): add('decl-edit', i, f'{p[-2]}.default: {v} -> {w}', d.sub(i, pre + w)) if w != v else None
            if k == 'type' and not any(y['path'] == p[:-1] + ('required',) for y in d.info): add('decl-edit', i, f'{p[-2]}: required: true added', '\n'.join(d.L[:i] + [' ' * x['ind'] + 'required: true'] + d.L[i:]))
        # --- concurrency, env levels
        if k == 'cancel-in-progress' or ingrp('concurrency') and k == 'group':
            D('conc-edit')
            if k == 'group':
                for w in ('${{ github.workflow }}', "''", '${{ env.APP_ENV }}', '${{ github.job }}-@ID@'): add('conc-edit', i, f'group -> {w}', d.sub(i, l.replace(v, w)))
                for j, y in enumerate(d.info):
                    if y['key'] == 'runs-on': add('conc-edit', j, 'the same group on a job too', '\n'.join(d.L[:j] + ['    concurrency: ' + v] + d.L[j:]))
        if k == 'runs-on' and p[0] == 'jobs' and 'concurrency:' not in d.text: add('conc-edit', i, 'concurrency by job name added', '\n'.join(d.L[:i] + ['    concurrency:', '      group: @ID@-shared', '      cancel-in-progress: true'] + d.L[i:]))
        if k == 'env' and not v and not is_action:
            e = d.kend(i); blk = [q.strip() for q in d.L[i + 1:e]]; rest = Doc('\n'.join(d.L[:i] + d.L[e:])) if not x['item'] else None
            if rest:
                for j, y in enumerate(rest.info):
                    if y['key'] == 'jobs' and len(y['path']) == 1 and p != ('env',) and not any(z['path'] == ('env',) for z in rest.info): add('env-move', i, 'env moved to the workflow', '\n'.join(rest.L[:j] + ['env:'] + ['  ' + q for q in blk] + rest.L[j:]))
                    if y['key'] == 'runs-on' and p[:2] != y['path'][:2] and not any(z['path'] == y['path'][:2] + ('env',) for z in rest.info): add('env-move', i, f'env moved to job {y["path"][1]}', '\n'.join(rest.L[:j] + ['    env:'] + ['      ' + q for q in blk] + rest.L[j:]))
                    if y['key'] == 'run' and not y['item'] and p[:2] == y['path'][:2] and len(p) == 3 and not any(z['path'] == y['path'][:4] + ('env',) for z in rest.info): add('env-move', i, f'env moved to a step: line {j + 1}', '\n'.join(rest.L[:j] + ['        env:'] + ['          ' + q for q in blk] + rest.L[j:]))
        if k == 'runs-on' and v == 'ubuntu-latest':
            for w in ('Ubuntu-Latest', '[ubuntu-latest]', 'ubuntu-latest, ubuntu-latest'): add('case-value' if w[0] == 'U' else 'list-scalar', i, f'runs-on: {w}', d.sub(i, l.replace(v, w)))
        if k in ('using', 'shell', 'if-no-files-found', 'distribution', 'result-encoding', 'type') and v and '{' not in v: add('case-value', i, f'{k}: {v} -> {v.title()}', d.sub(i, l.replace(v, v.title()))); add('case-value', i, f'{k}: {v} -> {v.upper()}', d.sub(i, l.replace(v, v.upper())))
    # --- names
    for kind, ns in names(d).items():
        for n in sorted(ns):
            for i, a, b in occurrences(d, kind, n):
                if d.info[i]['key'] == 'name' and kind != 'artifact': continue
                t = n[:len(n) // 2] + n[len(n) // 2 + 1:] if len(n) > 2 else n + 'x'
                rep('typo-' + kind, i, a, b, t)
                s = n.replace('-', '_') if '-' in n.strip('-') else n.replace('_', '-') if '_' in n else None
                if s: rep('sep-swap', i, a, b, s)
                rep('case-name', i, a, b, n.title() if n.islower() else n.lower())
    # --- expressions
    for i, l in enumerate(d.L):
        for a, b in spans(l):
            e = l[a:b]
            def each(op, rx, new, desc=None):
                for m in re.finditer(rx, e):
                    w = new(m) if callable(new) else m.expand(new)
                    if w != m[0]: rep(op, i, a + m.start(), a + m.end(), w, desc)
            each('op-eq', r'==|!=', lambda m: '!=' if m[0] == '==' else '=='); each('op-eq', r'==', '='); each('op-andor', r'&&|\|\|', lambda m: '||' if m[0] == '&&' else '&&'); each('op-andor', r'&&|\|\|', lambda m: 'and' if m[0] == '&&' else 'or')
            each('op-not', r'!(?=[a-z(])', '')
            for f in ('always', 'failure', 'success', 'cancelled'): each('fn-status', r'\b(always|failure|success|cancelled)\(\)', f + '()')
            each('fn-status', r'\b(always|failure|success|cancelled)\(\)', r'\1')
            each('fn-typo', r'\b(always|failure|success|cancelled|contains|startsWith|endsWith|hashFiles|format|join|fromJSON|fromJson)(?=\()', lambda m: {'contains': 'contain', 'startsWith': 'startswith', 'hashFiles': 'hashFile', 'fromJSON': 'parseJSON', 'fromJson': 'from_json', 'endsWith': 'endWith', 'join': 'concat', 'cancelled': 'canceled', 'failure': 'failed'}.get(m[1], m[1] + 's'))
            each('ctx-typo', r'\.outputs\.', '.output.'); each('ctx-typo', r'\b(steps|needs|matrix|secrets|inputs|env|github|strategy|jobs|job)\.(?=[\w*])', lambda m: {'steps': 'step', 'needs': 'need', 'matrix': 'matrx', 'secrets': 'secret', 'inputs': 'input', 'env': 'envs', 'github': 'gihub', 'strategy': 'strategies', 'jobs': 'needs', 'job': 'jobs'}[m[1]] + '.')
            each('ctx-typo', r'github\.(\w+)', lambda m: 'github.' + m[1].replace('_', '-') if '_' in m[1] else 'github.' + m[1] + 's'); each('ctx-typo', r'\.outputs\.', '.')
            each('ctx-swap', r'\.outcome\b', '.conclusion'); each('ctx-swap', r'\.conclusion\b', '.outcome'); each('ctx-swap', r'\.result\b', '.conclusion'); each('ctx-swap', r'\.(outcome|conclusion)\b', '.result'); each('ctx-swap', r'\bgithub\.ref\b', 'github.ref_name'); each('ctx-swap', r'\bneeds\.(?=[\w-]+\.outputs)', 'steps.'); each('ctx-swap', r'\bsteps\.(?=[\w-]+\.outputs)', 'needs.'); each('ctx-swap', r'\binputs\.', 'github.event.inputs.'); each('ctx-swap', r'\bmatrix\.', 'strategy.matrix.')
            each('lit-quote', r"'(true|false|\d+)'", r'\1'); each('lit-quote', r"(?<=[=<>] )(true|false|\d+)\b", r"'\1'"); each('lit-quote', r"'([a-zA-Z_]+)'", r'\1')
            each('dquote', r"'([^']*)'", r'"\1"'); each('case-value', r"(?<=[=] )'([a-z]\w+)'", lambda m: "'" + m[1].title() + "'")
            if e.startswith('${{'):
                rep('dollar-del', i, a, a + 1, ''); rep('brace-del', i, b - 1, b, ''); rep('brace-del', i, a, a + 3, '${'); rep('brace-del', i, a + 2, a + 3, '{ ') 
                inner = e[3:-2].strip(); rep('expr-wrap', i, a, b, inner, f'{e} without ${{{{ }}}}')
                m = re.match(r'^env\.(\w+)$', inner)
                if m: rep('var-expr', i, a, b, '$' + m[1])
                rep('var-expr', i, a, b, '$(' + inner + ')')
            else: rep('expr-wrap', i, a, b, '${{ ' + e + ' }}')
            m = re.match(r'^(?:\$\{\{ )?(.+?) (&&|\|\||==|!=) (.+?)(?: \}\})?$', e)
            if m and l.lstrip(' -').startswith('if:'): rep('expr-part', i, a, b, '${{ ' + m[1] + ' }} ' + m[2] + ' ' + m[3]); rep('expr-part', i, a, b, m[1] + ' ' + m[2] + ' ${{ ' + m[3] + ' }}')
        # --- scripts
        x = d.info[i]; script = x['script'] or x['key'] == 'run'
        if script:
            for m in re.finditer(r'\$\{?([A-Z][A-Z_]+)\}?(?![}%#])', l):
                if not m[1].startswith('GITHUB_'): rep('var-expr', i, m.start(), m.end(), '${{ env.' + m[1] + ' }}'); rep('var-expr', i, m.start(), m.end(), '$env:' + m[1])
            for m in re.finditer(r'>> ', l): rep('script-redirect', i, m.start(), m.end(), '> ')
            for m in re.finditer(r' >> "?\$GITHUB_\w+"?', l): rep('script-redirect', i, m.start(), m.end(), '')
            for m in re.finditer(r'GITHUB_(OUTPUT|ENV|PATH|STEP_SUMMARY)\b', l):
                for w in {'OUTPUT': ('ENV', 'OUTPUTS', 'output'), 'ENV': ('OUTPUT', 'ENVS'), 'PATH': ('ENV', 'PATHS'), 'STEP_SUMMARY': ('SUMMARY', 'OUTPUT')}[m[1]]: rep('script-file', i, m.start(1), m.end(1), w)
            for m in re.finditer(r'"([^"]*\$[^"]*)"', l):
                if "'" not in m[1] and '(' not in m[1]: rep('script-quote', i, m.start(), m.end(), "'" + m[1] + "'"); rep('script-quote', i, m.start(), m.end(), m[1])
            if x['script']: add('script-del', i, f'script line deleted: {l.strip()[:50]}', '\n'.join(d.L[:i] + d.L[i + 1:]))
        if x['script'] and not x['key'] and re.match(r'^!?[\w./*-]+$', l.strip()) and ('*' in l or '/' in l):
            c = l.strip(); pre = l[:len(l) - len(c)]
            for w in (c.replace('/**', '/*'), c.replace('**/', ''), c.replace('**', '*'), c.lstrip('!'), './' + c, c.rstrip('*').rstrip('/') or c): add('glob-edit', i, f'{c} -> {w}', d.sub(i, pre + w)) if w != c else None
            if '@ID@' not in c: add('path-edit', i, f'{c} -> /{c}', d.sub(i, pre + './/' + c))
        if x['script'] and '@ID@-' in l and l.strip().endswith('-'):
            add('cachekey-edit', i, 'restore key: last - lost', d.sub(i, l[:-1])); add('cachekey-edit', i, 'restore key deleted', '\n'.join(d.L[:i] + d.L[i + 1:]))
        for m in re.finditer(r"hashFiles\('([^']+)'", l):
            for w in (m[1].replace('**/', ''), m[1].replace('**', '*'), '/' + m[1], m[1].replace('lock', 'lok')): rep('glob-edit', i, m.start(1), m.end(1), w)
    return R


# ---------------------------------------------------------------- validity and equality
def norm(text):
    try: n = yaml.compose(text.replace('@ID@', 'm000'), Loader=LOADER)
    except Exception: return None
    def f(x):
        if isinstance(x, yaml.MappingNode): return ['m'] + [[f(a), f(b)] for a, b in x.value]
        if isinstance(x, yaml.SequenceNode): return ['s'] + [f(a) for a in x.value]
        return [x.tag, x.value] if x is not None else None
    return f(n)


def allowed(text):
    """No runner label that nobody serves, and a time limit in each job."""
    try: y = yaml.load(text.replace('@ID@', 'm000'), Loader=LOADER)
    except Exception: return True
    J = y.get('jobs') if isinstance(y, dict) else None
    if not isinstance(J, dict): return True
    for j in J.values():
        if not isinstance(j, dict): continue
        r = j.get('runs-on')
        if isinstance(r, list) and all(str(q).lower() == 'ubuntu-latest' for q in r): r = 'ubuntu-latest'
        if r is not None and not (str(r).lower() == 'ubuntu-latest' or str(r).startswith('${{ matrix') or str(r) == '${{ matrx.os }}'):
            if not isinstance(r, dict) and not (isinstance(r, str) and '{{' in r and '$' not in r) and r != 'ubuntu-latest, ubuntu-latest': return False
            if isinstance(r, str): return False
        if ('steps' in j or 'step' in j) and 'timeout-minutes' not in j: return False
        m = (j.get('strategy') or {}); m = m.get('matrix') if isinstance(m, dict) else None
        if isinstance(m, dict) and 'os' in m and m['os'] not in (['ubuntu-latest'], 'ubuntu-latest', []): return False
    return True


def load_base(b):
    F = {}
    for f in ['.github/workflows/main.yml', '.github/workflows/call.yml'] + sorted(os.path.relpath(x, f'{BASES}/{b}') for x in glob.glob(f'{BASES}/{b}/.github/actions/*/action.yml')):
        if os.path.exists(f'{BASES}/{b}/{f}'): F[f] = open(f'{BASES}/{b}/{f}').read()
    return F


def first_order(b, F=None, base=None):
    F = F or load_base(b); out, seen = [], set()
    for f, t in F.items():
        n0 = norm((base or F)[f])
        for op, i, desc, new in mutants(t, f):
            assert op in OPS, op
            h = hashlib.sha1((f + new).encode()).digest()
            if h in seen: continue
            seen.add(h); n = norm(new)
            if n is not None and n == n0 or not allowed(new): continue
            out.append(dict(base=b, op=op, file=f, line=i + 1, desc=desc, text=new, yaml_ok=n is not None))
    return out


def gen(seed):
    rnd = random.Random(seed); names_ = sorted(os.path.basename(x) for x in glob.glob(BASES + '/b*')); CAP, SEC = 43, 8
    pool = {}
    for b in names_:
        for m in first_order(b): pool.setdefault(m['op'], {}).setdefault(b, []).append(m)
    for op in pool:
        for b in pool[op]: rnd.shuffle(pool[op][b])
    pick = {b: [] for b in names_}; cnt = {op: 0 for op in OPS}
    while any(len(v) < CAP for v in pick.values()):
        cand = [op for op in OPS if any(pool.get(op, {}).get(b) and len(pick[b]) < CAP for b in names_)]
        if not cand: break
        lo = min(cnt[o] for o in cand); op = rnd.choice([o for o in cand if cnt[o] == lo])
        bs = [b for b in names_ if pool[op].get(b) and len(pick[b]) < CAP]; few = min(sum(m['op'] == op for m in pick[b]) for b in bs)
        b = rnd.choice([q for q in bs if sum(m['op'] == op for m in pick[q]) == few]); pick[b].append(pool[op][b].pop()); cnt[op] += 1
    # second order: two edits at most 8 lines apart
    for b in names_:
        F = load_base(b); allm = [m for op in pool for m in pool[op].get(b, []) if m['yaml_ok']]; got = 0
        while got < SEC:
            m1 = rnd.choice(allm); F2 = dict(F); F2[m1['file']] = m1['text']
            near = [q for q in mutants(m1['text'], m1['file']) if abs(q[1] + 1 - m1['line']) <= 8 and q[0] != m1['op']]
            if not near: continue
            op, i, desc, new = rnd.choice(near); n = norm(new)
            if n is None or n in (norm(F[m1['file']]), norm(m1['text'])) or not allowed(new): continue
            m2 = dict(base=b, op=op, file=m1['file'], line=i + 1, desc=desc, text=new, yaml_ok=True); pick[b].append(dict(m2, op='2nd:' + m1['op'] + '+' + m2['op'], desc=m1['desc'] + ' | ' + m2['desc'], line=min(m1['line'], m2['line']))); got += 1
    index = {}
    for b in names_:
        write_fixture('ln-' + b, b, pick[b], index)
    json.dump(index, open(HERE + '/ln_mutants.json', 'w'), indent=0)
    print({b: len(v) for b, v in pick.items()}, sorted(cnt.items(), key=lambda q: q[1])[:20])


def write_fixture(fx, b, muts, index):
    d = f'{ROOT}/fixtures/{fx}'
    if os.path.isdir(d) and os.path.realpath(d) == d: shutil.rmtree(d)
    shutil.copytree(f'{BASES}/{b}', d); os.remove(f'{d}/{MAIN}'); F = load_base(b); index[fx] = {}
    for n, m in enumerate([dict(base=b, op='base', file=MAIN, line=0, desc='', text=F[MAIN], yaml_ok=True)] + muts):
        i = f'm{n:03d}'; main = m['text'] if m['file'] == MAIN else F[MAIN]
        if m['file'].endswith('call.yml'):
            main = main.replace('workflows/call.yml', f'workflows/{i}_call.yml'); open(f'{d}/.github/workflows/{i}_call.yml', 'w').write(m['text'].replace('@ID@', i))
        elif m['file'].endswith('action.yml'):
            a = m['file'].split('/')[2]; main = main.replace(f'./.github/actions/{a}', f'./.github/actions/{i}_{a}')
            shutil.copytree(f'{d}/.github/actions/{a}', f'{d}/.github/actions/{i}_{a}'); open(f'{d}/.github/actions/{i}_{a}/action.yml', 'w').write(m['text'].replace('@ID@', i))
        open(f'{d}/.github/workflows/{i}.yml', 'w').write(main.replace('@ID@', i))
        index[fx][i] = {k: m[k] for k in ('op', 'file', 'line', 'desc', 'yaml_ok')}


# ---------------------------------------------------------------- GitHub side
REPO = 'repos/sankalphs/lci-difftest'
MARK = re.compile(r'^DIFF::([A-Za-z0-9_.\-]+)=(.*)$'); TS = re.compile(r'^﻿?\d{4}-\d\d-\d\dT[\d:.]+Z ?')
SKIP = re.compile(r'^(Set up job|Complete job|Post .*|Set up runner|Initialize containers|Stop containers|Pre .*|Build .*|Pull .*)$')


def gapi(p, raw=False):
    for t in range(4):
        r = subprocess.run(['gh', 'api', p], capture_output=True)
        if r.returncode == 0: return r.stdout if raw else json.loads(r.stdout)
        time.sleep(3 * t)
    return b'' if raw else {}


def gh_run(r):
    e = {'url': r['html_url'], 'c': r['conclusion'], 'name': r['name'], 'jobs': {}}
    J = gapi(f'{REPO}/actions/runs/{r["id"]}/jobs?per_page=100').get('jobs', [])
    if J:
        z = gapi(f'{REPO}/actions/runs/{r["id"]}/logs', True); logs = {}
        try:
            for i in (Z := zipfile.ZipFile(io.BytesIO(z))).infolist():
                m = re.match(r'^-?\d+_(.*)\.txt$', i.filename)
                if m and '/' not in i.filename: logs[m[1]] = Z.read(i).decode('utf-8', 'replace')
        except zipfile.BadZipFile: e['nolog'] = True
        for j in J:
            log = logs.get(j['name'].replace('/', '').replace(':', ''), None)
            if log is None: log = next((v for k, v in logs.items() if re.sub(r'[\W_]', '', k) == re.sub(r'[\W_]', '', j['name'])), '')
            L = [TS.sub('', q) for q in log.splitlines()]
            e['jobs'].setdefault(j['name'] if j['name'] not in e['jobs'] else j['name'] + ' (2)', {'c': j['conclusion'], 'steps': [[s['name'], s['conclusion']] for s in j.get('steps') or []], 'm': dict(MARK.match(q).groups() for q in L if MARK.match(q)),
                                   'err': [q[9:] for q in L if q.startswith('##[error]')], 'warn': [q[11:] for q in L if q.startswith('##[warning]')], 'id': j['id'], 'nolog': not log and j['conclusion'] not in ('skipped', None)})
    return e


def gh(fx):
    m = json.load(open(f'{ROOT}/out/{fx}/meta.json')); t0 = time.time()
    while True:
        R = []
        for pg in (1, 2): R += gapi(f'{REPO}/actions/runs?head_sha={m["sha"]}&per_page=100&page={pg}').get('workflow_runs', [])
        if R and time.time() - m['pushed'] > 60 and all(r['status'] == 'completed' for r in R): break
        if time.time() - t0 > 540: print('waiting', fx, sum(r['status'] != 'completed' for r in R), 'of', len(R)); return False
        time.sleep(15)
    with cf.ThreadPoolExecutor(6) as ex: E = list(ex.map(gh_run, R))
    res = {os.path.basename(r['path'])[:-4]: e for r, e in zip(R, E)}
    json.dump(res, open(f'{ROOT}/out/{fx}/ln-gh.json', 'w'), indent=0); print('gh', fx, len(R), 'runs', {c: sum(e['c'] == c for e in E) for c in {e['c'] for e in E}}, 'nolog', sum(j['nolog'] for e in E for j in e['jobs'].values()))
    return True


# ---------------------------------------------------------------- lci side
def env_for(work):
    LN = os.environ['LN']; sys.path.insert(0, ROOT + '/harness'); os.environ['DT_HOME'] = f'{work}/h'; os.environ['DIFFTEST_WORK'] = LN + '/work'
    import linux_host as L
    env = L.clean_env(); os.makedirs(f'{work}/t', exist_ok=True)
    env.update(TMPDIR=f'{work}/t', LCI_TOOL_CACHE=LN + '/tc', LCI_ACTIONS_DIR=LN + '/ac', RUSTUP_HOME=LN + '/ru', CARGO_HOME=LN + '/ca', LANG='C.UTF-8', GOPATH=f'{LN}/go', GOCACHE=f'{LN}/gc', GOFLAGS='', GRADLE_USER_HOME=f'{work}/h/.gradle',
               JAVA_TOOL_OPTIONS=(env.get('JAVA_TOOL_OPTIONS', '') + f' -Duser.home={work}/h').strip())
    for k in ('GOFLAGS', 'TMP', 'TEMP', 'GIT_CONFIG_COUNT', 'GIT_EDITOR', 'LC_ALL'): env.pop(k, None)
    assert not [k for k in env if k.startswith('CLAUDE') or k == 'AI_AGENT']
    return env


def clone(fx, env):
    """One clone for a fixture; each run gets a copy of it."""
    c = f'{os.environ["LN"]}/src/{fx}'; br = 'fx/' + fx; m = json.load(open(f'{ROOT}/out/{fx}/meta.json'))
    if os.path.isdir(c) and subprocess.run(['git', '-C', c, 'rev-parse', 'HEAD'], capture_output=True, text=True, env=env).stdout.strip() == m['sha']: return c
    if os.path.isdir(c): own_rm(c)
    subprocess.run(['git', 'clone', '-q', '--single-branch', '-b', br, 'https://github.com/sankalphs/lci-difftest.git', c], check=True, env=env)
    subprocess.run(['git', '-C', c, 'branch', '--unset-upstream'], check=True, env=env); subprocess.run(['git', '-C', c, 'update-ref', '-d', 'refs/remotes/origin/' + br], check=True, env=env)
    return c


def own_rm(p):
    r = os.path.realpath(p); base = os.path.realpath(os.environ['LN'])
    if r.startswith(base + '/') and base.endswith('/dt/ln') and len(r) > len(base) + 1: shutil.rmtree(r, ignore_errors=True)
    else: raise SystemExit('refused: ' + r)


def lci_run(src, wid, wf, mode, old):
    work = f'{os.environ["LN"]}/r{wid}'
    if os.path.isdir(work): subprocess.run(['chmod', '-R', 'u+rwX', work], capture_output=True); own_rm(work)
    os.makedirs(work); env = env_for(work); w = work + '/lci-difftest'; shutil.copytree(src, w, symlinks=True)
    # one edit in one repository: the other mutants leave the (single, root) commit
    mine = {wf + '.yml', 'call.yml', wf + '_call.yml'}; out = [f'.github/workflows/{q}' for q in os.listdir(w + '/.github/workflows') if q not in mine]
    G = ['git', '-C', w]
    if out: subprocess.run(G + ['rm', '-q'] + out, check=True, env=env); subprocess.run(G + ['commit', '-q', '--amend', '-m', 'fixture'], check=True, env=env)
    cmd = ['timeout', '-k', '5', '150', os.environ['LCI_OLD' if old else 'LCI'], 'run', '--json', '--no-cache', '--secret-file', os.environ['LN'] + '/s.env'] + {'default': [], 'isolate': ['--isolate'], 'hosted': ['--hosted']}[mode]
    t0 = time.time(); p = subprocess.run(cmd, cwd=w, env=env, capture_output=True, text=True, errors='replace', stdin=subprocess.DEVNULL)
    o = {'exit': p.returncode, 'sec': round(time.time() - t0, 1), 'jobs': {}}
    try: d = json.loads(p.stdout)
    except Exception: o['raw'] = p.stdout[-1500:] + p.stderr[-1500:]; return o
    o['ok'] = d.get('ok'); o['error'] = d.get('error'); o['hint'] = d.get('hint'); r = d.get('result') or {}; full, ld = r, r.get('log_dir') or ''
    if ld and os.path.exists(ld + '/result.json'): full = json.load(open(ld + '/result.json'))
    for k in ('gaps', 'warnings', 'skipped', 'annotations', 'parity', 'failures', 'invalid_workflows', 'invalid'): o[k] = full.get(k, r.get(k))
    for j in full.get('jobs', []):
        if j['key'].split('/')[0] != wf + '.yml': continue
        legs = j.get('legs') or []
        if not legs: o['jobs'][j.get('name') or j['id']] = {'c': j.get('status'), 'reason': j.get('reason'), 'error': j.get('error'), 'm': {}, 'steps': []}
        for l in legs:
            m, st = {}, []
            for s in l.get('steps') or []:
                lp = os.path.join(ld, s.get('log') or '')
                if s.get('log') and os.path.isfile(lp):
                    for q in open(lp, errors='replace').read().splitlines():
                        k = MARK.match(q)
                        if k: m[k[1]] = k[2]
                st.append([s.get('name'), s.get('conclusion') or s.get('status'), s.get('reason'), s.get('error')])
            n = l.get('name', j['id']); n = n if n not in o['jobs'] else n + ' (2)'
            o['jobs'][n] = {'c': l.get('status'), 'reason': l.get('reason') or j.get('reason'), 'error': l.get('error') or j.get('error'), 'm': m, 'steps': st}
    return o


def run(fx, mode, only=None):
    old = mode.endswith(',old'); mode = mode.split(',')[0]; LN = os.environ['LN']; wid = os.environ.get('WID', '1'); lock = open(f'{LN}/r{wid}.lock', 'w'); fcntl.flock(lock, fcntl.LOCK_EX); os.makedirs(LN + '/res', exist_ok=True); os.makedirs(LN + '/src', exist_ok=True)
    env = env_for(f'{LN}/r{wid}'); src = clone(fx, env); f = f'{LN}/res/{fx}-{mode}{"-old" if old else ""}.json'; res = json.load(open(f)) if os.path.exists(f) else {}
    ids = only.split(',') if only else sorted(x for x in (os.path.basename(q)[:-4] for q in glob.glob(f'{src}/.github/workflows/*.yml')) if not x.endswith('call')); t0 = time.time(); lim = float(os.environ.get('LIMIT', 540))
    for i in ids:
        if i in res and not only: continue
        if time.time() - t0 > lim: print('time', fx, mode, len(res), 'of', len(ids)); break
        if shutil.disk_usage(LN).free < 5e9: raise SystemExit('disk')
        res[i] = lci_run(src, wid, i, mode, old); json.dump(res, open(f, 'w'), indent=0)
    own_rm(f'{LN}/r{wid}'); print('lci', fx, mode, 'old' if old else '', len(res), 'of', len(ids), round(time.time() - t0), 's', 'du', subprocess.run(['du', '-sh', LN], capture_output=True, text=True).stdout.split()[0])

# ---------------------------------------------------------------- comparison
NORM = {'passed': 'success', 'failed': 'failure', 'ok': 'success', 'canceled': 'cancelled'}


def state(r, side):
    """none (nothing started), refused (the file is not accepted), red, green"""
    if not r: return 'none'
    if side == 'gh':
        if not r['jobs']: return 'refused' if r['c'] in ('failure', 'startup_failure') else 'none'
        return 'green' if r['c'] in ('success', 'skipped', 'neutral') else 'red'
    code = (r.get('error') or {}).get('code') or ''
    if r.get('raw'): return 'crash'
    if not r['jobs'] and not r.get('ok'): return 'refused'
    if not r['jobs']: return 'none'
    return 'green' if r.get('ok') else 'red'


def jobsig(jobs, side):
    out = {}
    for n, j in jobs.items():
        st = [s[1] for s in j['steps'] if not SKIP.match(s[0] or '')]
        out[n] = [NORM.get(j['c'], j['c']), [NORM.get(x, x) for x in st], j['m']]
    if side == 'lci':  # ADR 0136: the row of a call job
        for n in list(out):
            if any(k.startswith(n + ' / ') for k in out) and not out[n][1]: del out[n]
    return out


def drop_races(a, b):
    """Which leg of a fail-fast matrix fails first is chance: such a matrix counts as equal when it fails on both sides."""
    a, b = dict(a), dict(b); pre = {n.split(' (')[0] for n in list(a) + list(b) if ' (' in n}
    for q in pre:
        x, y = ({n: v for n, v in d.items() if n.split(' (')[0] == q} for d in (a, b))
        if set(x) == set(y) and any(v[0] == 'failure' for v in x.values()) and any(v[0] == 'failure' for v in y.values()) and any(v[0] == 'cancelled' for v in list(x.values()) + list(y.values())):
            first = lambda d: {v[1].index('failure') if 'failure' in v[1] else -1 for v in d.values() if v[0] == 'failure'}  # the first failed step of the failed legs must agree
            if first(x) & first(y):
                for n in x: del a[n], b[n]
    return a, b


def diff_jobs(a, b):
    D = []; a, b = drop_races(a, b)
    for n in sorted(set(a) | set(b)):
        x, y = a.get(n), b.get(n)
        if not x or not y: D.append(f'{n}: only {"GitHub" if x else "lci"} ({(x or y)[0]})'); continue
        if x[0] != y[0]: D.append(f'{n}: GitHub {x[0]} lci {y[0]}')
        elif x[1] != y[1]: D.append(f'{n}: steps GitHub {x[1]} lci {y[1]}')
        for k in sorted(set(x[2]) | set(y[2])):
            if x[2].get(k) != y[2].get(k): D.append(f'{n}: {k} GitHub {x[2].get(k)!r} lci {y[2].get(k)!r}')
    return D


def compare(fx, mode, old=False):
    G = json.load(open(f'{ROOT}/out/{fx}/ln-gh.json')); f = f'{os.environ["LN"]}/res/{fx}-{mode}{"-old" if old else ""}.json'
    if not os.path.exists(f): return {}
    R = json.load(open(f)); I = json.load(open(HERE + '/ln_mutants.json')).get(fx, {}); out = {}; bases = {}
    def base_of(i):  # ln-more and ln-load hold mutants of several bases
        if 'm000' in G: b = fx
        else: b = 'ln-' + (I[i].get('base') or ('b06' if I[i]['file'].endswith('action.yml') else 'b05'))
        if b not in bases: bases[b] = jobsig(json.load(open(f'{ROOT}/out/{b}/ln-gh.json'))['m000']['jobs'], 'gh')
        return bases[b]
    for i, l in R.items():
        g = G.get(i); gs, ls = state(g, 'gh'), state(l, 'lci'); a = jobsig((g or {'jobs': {}})['jobs'], 'gh'); b = jobsig(l['jobs'], 'lci')
        d = [] if gs == ls and gs in ('refused', 'none') else diff_jobs(a, b)
        kill = gs if gs != 'green' else 'equal' if not diff_jobs(base_of(i), a) else 'changed'
        bad = lambda s: s in ('red', 'refused', 'crash')
        v = 'false green' if bad(gs) and not bad(ls) else 'false red' if bad(ls) and not bad(gs) else 'load' if gs != ls else 'detail' if d else 'same'
        out[i] = dict(I.get(i, {}), gh=gs, lci=ls, kill=kill, verdict=v, diff=d, url=(g or {}).get('url'), gaps=l.get('gaps') or [], warnings=l.get('warnings') or [], err=(l.get('error') or {}).get('message'), gerr=sum([j['err'] for j in (g or {'jobs': {}})['jobs'].values()], []))
    return out


# Each difference that was looked at, by hand: fixture -> mutant ids -> cause. An id without a cause fails the table.
ATTR = {'ln-b01': {'m041': 'gap', 'm047': 'gap', 'm006 m030': 'row'},
        'ln-b02': {'m008 m049': 'ADR0116', 'm018 m050': 'gap', 'm021': 'gap', 'm024': '#1340', 'm029': '#1314'},
        'ln-b03': {'m004': '#1340', 'm023': 'tree'},
        'ln-b04': {'m001 m004 m017 m039': 'tree', 'm015': '#1291', 'm024': '#1340'},
        'ln-b05': {'m021': '#1340'},
        'ln-b07': {'m005 m018 m035': '#1340', 'm017': 'ADR0116', 'm024': '#1009'},
        'ln-b08': {'m007': '#1156', 'm033': 'ADR0116', 'm042': 'gap'},
        'ln-b09': {'m003': '#1314', 'm024': '#1340', 'm030 m034': 'hosttool', 'm040': 'ADR0116'},
        'ln-b10': {'m004': 'gap', 'm010': '#1340', 'm039 m041 m047': 'row'},
        'ln-b11': {'m001 m003 m012 m017 m021 m023 m025 m035 m043': '#962', 'm026': '#957'},
        'ln-more': {'m020': '#1047', 'm010': '#1043', 'm022 m024 m026 m027 m029': '#1048'}}
WHY = {'gap': 'lci reports a gap (parity incomplete)', 'row': 'lci has a failed row for a job that GitHub does not create', 'tree': 'shared work tree of the default mode (README)',
       'ADR0116': 'ref of a shimmed action is not checked (ADR 0116)', 'hosttool': 'setup-go without a version takes the Go of the machine (README, near #1359)'}


def cause(fx, i):
    return next((c for k, c in ATTR.get(fx, {}).items() if i in k.split()), None)


def table():
    """The detection table (markdown) and the ranking from $LN/res/cmp.json."""
    from collections import Counter, defaultdict
    A = json.load(open(os.environ['LN'] + '/res/cmp.json')); I = json.load(open(HERE + '/ln_mutants.json')); T = defaultdict(Counter); K = defaultdict(lambda: defaultdict(set)); lost = []
    for fx in I:
        if fx == 'ln-base': continue
        for i, m in I[fx].items():
            if i == 'm000': continue
            row = T['2nd order' if m['op'].startswith('2nd') else m['op']]; d = A.get(fx + '/default', {}).get(i); s = A.get(fx + '/isolate', {}).get(i)
            if not d or not s: lost.append((fx, i)); continue
            row['n'] += 1; row[d['kill']] += 1
            for md, x in (('d', d), ('i', s)):
                if x['verdict'] == 'same': row['same_' + md] += 1; continue
                c = cause(fx, i); K[c or 'OPEN'][md].add((fx, i, x['verdict'])); v = x['verdict']
                row[('said' if x['gaps'] else 'fg') + '_' + md if v == 'false green' else {'false red': 'fr', 'load': 'load', 'detail': 'det'}[v] + '_' + md] += 1
    H = ['n', 'refused', 'red', 'changed', 'equal', 'same_d', 'fg_d', 'said_d', 'fr_d', 'det_d', 'same_i', 'fg_i', 'said_i', 'fr_i', 'det_i']
    print('| operator | ' + ' | '.join(H) + ' |\n|---|' + '---|' * len(H)); tot = Counter()
    for op in sorted(T, key=lambda o: (o == '2nd order', -T[o]['fg_d'] - T[o]['fg_i'] - T[o]['said_d'], o)): print(f'| {op} | ' + ' | '.join(str(T[op][h] or '') for h in H) + ' |'); tot += T[op]
    print('| all | ' + ' | '.join(str(tot[h]) for h in H) + ' |'); print('\nmissing', lost, 'load', tot['load_d'], tot['load_i'])
    for c, v in sorted(K.items(), key=lambda q: -len(q[1]['d'] | q[1]['i'])):
        print(c, WHY.get(c, ''), {md: dict(Counter(x[2] for x in v[md])) for md in v}, sorted({x[0] + ' ' + x[1] for md in v for x in v[md]}))


if __name__ == '__main__':
    c, a = sys.argv[1], sys.argv[2:]
    if c == 'list':
        T = {}
        for b in sorted(os.path.basename(x) for x in glob.glob(BASES + '/b*')):
            for m in first_order(b): T.setdefault(m['op'], {}).setdefault(b, 0); T[m['op']][b] += 1
        for op in OPS: print(f'{op:16}', sum(T.get(op, {}).values()), T.get(op, {}))
        print('all', sum(sum(v.values()) for v in T.values()), 'operators', len(T))
    elif c == 'table': table()
    elif c == 'gen': gen(int(a[0]) if a else 1438)
    elif c == 'gh': sys.exit(0 if all([gh(f) for f in a]) else 3)
    elif c == 'run': run(*a)
    elif c == 'cmp':
        A = {f'{f}/{md}': compare(f, md, o == 'old') for f in a for md in ('default', 'isolate', 'hosted') for o in ('new',)}
        json.dump(A, open(os.environ['LN'] + '/res/cmp.json', 'w'), indent=0)
        for k, r in A.items():
            for i, m in r.items():
                if m['verdict'] != 'same': print(k, i, m['verdict'].upper(), f"[{m.get('op')}] {m.get('line')} {m.get('desc')} | gh {m['gh']} lci {m['lci']} |", '; '.join(m['diff'])[:260], '| ERR', (m['err'] or '')[:120], '| GH', str(m['gerr'][:2])[:200], '| gaps', len(m['gaps']))
