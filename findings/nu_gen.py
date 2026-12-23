"""NU: second seeded whole-workflow fuzz (PN did the first). Blocks that each work alone (parallel file commands, artifacts, caches, action trees three
deep with the same step ids, calls three deep, timeouts, cancels, deployments, containers, YAML anchors, case(), run-time strategies) are put together.
   python3 findings/nu_gen.py <fixture> <seed> [nfiles]                 writes fixtures/<fixture>
   python3 findings/nu_gen.py mutate <new fixture> <seed> <fixture> <file.yml>...    one mutation per file
findings/pn_cmp.py compares (ids bg<n><a-d> and the step names join/stop are its conventions). Known issues are kept out: search KNOWN."""
import copy, os, random, re, shutil, sys
import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def x(e):
    return '${{ ' + e + ' }}'


def oc(i):
    """outcome/conclusion; KNOWN pb5: a skipped background step has no entry on GitHub"""
    return x(f"steps.{i}.outcome || 'skipped'") + '/' + x(f"steps.{i}.conclusion || 'skipped'")


class Dumper(yaml.SafeDumper):
    """shared mappings and lists become YAML anchors and aliases"""
    def ignore_aliases(self, d):
        return not isinstance(d, (dict, list)) or not d or not getattr(self, 'anchors', True)


Dumper.add_representer(str, lambda d, v: d.represent_scalar('tag:yaml.org,2002:str', v, style='|' if '\n' in v and not re.search(r'[ \t]\n|^\s', v) else None))

H = 'h(){ printf %s "$1" | sha256sum | cut -c1-10; }; b(){ printf %s "$1" | wc -c | tr -d " "; }\n'
VALUES = {      # name -> printf format of the value (heredoc body)
    'plain': 'one',
    'uni': 'ä 日本 🎉\\n\\ttab\\n  lead\\ntrail  \\n\\nlast é',
    'delim': 'EOF\\nk=v<<EOF\\nx<<__E\\n __D\\n__D \\nend',
    'cmd': '::error::not a command\\n%%0A%%25 100%%\\n## [warning]no',
    'json': '{"a": [1, "zwei", {"ü": null}], "b": "x\\\\\\\\y"}',
    'cr': 'a\\rb\\r\\nc\\r\\n',
    'nl': '\\n\\n',
    'expr': '$HOME `id` $(false) \\$ {{ x }}',
}


class Gen:
    def __init__(self, seed):
        self.r = random.Random(seed)
        self.files = {}
        self.anc = {}
        self.port = 0
        self.nto = 0
        self.used, self.notes = {}, []

    def ch(self, *a):
        return self.r.choice(a)

    def p(self, q):
        return self.r.random() < q

    # ---------- file commands ----------
    def put(self, key, var, sep='__D'):
        """shell text that writes one key to $<var>, and the way it is written"""
        k = self.r.choice(list(VALUES) + ['big', 'bigu', 'eq'])
        f = f'"${var}"'
        if k == 'eq':
            return f'echo "{key}=a=b <<c \'q\' é" >> {f}\n'
        if k == 'big':
            return f'{{ echo "{key}<<{sep}"; seq 1 3000; echo "{sep}"; }} >> {f}\n'
        if k == 'bigu':
            return f'{{ echo "{key}<<{sep}"; yes "zeile-ü-日" | head -n 900; echo "{sep}"; }} >> {f}\n'
        return f'{{ echo "{key}<<{sep}"; printf \'{VALUES[k]}\'; echo; echo "{sep}"; }} >> {f}\n'

    def show(self, tag, names):
        return H + ''.join(f'echo "DIFF::{tag}.{n}=$(b "${n}") $(h "${n}")"\n' for n in names)

    def bgif(self):
        return self.ch('always()', '!cancelled()', x('!cancelled()'), "case(github.event_name == 'push', true, false)", "steps.nope.outcome != 'failure'")

    def b_writers(self, c, n):
        """several writers at the same time, then a check"""
        k = self.r.randint(2, 4)
        ids, m, envs = [], [], []
        par = self.p(.4)
        for i in range(k):
            sid = f'bg{n}{"abcd"[i]}'
            t = f'sleep 0.{self.r.randint(0, 6)}\n' if self.p(.6) else ''
            for j in range(self.r.randint(1, 3)):
                q = self.ch('O', 'E', 'S', 'T', 'P', 'M')
                if q == 'O':
                    t += self.put(self.ch('v', 'w'), 'GITHUB_OUTPUT', self.ch('__D', 'EOF_1', 'é'))
                elif q == 'E':
                    e = f'NU_{n}{"ABCD"[i]}{j}'       # KNOWN pb7: no two members write one variable
                    envs.append(e)
                    t += self.put(e, 'GITHUB_ENV')
                elif q == 'S':
                    t += self.put('x', 'GITHUB_STEP_SUMMARY')
                elif q == 'T':
                    t += self.put('st', 'GITHUB_STATE')
                elif q == 'P':
                    t += f'mkdir -p "$RUNNER_TEMP/p{sid}"; printf \'#!/bin/sh\\necho {sid}\\n\' > "$RUNNER_TEMP/p{sid}/nu{sid}"; chmod +x "$RUNNER_TEMP/p{sid}/nu{sid}"; echo "$RUNNER_TEMP/p{sid}" >> "$GITHUB_PATH"\n'
                    c['paths'].append(f'nu{sid}')
                else:
                    t += f'echo "::{self.ch("notice", "warning")} title=t{n}::m {sid}"\n'
            s = {'id': sid}
            if not par:
                s['background'] = True
            if self.p(.3):
                s['if'] = self.bgif()
            if self.p(.2):
                t += f'exit {self.r.randint(1, 9)}\n'
                s['continue-on-error'] = self.ch(True, x("case(github.event_name == 'push', true, false)"), x("github.ref_type == 'branch'"))
            s['run'] = t
            if self.p(.2):
                s['timeout-minutes'] = self.ch(5, x('fromJSON(\'[3]\')[0]'))
            ids.append(sid)
            m.append(s)
        out = [{'parallel': m}] if par else list(m)
        if not par:
            if self.p(.5):
                out.append({'name': f'fg{n}', 'run': f'echo "FG{n}=fg {x("steps." + ids[0] + ".outcome")}" >> "$GITHUB_ENV"\necho "DIFF::fg{n}=[{x("steps." + ids[0] + ".outcome")}] $NU_{n}A0"\n'})
                envs.append(f'FG{n}')
            w = self.r.sample(ids, len(ids))
            out += self.ch([{'wait': ids}], [{'wait-all': True}], [{'wait': i, 'name': f'join {q}'} for q, i in enumerate(w)], [{'wait': w[0]}, {'wait-all': None, 'id': f'all{n}'}])
        env = {f'O{q}{a}': x(f'steps.{i}.outputs.{a}') for q, i in enumerate(ids) for a in 'vw'}
        s = {'name': f'chk{n}', 'if': 'always()', 'env': env, 'run': self.show(f'w{n}', list(env) + envs) + f'echo "DIFF::w{n}.o={" ".join(oc(i) for i in ids)}"\n'
             + ''.join(f'echo "DIFF::w{n}.{q}=$({q})"\n' for q in c['paths'][-2:])}
        out.append(s)
        c['ids'] += ids
        c['outs'] += [x(f'steps.{ids[0]}.outputs.v'), x(f'steps.{ids[-1]}.outputs.w')]
        return out

    def b_fail(self, c, n):
        """a background failure and what follows"""
        a, b, d = f'bg{n}a', f'bg{n}b', f'bg{n}c'
        code = self.r.randint(1, 9)
        bad = {'id': a, 'background': True, 'run': self.put('v', 'GITHUB_OUTPUT') + f'echo "NF{n}=late" >> "$GITHUB_ENV"\nsleep 0.{self.r.randint(0, 5)}\nexit {code}\n'}
        if self.p(.6):
            bad['continue-on-error'] = True
        if self.p(.4):
            bad['shell'] = self.ch('bash', 'sh', 'python')
            if bad['shell'] == 'python':
                bad['run'] = f'import os, sys, time\nopen(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8").write("v<<Q\\nzeile ü\\n2\\nQ\\n")\nopen(os.environ["GITHUB_ENV"], "a").write("NF{n}=py\\n")\ntime.sleep(0.3)\nsys.exit({code})\n'
        ok = {'id': b, 'background': True, 'run': f'sleep 0.{self.r.randint(0, 9)}\necho "v=ok" >> "$GITHUB_OUTPUT"\n'}
        out = [bad, ok]
        w = {'wait': self.ch([a, b], [b, a], a)} if self.p(.6) else {'wait-all': True}
        out.append(w)
        out += [{'name': f'after{n}', 'id': f'af{n}', 'run': f'echo "DIFF::f{n}.next=ran {x("job.status")} $NF{n}"\n'},
                {'name': f'onfail{n}', 'if': 'failure()', 'run': f'echo "DIFF::f{n}.onfail={x("job.status")} $NF{n} {oc(a)} {oc(b)}"\n'}]
        if self.p(.5):      # a background step after the failure
            out += [{'id': d, 'background': True, 'if': self.ch('failure()', 'always()'), 'run': 'echo "v=rescue" >> "$GITHUB_OUTPUT"\n'},
                    {'wait': d, 'name': 'join 9'},
                    {'if': 'always()', 'name': f'resc{n}', 'run': f'echo "DIFF::f{n}.rescue={oc(d)} {x("steps." + d + ".outputs.v")} {x("job.status")}"\n'}]
        c['ids'] += [b, f'af{n}']
        c['outs'].append(x(f'steps.{a}.outputs.v'))
        return out

    def b_server(self, c, n):
        """a server in the background, used by later steps, then cancel"""
        a = f'bg{n}a'
        f = f'"$RUNNER_TEMP/srv{n}"'
        srv = {'id': a, 'background': True, 'shell': 'bash', 'run': f'echo "NS{n}=up" >> "$GITHUB_ENV"\necho "v=started" >> "$GITHUB_OUTPUT"\ntrap \'echo "DIFF::bg{n}a.trap=int"; rm -f {f}; exit 0\' INT TERM\ntouch {f}\nfor i in $(seq 200); do sleep 0.2; done\n'}
        if self.p(.3):
            srv['continue-on-error'] = True
        out = [srv, {'name': f'use{n}', 'run': f'for i in $(seq 100); do [ -f {f} ] && break; sleep 0.1; done\n[ -f {f} ] && echo "DIFF::s{n}.up=yes $NS{n}"\n' + ('exit 1\n' if self.p(.3) else '')},
               {'cancel': a, 'name': f'stop {n}'}]
        out.append({'name': f'sdown{n}', 'if': 'always()', 'run': f'[ -f {f} ] || echo "DIFF::s{n}.down=yes $NS{n} {oc(a)} {x("steps." + a + ".outputs.v")}"\n'})
        return out

    # ---------- artifacts and caches ----------
    def b_upload(self, c, n):
        j = c['key']
        d = self.ch(x('runner.temp') + '/up', f'out/ü {j} ') + str(n)     # shared mode: one tree for all jobs
        sh = d.replace(x('runner.temp'), '$RUNNER_TEMP')
        mk = {'name': f'mk{n}', 'if': 'always()', 'run': f'mkdir -p "{sh}/sub"\necho "{j}" > "{sh}/{j}.txt"\nprintf \'ü\\n\' > "{sh}/sub/ü.txt"\n: > "{sh}/sub/empty"\necho same > "{sh}/same-{n}"\n'}
        ups = []
        for i in range(self.r.randint(1, 2)):
            u = {'id': f'bg{n}{"ab"[i]}', 'uses': 'actions/upload-artifact@v6', 'with': {'name': f'{c["w"]}-{j}-{n}{i}', 'path': self.ch(d, d + '/**', f'{d}/*\n!{d}/same-{n}\n', f'{d}/{j}.txt\n{d}/sub/ü.txt\n'), 'if-no-files-found': self.ch('error', 'warn')}}
            if self.p(.2):
                u['with']['compression-level'] = 0
            ups.append(u)
        c['arts'].append(j)
        if self.p(.5):
            out = [mk] + ([{'parallel': ups}] if self.p(.5) else [dict(u, background=True) for u in ups] + [{'wait-all': True}])
        else:
            out = [mk] + [dict(u, **{'if': 'always()'}) for u in ups]
        c['ids'] += [u['id'] for u in ups]
        return out + [{'name': f'upl{n}', 'if': 'always()', 'run': f'echo "DIFF::u{n}={" ".join(oc(u["id"]) + " " + x("steps." + u["id"] + ".outputs.artifact-id != " + chr(39) * 2) for u in ups)}"\n'}]

    def b_download(self, c, n):
        d = f'dl{n}'
        w = {'path': x('runner.temp') + '/' + d}
        up = [k for k in c['needs'] if k in c['wfarts']]
        q = self.ch('pat', 'pat', 'merge', 'merge', 'none', 'name')
        if q in ('pat', 'merge'):
            w['pattern'] = self.ch(f'{c["w"]}-{up[0]}-*', f'*-{up[0]}-?0', f'{c["w"]}-{{{up[0]},zz}}-*', f'{c["w"]}-{up[0]}-[!1]*')
            if q == 'merge':
                w['merge-multiple'] = self.ch(True, 'true')
        elif q == 'none':
            w['pattern'] = 'nope-*'
        elif q == 'name':
            w['name'] = self.ch(f'{c["w"]}-nope', '${{ needs.' + up[0] + '.outputs.art }}')
        # only artifacts of jobs that are done: every pattern reads those of `needs` and their needs
        s = {'id': f'bg{n}a' if self.p(.4) else f'dl{n}', 'uses': 'actions/download-artifact@v7', 'with': w, 'continue-on-error': True}
        out = [s]
        if s['id'].startswith('bg'):
            s['background'] = True
            out.append({'wait': s['id']})
        return out + [{'name': f'ls{n}', 'if': 'always()', 'run': f'cd "$RUNNER_TEMP"\necho "DIFF::d{n}={oc(s["id"])} $(find {d} -type f 2>/dev/null | LC_ALL=C sort | while read -r f; do printf "%s:%s " "$f" "$(cksum < "$f" | cut -d" " -f1)"; done)"\n'}]

    def b_cache(self, c, n):
        """save and restore with restore keys; the keys hold the run id, so runs do not see each other"""
        k = f'nu-{n}-' + x('github.run_id') + '-' + x('job.check_run_id')
        q = f'ca{n}-{c["key"]}' if not c.get('inputs') else x('runner.temp') + f'/ca{n}'
        p = self.ch(q, x('runner.temp') + f'/ca{n}', f'{q}/**/*.txt\n{q}/deep\n')
        d = p.split('\n')[0].split('/**')[0].replace(x('runner.temp'), '$RUNNER_TEMP')
        mk = {'name': f'cmk{n}', 'run': f'mkdir -p "{d}/deep"\necho one > "{d}/a.txt"\necho zwei > "{d}/deep/ü"\n'}
        sv = {'id': f'bg{n}a', 'uses': 'actions/cache/save@v5', 'with': {'path': p, 'key': k + '-A'}}
        rm = {'name': f'crm{n}', 'if': 'always()', 'run': f'rm -rf "{d}"\n'}
        rs = {'id': f'cr{n}', 'uses': self.ch('actions/cache/restore@v5', 'actions/cache@v5'), 'with': {'path': p, 'key': k + self.ch('-A', '-B', '-a'), 'restore-keys': self.ch(f'{k}-\n', f'nope\n{k}\n', f'{k}-Z\n')}}
        if self.p(.2):
            rs['with']['fail-on-cache-miss'] = True
        if self.p(.2):
            rs['with']['lookup-only'] = True
        o = 'steps.' + rs['id'] + '.outputs.'
        out = [mk] + ([dict(sv, background=True), {'wait': sv['id']}] if self.p(.5) else [sv]) + [rm, rs]
        if self.p(.3) and rs['uses'].endswith('restore@v5'):
            rs['background'] = True
            rs['id'] = f'bg{n}b'
            o = 'steps.' + rs['id'] + '.outputs.'
            out.append({'wait-all': True})
        run = f'echo "DIFF::c{n}={oc(rs["id"])} hit=[{x(o + "cache-hit")}] match=[$(printf %s "$M" | sed "s/.*-//")] $(cd "{d}" 2>/dev/null && find . -type f | LC_ALL=C sort | tr "\\n" " ")"\n'
        return out + [{'name': f'cls{n}', 'if': 'always()', 'env': {'M': x(o + 'cache-matched-key')}, 'run': run}]

    # ---------- action trees ----------
    def tree(self, t):
        """three composite actions with the same step ids; input `fail` names the level that fails, `soft` the levels that tolerate"""
        r = self.r
        for lv in (3, 2, 1):
            nm = f't{t}l{lv}'
            tag = x('inputs.tag') + f'.L{lv}'
            st = []
            s1 = {'id': 's1', 'shell': self.ch('bash', 'sh'), 'env': {'LV': self.ch(f'env-{lv}', x('inputs.tag'))}, 'run':
                  f'echo "DIFF::{tag}.s1={x("inputs.v")} $LV {x("job.status")} [{x("steps.s2.outcome")}]"\necho "v={x("inputs.v")}{lv}" >> "$GITHUB_OUTPUT"\n' + self.put('w', 'GITHUB_OUTPUT')
                  + (f'echo "NUT{lv}={x("inputs.tag")}" >> "$GITHUB_ENV"\n' if self.p(.5) else '') + f'{x(f"contains(inputs.fail, {chr(39)}s1-{lv}{chr(39)}) && {chr(39)}exit 3{chr(39)} || {chr(39)}:{chr(39)}")}\n'}
            if self.p(.4):
                s1['continue-on-error'] = x(f"contains(inputs.soft, 's1-{lv}')")
            st.append(s1)
            if lv < 3:
                s2 = {'id': 's2', 'uses': f'./.github/actions/t{t}l{lv + 1}', 'with': {'tag': x('inputs.tag'), 'v': self.ch(x('steps.s1.outputs.v'), x('inputs.v'), x("case(steps.s1.outcome == 'success', steps.s1.outputs.v, 'bad')")),
                      'fail': x('inputs.fail'), 'soft': x('inputs.soft')}}
                # KNOWN pn2: continue-on-error of a composite step reads the inner inputs, which have the same names here
                s2['continue-on-error'] = self.ch(x(f"contains(inputs.soft, 's2-{lv}')"), x(f"contains(inputs.soft, 's2-{lv}')"), False)
                if self.p(.4):
                    s2['if'] = self.ch('always()', 'success()', '!cancelled()', x('!cancelled()'))
                st.append(s2)
            a = {'id': 's3', 'uses': './.github/actions/nupost', 'with': {'tag': tag, 'fail': x(f"contains(inputs.fail, 'n-{lv}') && 'main' || (contains(inputs.fail, 'p-{lv}') && 'post' || '')")}}
            if self.p(.5):
                a['if'] = self.ch('always()', 'failure()', 'success()')
            st.insert(r.randint(0, len(st)), a)
            st.append({'id': 's4', 'if': self.ch('always()', 'always()', 'failure()', "always() && steps.s1.outcome == 'failure'"), 'shell': 'bash',
                       'run': f'echo "DIFF::{tag}.s4=s1={x("steps.s1.outcome")}/{x("steps.s1.conclusion")} s2={x("steps.s2.outcome")}/{x("steps.s2.conclusion")}/{x("steps.s2.outputs.v")} s3={x("steps.s3.outcome")} {x("job.status")} f={x("contains(steps.*.outcome, " + chr(39) + "failure" + chr(39) + ")")} NUT=$NUT1-$NUT2-$NUT3"\n'})
            outs = {'v': {'description': 'o', 'value': x('steps.s2.outputs.v || steps.s1.outputs.v')}, 'w': {'description': 'o', 'value': self.ch(x('steps.s1.outputs.w'), x('steps.s2.outputs.w'), x("case(steps.s2.outcome == 'failure', 'f2', steps.s1.outputs.v)"))},
                    'n': {'description': 'o', 'value': x('steps.s3.outputs.n')}}
            self.files[f'.github/actions/{nm}/action.yml'] = {'name': nm, 'description': 'd', 'inputs': {'tag': {'required': True}, 'v': {'default': 'dv'}, 'fail': {'default': ''}, 'soft': {'default': ''}},
                                                               'outputs': outs, 'runs': {'using': 'composite', 'steps': st}}

    FAILS = ['', '', '', '', '', '', 's1-1', 's1-2', 's1-3', 'n-1', 'n-2', 'n-3', 'p-1', 'p-2', 'p-3', 's1-3 p-1', 's1-2 n-3']

    def b_tree(self, c, n):
        t = self.r.randint(0, 3)
        sid = self.ch(f'tr{n}', 's1', 's2')     # the ids inside are s1 to s4 as well
        if sid in c['ids']:
            sid = f'tr{n}'
        fail = self.r.choice(self.FAILS)
        soft = self.ch('', 's1-3', 's2-2', 's2-1', 's1-2', 's2-2 s2-1')
        u = {'id': sid, 'uses': self.ch('./', '$/', './') + f'.github/actions/t{t}l1', 'with': {'tag': f'{n}', 'v': self.ch('q', x('github.event_name')), 'fail': fail, 'soft': soft}}
        if self.p(.6):
            u['continue-on-error'] = True
        if self.p(.25) and 'p-' not in fail and not c.get('bgpost'):       # KNOWN pb11: one background action with posts per job
            u['background'] = True
            u['id'] = sid = f'bg{n}a'
            c['bgpost'] = True
            out = [u, {'wait': sid}]
        else:
            out = [u]
        c['ids'].append(sid)
        c['outs'] += [x(f'steps.{sid}.outputs.v'), x(f'steps.{sid}.outputs.w')]
        env = {'TV': x(f'steps.{sid}.outputs.v'), 'TW': x(f'steps.{sid}.outputs.w'), 'TN': x(f'steps.{sid}.outputs.n')}
        return out + [{'name': f'trc{n}', 'if': 'always()', 'env': env, 'run': H + f'echo "DIFF::t{n}={oc(sid)} $TV $(h "$TW") $TN [{x("steps.s3.outcome")}] {x("job.status")} NUT=$NUT1-$NUT2-$NUT3"\n'}]

    def b_node(self, c, n):
        sid = f'nd{n}'
        s = {'id': sid, 'uses': self.ch('./', '$/') + '.github/actions/nupost', 'with': {'tag': f'nd{n}', 'fail': self.ch('', '', '', 'main', 'post'), 'late': x('job.status')}}
        if self.p(.4):
            s['continue-on-error'] = True
        if self.p(.3):
            s['env'] = {'NENV': x('steps.' + self.r.choice(c['ids']) + '.outcome') if c['ids'] else 'e'}
        c['ids'].append(sid)
        c['outs'].append(x(f'steps.{sid}.outputs.n'))
        return [s]

    # ---------- expressions, contexts ----------
    def b_expr(self, c, n):
        I = self.r.choice(c['ids']) if c['ids'] else 'nope'
        o = [f"case(steps.{I}.outcome == 'success', 'S', steps.{I}.outcome == 'failure', 'F', 'other')", "case(failure(), 'f', success(), 's', 'c')" if False else "case(job.status == 'success', 1.50, 'no')",
             "toJSON(fromJSON('{\"b\":[1,2,{\"c\":null}],\"a\":true}').b[2])", "join(steps.*.outcome, '-')", "join(steps.*.conclusion, '-')",
             "format('{0}|{{1}}|{1}', github.ref_type, strategy.job-total)", "contains(fromJSON('[\"a\",\"B\"]'), 'b')", "endsWith(job.workflow_ref, github.ref)", "job.workflow_repository == github.repository",
             "job.workflow_sha == github.sha", "job.workflow_file_path", "job.check_run_id != ''", "github.workflow_ref == job.workflow_ref", "github.job", "runner.os", "toJSON(job.services)", "job.container.id == ''",
             "fromJSON(case(github.ref_type == 'tag', '[1]', '[2,3]'))[1]", "case(null, 1, '', 2, 0, 3, 'x' == 'X', 4, 5)", "toJSON(matrix)", "toJSON(inputs)" if c.get('inputs') else "strategy.max-parallel", "github.action",
             "github.event.ref == github.ref", "!!steps.nope && 1 || 2", "steps['nope'].outputs['x'] == null"]
        if c['needs']:
            k = self.r.choice(c['needs'])
            o += [f"needs.{k}.result", f"case(needs.{k}.result == 'skipped', 'sk', needs.{k}.outputs.a != '', needs.{k}.outputs.a, 'none')", "join(needs.*.result, ',')", f"needs['{k.upper()}'].outputs['E']", "toJSON(needs.*.outputs.k)"] * 2
        if c.get('inputs'):
            o += ["inputs.path", "inputs.flag && 'on' || 'off'", "case(inputs.flag, inputs.num, 0 - 0)" if False else "case(inputs.flag, inputs.num, 'n')", "github.event.inputs.path", "secrets.TOK == 'nu-dummy-value-1'", "secrets.NOPE == ''"] * 2
        q = self.r.sample(o, min(len(o), 7))
        env = {f'X{i}': x(e) for i, e in enumerate(q)}
        return [{'name': f'ex{n}', 'if': self.ch('always()', 'always()', "always() && case(github.event_name == 'push', true, false)"), 'env': env, 'run': ''.join(f'echo "DIFF::x{n}.{i}=$(printf %s "$X{i}" | tr -d "\\n" | sed "s/  */ /g")"\n' for i in range(len(q)))}]

    def b_run(self, c, n):
        """plain steps: conditions on earlier ids, defaults, tolerated errors"""
        out = []
        for i in range(self.r.randint(1, 3)):
            sid = f'r{n}{i}'
            s = {'id': sid}
            if c['ids'] and self.p(.6):
                a = self.r.choice(c['ids'])
                s['if'] = self.ch(f"steps.{a}.outcome == 'failure'", f"always() && steps.{a}.conclusion == 'success'", f"failure() && steps.{a}.outcome != 'skipped'", "failure() || cancelled()",
                                  f"always() && case(steps.{a}.outcome == 'failure', steps.{a}.conclusion == 'success', steps.{a}.outcome == 'success', true, false)", '!failure()', f"always() && contains(steps.*.outcome, 'failure')")
                if s['if'].startswith('!'):
                    s['if'] = x(s['if'])
            code = self.r.randint(1, 9) if self.p(.15) else 0
            if self.p(.45):
                s['continue-on-error'] = True
            if self.p(.2):
                s['working-directory'] = self.ch(x('runner.temp'), x("case(runner.os == 'Linux', '/tmp', '.')"))
            s['run'] = f'echo "DIFF::{sid}=ran {x("job.status")}"\n' + self.put('v', 'GITHUB_OUTPUT') + (f'exit {code}\n' if code else '')
            c['ids'].append(sid)
            c['outs'].append(x(f'steps.{sid}.outputs.v'))
            out.append(s)
        return out

    def b_mask(self, c, n):
        a = f'bg{n}a'
        v = f'nu-dummy-mask-{n}'
        c['ids'].append(a)
        return [{'id': a, 'background': True, 'run': f'echo "::add-mask::{v}"\necho "v={v}" >> "$GITHUB_OUTPUT"\necho "NM{n}=pre {v} post" >> "$GITHUB_ENV"\n'}, {'wait': a},
                {'name': f'msk{n}', 'if': 'always()', 'run': f'echo "DIFF::m{n}={x("steps." + a + ".outputs.v")} $NM{n} {x("contains(steps." + a + ".outputs.v, " + chr(39) + "dummy" + chr(39) + ")")}"\n'}]

    def b_timeout(self, c, n):
        """a step that runs over its limit, in the foreground or background, and the clean up"""
        c['to'] = True
        q = self.ch('fg', 'bg', 'bgc')
        t = {'id': f'to{n}', 'timeout-minutes': 1, 'run': f'echo "v=before" >> "$GITHUB_OUTPUT"\necho "NT{n}=set" >> "$GITHUB_ENV"\nexec sleep 80\n'}
        out = [t]
        if q != 'fg':
            t['background'] = True
            t['id'] = f'bg{n}a'
            out += [{'name': f'wh{n}', 'run': f'echo "DIFF::o{n}.while=[{x("steps.bg" + str(n) + "a.outcome")}] $NT{n}"\n'}, {'wait': t['id']}]
        if self.p(.4) or q == 'bgc':
            t['continue-on-error'] = True
        i = t['id']
        return out + [{'name': f'ton{n}', 'run': f'echo "DIFF::o{n}.next=ran $NT{n}"\n'}, {'name': f'tof{n}', 'if': self.ch('always()', 'failure() || success()'), 'run': f'echo "DIFF::o{n}={oc(i)} {x("steps." + i + ".outputs.v")} {x("job.status")} $NT{n}"\n'}]

    # ---------- jobs ----------
    def ctx(self, jid, c):
        env = {'NEEDS': x('toJSON(needs)')}
        t = 'one(){ printf %s "$1" | tr -d "\\r\\n" | sed "s/  */ /g" | sed "s/[^ \\",]\\{120,\\}/LONG/g"; }\necho "DIFF::needs=$(one "$NEEDS")"\n'
        if c.get('mx'):
            env['MX'] = x('toJSON(matrix)')
            t += 'echo "DIFF::mx=$(one "$MX") ' + x('strategy.job-index') + '/' + x('strategy.job-total') + '"\n'
        if c.get('inputs'):
            env['IN'] = x('toJSON(inputs)')
            env['SEC'] = x("format('{0} {1} {2}', secrets.tok == 'nu-dummy-value-1', secrets.TOK2 != '', secrets.other == '')")
            t += 'echo "DIFF::in=$(one "$IN") $SEC"\n'
        return {'name': 'ctx', 'if': 'always()', 'env': env, 'run': t}

    def jobif(self, c):
        o = ['always()', 'always()', 'always()', '!cancelled()', 'success()', "case(github.event_name == 'push', true, false)", 'success() || failure()']
        if c['needs']:
            k = self.r.choice(c['needs'])
            o += [f"always() && needs.{k}.result != 'skipped'", f"failure() && needs.{k}.result == 'failure'", f"always() && case(needs.{k}.result == 'success', needs.{k}.outputs.k == 'lit', needs.{k}.result == 'failure', true, false)",
                  f"always() && needs.{k}.outputs.a != ''", f"!cancelled() && needs.{k}.result == 'success'", f"needs.{k}.outputs.k"] * 2
        if c.get('inputs'):
            o += ['inputs.flag', '!inputs.flag', "always() && inputs.num > 1", "case(inputs.flag, true, false)"] * 2
        e = self.r.choice(o)
        return x(e) if e[0] == '!' or self.p(.3) else e

    def job(self, w, jid, needs, wfarts, called=None, bg=True):
        c = {'needs': needs, 'ids': [], 'outs': [], 'paths': [], 'arts': [], 'key': jid, 'w': w, 'wfarts': wfarts}
        if called:
            c['inputs'] = True
            c['key'] = jid + '-' + x("replace") if False else jid
        j = {}
        if needs:
            j['needs'] = needs
        if self.p(.75 if needs else .15):
            j['if'] = self.jobif(c)
        # strategy
        if not called and self.p(.35):
            q = self.ch('whole', 'mx', 'inc', 'plain', 'plain')
            dy = [k for k in needs if k in self.lits]
            if q == 'whole' and dy:
                j['strategy'] = x(f"fromJSON(needs.{dy[0]}.outputs.strat || '{{\"matrix\":{{\"a\":[\"z\"]}}}}')")
            elif q == 'mx' and dy:
                j['strategy'] = {'fail-fast': False, 'max-parallel': x("fromJSON('1')"), 'matrix': x(f"fromJSON(needs.{dy[0]}.outputs.mx || '{{\"a\":[\"y\"]}}')")}
            elif q == 'inc' and dy:
                j['strategy'] = {'fail-fast': x("github.event_name != 'push'"), 'max-parallel': 1, 'matrix': {'a': ['p', 'q'], 'include': x(f"fromJSON(needs.{dy[0]}.outputs.inc || '[]')")}}
            else:
                j['strategy'] = {'fail-fast': self.ch(False, x("case(github.event_name == 'push', false, true)")), 'max-parallel': self.ch(1, 2), 'matrix': self.ch({'a': ['p', 'q']}, {'a': ['p'], 'b': [1, True]}, {'include': [{'a': 'p', 'b': 'x y'}, {'a': 'q'}]})}
            c['mx'] = True
            c['key'] = jid + '-' + x('strategy.job-index')
            j['name'] = f'{jid} ' + x('matrix.a') + ' ' + x("case(matrix.b == '', 'no', matrix.b)")
        elif self.p(.25):
            j['name'] = f'{jid} ' + self.ch(x("case(github.ref_type == 'tag', 'rel', 'dev')"), 'é (x)', 'plain')
        if self.p(.2):
            j['continue-on-error'] = self.ch(True, x("case(github.event_name == 'push', true, false)"), x("matrix.a == 'p'") if c.get('mx') else x('github.run_attempt == 1'))
        if self.p(.2):
            j['timeout-minutes'] = self.ch(6, x("case(github.ref_type == 'branch', 7, 8)"))
        if self.p(.12):
            j['cancel-timeout-minutes'] = self.ch(2, x("fromJSON('3')"))
        if self.p(.15) and not called:
            j['environment'] = self.ch('nu-env', {'name': 'nu-env', 'url': 'https://example.com/' + x('steps.last.outputs.p')}, {'name': 'nu-env', 'deployment': False}, {'name': x("case(github.ref_type == 'tag', 'nu-x', 'nu-env')"), 'deployment': x("github.ref_type == 'tag'")})
        if self.p(.12):
            g = f'nu-{w}-{jid}' + ('-' + x('strategy.job-index') if c.get('mx') else '') + ('-' + x('inputs.path') if called else '') + '-' + x('github.run_id')
            j['concurrency'] = self.ch(g, {'group': g, 'queue': self.ch('single', 'max')}, {'group': g, 'cancel-in-progress': False})
        if self.p(.4):
            j['env'] = self.r.choice(self.envs)      # shared object: YAML alias
        if self.p(.3):
            j['defaults'] = self.r.choice(self.defs)
        cont = not called and self.p(.12)
        j['runs-on'] = self.ch('ubuntu-latest', ['ubuntu-latest'], x("case(true, 'ubuntu-latest', 'nope')"))
        steps = [self.ctx(jid, c)]
        if cont:
            j['container'] = {'image': 'alpine:3.20', 'env': {'CENV': 'c-' + x('github.event_name')}}
            j['defaults'] = {'run': {'shell': 'sh'}}
            blocks = [self.b_run, self.b_expr, self.b_writers, self.b_mask]
        else:
            steps.insert(0, {'uses': 'actions/checkout@v6'})
            if not called and self.p(.1):
                j['services'] = {'cachesrv': {'image': 'redis:7-alpine', 'ports': [f'{16400 + self.port}:6379'], 'options': '--health-cmd "redis-cli ping" --health-interval 2s --health-retries 15'}}
                steps.append({'name': 'svc', 'if': 'always()', 'run': f'exec 3<>/dev/tcp/127.0.0.1/{16400 + self.port}\nprintf "PING\\r\\n" >&3\nread -r l <&3\necho "DIFF::svc=$l {x("job.services.cachesrv.ports[6379]")}"\n', 'shell': 'bash'})
                self.port += 1
            blocks = [self.b_writers, self.b_writers, self.b_fail, self.b_server, self.b_cache, self.b_tree, self.b_tree, self.b_tree, self.b_node, self.b_expr, self.b_expr, self.b_run, self.b_run, self.b_mask]
            if not called:
                blocks += [self.b_upload, self.b_upload]
                if any(k in wfarts for k in needs):
                    blocks += [self.b_download] * 8
        if self.nto < 2 and not cont and self.p(.15):
            self.nto += 1
            blocks = blocks + [self.b_timeout] * 20
        for n in range(self.r.randint(2, 4)):
            b = self.r.choice(blocks)
            if b == self.b_timeout and c.get('to'):
                b = self.b_run
            steps += b(c, n)
        steps.append({'id': 'last', 'if': 'always()', 'run': f'echo "p={jid}" >> "$GITHUB_OUTPUT"\n' + (self.put('big', 'GITHUB_OUTPUT') if self.p(.4) else 'echo "big=small" >> "$GITHUB_OUTPUT"\n')})
        steps.append({'name': 'endsnap', 'if': 'always()', 'env': {'S': x('toJSON(steps)')},
                      'run': f'echo "DIFF::stepsend=$(printf %s "$S" | tr -d "\\r\\n" | sed "s/  */ /g" | sed "s/{"[^ " + chr(92) + chr(34) + ",]" + chr(92) + "{120," + chr(92) + "}"}/LONG/g" | sed "s/{x("github.run_id")}/RUNID/g")"\necho "DIFF::end={x("job.status")} $(env | grep "^NU_\\|^WE" | LC_ALL=C sort | cksum | cut -d" " -f1)"\n'})
        outs = {'k': 'lit', 'a': self.r.choice(c['outs']) if c['outs'] else x('steps.last.outputs.p'), 'e': x('env.WE1'), 'art': f'{w}-{c["key"]}-00'}
        if c['outs']:
            outs['b'] = self.r.choice(c['outs'])
        outs['z'] = self.ch(x("case(failure(), 'f', 's')") if False else x("case(job.status == 'success', 'js', 'jf')"), x('steps.last.outputs.big'), x("contains(steps.*.outcome, 'failure')"))
        if c.get('mx'):     # legs that end at the same time: the same value from each leg
            outs = {'k': 'lit', 'art': f'{w}-{jid}-0-00', 'one': x("strategy.job-index == 0 && 'first' || ''")}
        else:
            outs['mx'] = '{"a":["m1","m2"],"b":[1]}'
            outs['inc'] = self.ch('[{"a":"p","b":7},{"a":"r"}]', '[]', x("case(job.status == 'success', '[{\"b\":2}]', '[]')"))
            outs['strat'] = '{"max-parallel":1,"fail-fast":false,"matrix":{"a":["s1","s2"],"exclude":[{"a":"s2"}]}}'
            self.lits.add(jid)
        j['outputs'] = outs
        if c.get('mx') and c['arts'] and not called:
            pass
        j['steps'] = steps
        if c['arts']:
            wfarts.append(jid)
        return j

    # ---------- calls three deep ----------
    def callee(self, name, below, last=False):
        """below: file of the next level or None"""
        self.lits = set()
        self.envs = [{'WE1': 'c-' + name, 'WE2': x('inputs.path')}, {'WE1': x("case(inputs.flag, 'on', 'off')")}]
        self.defs = [{'run': {'shell': 'bash'}}, {'run': {'working-directory': x('github.workspace')}}]
        jobs, arts = {}, []
        for k in range(1 if below else self.r.randint(1, 2)):
            jid = self.ch('build', 'k') + ('' if k == 0 else str(k))
            jobs[jid] = self.job(name[:2], jid, [list(jobs)[-1]] if jobs and self.p(.8) else [], arts, True)
            if k == 0:
                jobs[jid].pop('if', None)      # KNOWN nk1: a call whose jobs are all skipped
        ids = list(jobs)
        if below:
            nd = self.ch([], [ids[0]], [ids[0]])
            j = {'needs': nd} if nd else {}
            if self.p(.3):
                j['if'] = self.ch('always()', '!cancelled()', 'inputs.flag', "always() && inputs.num >= 0")
                if j['if'][0] == '!':
                    j['if'] = x(j['if'])
            if self.p(.5) and self.leaf1.get(below):
                j['strategy'] = {'fail-fast': False, 'max-parallel': self.ch(1, 3), 'matrix': {'m': self.ch(['x', 'y'], [1, 2], ['é', 'b c'])}}
                j['name'] = f'deep ' + x('matrix.m')
            j['uses'] = f'./.github/workflows/{below}'
            j['with'] = {'path': x('inputs.path') + '/' + (x('matrix.m') if 'strategy' in j else name[:2]), 'flag': self.ch(x('inputs.flag'), x('!inputs.flag'), True), 'num': self.ch(x('inputs.num'), x("fromJSON(case(inputs.flag, '2', '0'))"), 5),
                         'fail': x('inputs.fail')}
            j['secrets'] = self.ch('inherit', {'tok': x('secrets.tok')}, 'inherit')
            jobs['deep'] = j
            ids.append('deep')
        if self.p(.6):
            jobs['z'] = self.job(name[:2], 'z', self.r.sample(ids, len(ids)), arts, True)
        outs = {'a': {'value': x(f'jobs.{ids[0]}.outputs.a')}, 'k': {'value': x(f"jobs.{ids[-1]}.outputs.k || 'none'")}, 'r': {'value': x('join(jobs.*.result, \'+\')') if False else x(f'jobs.{ids[-1]}.result')},
                'e': {'value': x("case(inputs.flag, jobs." + ids[0] + ".outputs.e, inputs.path)")}, 'mx': {'value': '{"a":["c1"]}'}, 'inc': {'value': '[]'}}
        d = {'name': 'called ' + name, 'on': {'workflow_call': {'inputs': {'path': {'type': 'string', 'default': 'root'}, 'flag': {'type': 'boolean', 'default': self.ch(True, False)}, 'num': {'type': 'number', 'default': self.ch(0, 2.5)},
             'fail': {'type': 'string', 'required': self.p(.0)}}, 'secrets': {'tok': {'required': False}}, 'outputs': outs}}, 'jobs': jobs}
        # planted failure at this level
        first = jobs[ids[0]]
        i = self.r.randint(1, len(first['steps']) - 2)
        first['steps'].insert(i, {'name': 'plant', 'run': f'echo "DIFF::plant={x("contains(inputs.fail, " + chr(39) + name[:2] + chr(39) + ")")}"\n{x("contains(inputs.fail, " + chr(39) + name[:2] + chr(39) + ") && " + chr(39) + "exit 7" + chr(39) + " || " + chr(39) + chr(39))}\n'})
        self.files['.github/workflows/' + name] = d
        self.leaf1[name] = not below and not any('strategy' in v for v in jobs.values())

    def calljob(self, w, jid, needs):
        n = self.r.choice(self.tops)
        c = {'needs': needs}
        j = {}
        if needs:
            j['needs'] = needs
        if self.p(.7):
            j['if'] = self.jobif(c)
        if self.p(.25):
            j['concurrency'] = {'group': f'nu-{w}-{jid}-' + x('github.run_id'), 'cancel-in-progress': self.ch(True, False)}
        j['uses'] = './.github/workflows/' + n
        j['with'] = {'path': self.ch('top', x('github.event_name'), x(f"needs.{needs[0]}.outputs.k || 'no'") if needs else 'é ü'), 'fail': self.ch('', '', '', 'r1', 'r2', 'r3')}
        if self.p(.6):
            j['with']['flag'] = self.ch(True, False, x("case(github.ref_type == 'tag', false, true)"))
        if self.p(.4):
            j['with']['num'] = self.ch(3, x("fromJSON('1.5')"))
        j['secrets'] = self.ch({'tok': 'nu-dummy-value-1'}, {'tok': 'nu-dummy-value-1'}, 'inherit')
        self.lits.add(jid)
        return j

    def cancels(self, w, jobs):
        """fail-fast cancel, and a cancel by a concurrency group: needs --parallel in lci"""
        q = self.ch('ff', 'conc', 'jobto', 'tocall')     # ffcall, conccall: filed nu1, nu2
        cl = [{'id': 'slow', 'run': 'echo "v=half" >> "$GITHUB_OUTPUT"\necho "HALF=1" >> "$GITHUB_ENV"\ntouch "${SHAREDNU:-/tmp}/nu-cx-$GITHUB_WORKFLOW-$GITHUB_RUN_ID"\nexec sleep 100\n'},
              {'name': 'n', 'run': 'echo "DIFF::cx.next=ran"\n'},
              {'name': 'c', 'if': 'cancelled()', 'run': f'echo "DIFF::cx.cancelled={x("steps.slow.outcome")}/{x("steps.slow.conclusion")} {x("steps.slow.outputs.v")} $HALF {x("job.status")}"\n'},
              {'name': 'f', 'if': 'failure()', 'run': 'echo "DIFF::cx.failure=ran"\n'},
              {'id': 'fin', 'if': 'always()', 'run': f'echo "DIFF::cx.always={x("job.status")}"\necho "o=fin" >> "$GITHUB_OUTPUT"\n'}]
        co = {'uses': 'actions/checkout@v6'}
        post = {'uses': './.github/actions/nupost', 'with': {'tag': 'cx', 'late': x('job.status')}}
        outs = {'o': x('steps.fin.outputs.o'), 'v': x('steps.slow.outputs.v'), 'k': 'lit'}
        if q.endswith('call'):
            nm = f'x{w}.yml'
            slow = {'runs-on': 'ubuntu-latest', 'outputs': outs, 'steps': [co, post, {'if': "inputs.a == 'bad'", 'env': {'T': x('github.token')}, 'run': 'bash .github/wait.sh "cx (slow) / slow"\nexit 1\n'}] + cl}
            if q == 'tocall':
                slow['timeout-minutes'] = 1
            mk = lambda i, n, **k: dict(k, **{'needs': n, 'if': i, 'runs-on': 'ubuntu-latest', 'steps': [{'id': 'q', 'run': f'echo "DIFF::cz={x("toJSON(needs.*.result)")} {x("job.status")}"\n'.replace(x('toJSON(needs.*.result)'), x("join(needs.*.result, ',')"))}]})
            cj = {'slow': slow, 'any': mk(self.ch('always()', x('!cancelled()'), 'cancelled()'), ['slow']), 'nxt': mk('success()', ['slow']), 'end': mk('always()', ['any', 'nxt'])}
            self.files['.github/workflows/' + nm] = {'name': 'x', 'on': {'workflow_call': {'inputs': {'a': {'type': 'string'}}, 'outputs': {k: {'value': x(f'jobs.slow.outputs.{k}')} for k in outs} | {'s': {'value': x("jobs.slow.result")}, 'n': {'value': x("case(jobs.any.result == 'success', 'any', jobs.end.result)")}}}}, 'jobs': cj}
            jobs['cx'] = {'uses': './.github/workflows/' + nm, 'with': {'a': 'slow'}}
            if q == 'ffcall':
                jobs['cx'] = {'strategy': {'matrix': {'a': ['bad', 'slow']}}, 'uses': './.github/workflows/' + nm, 'with': {'a': x('matrix.a')}}
            elif q == 'conccall':
                g = {'group': f'nu-cx-{w}-' + x('github.run_id'), 'cancel-in-progress': True}
                jobs['cx']['concurrency'] = g
                jobs['cw'] = {'runs-on': 'ubuntu-latest', 'steps': [co, {'env': {'T': x('github.token')}, 'run': 'bash .github/wait.sh "cx / slow"\n'}]}
                jobs['cy'] = {'needs': 'cw', 'concurrency': g, 'runs-on': 'ubuntu-latest', 'steps': [{'run': 'echo "DIFF::cy=ran"\n'}]}
        elif q == 'ff':
            jobs['cx'] = {'strategy': {'matrix': {'a': ['bad', 'slow']}}, 'runs-on': 'ubuntu-latest', 'outputs': outs, 'steps': [co, post, {'if': "matrix.a == 'bad'", 'env': {'T': x('github.token')}, 'run': 'bash .github/wait.sh "cx (slow)"\nexit 1\n'}] + cl}
            if self.p(.3):
                jobs['cx']['continue-on-error'] = x("matrix.a == 'slow'")
        elif q == 'conc':
            g = {'group': f'nu-cx-{w}-' + x('github.run_id'), 'cancel-in-progress': self.ch(True, x("case(github.event_name == 'push', true, false)"))}
            jobs['cx'] = {'concurrency': g, 'runs-on': 'ubuntu-latest', 'outputs': outs, 'steps': [co, post] + cl}
            jobs['cw'] = {'runs-on': 'ubuntu-latest', 'steps': [co, {'env': {'T': x('github.token')}, 'run': 'bash .github/wait.sh cx\n'}]}
            jobs['cy'] = {'needs': 'cw', 'concurrency': g, 'runs-on': 'ubuntu-latest', 'steps': [{'run': 'echo "DIFF::cy=ran"\n'}]}
        else:
            jobs['cx'] = {'timeout-minutes': 1, 'runs-on': 'ubuntu-latest', 'outputs': outs, 'steps': [co, post] + cl}
            if self.p(.4):
                jobs['cx']['continue-on-error'] = True
        for i, e in enumerate(self.r.sample(['cancelled()', "failure()", '!success()', "always() && contains(needs.*.result, 'cancelled')", "always() && needs.cx.result == 'cancelled'", "!cancelled()", "always() && needs.cx.outputs.v == 'half'"], 2)):
            jobs[f'ca{i}'] = {'needs': 'cx', 'if': x(e), 'runs-on': 'ubuntu-latest', 'steps': [{'run': f'echo "DIFF::ca={x("needs.cx.result")} {x("needs.cx.outputs.v")} {x("needs.cx.outputs.o")}"\n'}]}
        return ['cx']

    twins = False

    def twin(self, w, jobs, jid, arts):
        """a copy <jid>m of the job with one mutation: both must change in the same way"""
        t = yaml.dump({'j': jobs[jid]}, Dumper=type('ND', (Dumper,), {'anchors': False}), allow_unicode=True, sort_keys=False)
        nd = jobs[jid].get('needs')
        t = re.sub(rf'(?<!needs\.)\b{jid}\b', jid + 'm', t)
        j = yaml.safe_load(t)['j']
        if nd:
            j['needs'] = list(nd)
        kinds = {}
        for m in mutants(self.r, {'jobs': {jid: j}}):
            kinds.setdefault(re.sub(r"[\d']", '', m[1].split(' in ')[0].split(' ', 1)[-1])[:25], []).append(m)
        if not kinds:
            return
        k = min(sorted(kinds), key=lambda q: (self.used.get(q, 0), self.r.random()))
        self.used[k] = self.used.get(k, 0) + 1
        _, what, fn = self.r.choice(kinds[k])
        fn()
        jobs[jid + 'm'] = j
        self.notes.append((w, jid, what))

    def workflow(self, w):
        self.lits, self.nto = set(), 0
        self.envs = [{'WE1': self.ch('ä', 'x y', ''), 'WE2': x('github.event_name')}, {'WE1': x("case(github.ref_type == 'branch', 'br', 'tg')"), 'WE3': '1.0'}]
        self.defs = [{'run': {'shell': self.ch('bash', 'sh')}}, {'run': {'shell': 'bash', 'working-directory': self.ch('.', x('runner.temp') if False else './')}}]
        d = {'name': w, 'on': self.ch('push', ['push'], {'push': {'branches': ['fx/**']}})}
        if self.p(.4):
            d['env'] = self.envs[0]
        if self.p(.3):
            d['defaults'] = self.defs[0]
        if self.p(.2):
            d['concurrency'] = {'group': f'nu-{w}-' + x('github.ref'), 'cancel-in-progress': x("case(github.ref_type == 'tag', false, true)")}
        if self.p(.2):
            d['permissions'] = self.ch({'contents': 'read', 'actions': 'read'}, 'read-all', {'contents': 'read', 'deployments': 'write'})
        jobs, arts, size = {}, [], 1
        k = 0
        if self.p(.6):
            self.cancels(w, jobs)
            size += 5
        nc = 0
        while size < 15:
            jid = f'j{k}'
            k += 1
            ids = [i for i in jobs if i[0] == 'j']
            needs = sorted(self.r.sample(ids, self.r.randint(1, min(3, len(ids))))) if ids and self.p(.75) else []
            if self.p(.3) and nc < 2:
                j = self.calljob(w, jid, needs)
                size += 6
                nc += 1
            else:
                j = self.job(w, jid, needs, arts)
                size += 2 if 'strategy' in j else 1
            jobs[jid] = j
            if k > 9:
                break
        for jid in self.r.sample([a for a in jobs if a[0] == 'j'], min(4, sum(a[0] == 'j' for a in jobs))) if self.twins else []:
            self.twin(w, jobs, jid, arts)
        jobs['sum'] = {'needs': [i for i in jobs if i not in ('cw', 'cy')], 'if': 'always()', 'runs-on': 'ubuntu-latest', 'steps': [self.ctx('sum', {}), {'id': 'all', 'uses': 'actions/download-artifact@v7', 'continue-on-error': True, 'with': {'path': x('runner.temp') + '/all'}}, {'if': 'always()', 'run': f'cd "$RUNNER_TEMP"\necho "DIFF::all={x("steps.all.outcome")} $(find all -type f 2>/dev/null | LC_ALL=C sort | tr "\\n" " ")"\n'}, {'if': 'always()', 'run': f'echo "DIFF::res={x("join(needs.*.result, " + chr(39) + "," + chr(39) + ")")} {x("case(contains(needs.*.result, " + chr(39) + "failure" + chr(39) + "), " + chr(39) + "red" + chr(39) + ", " + chr(39) + "green" + chr(39) + ")")}"\n'}]}
        d['jobs'] = jobs
        self.files[f'.github/workflows/{w}.yml'] = d


JS = r'''const fs = require('fs'), path = require('path'), e = process.env;
const inp = n => e['INPUT_' + n.toUpperCase()] || '';
const post = path.basename(process.argv[1]) === 'post.js';
const tag = inp('tag'), order = path.join(e.RUNNER_TEMP, 'nu_order');
const big = 'zeile ü 日\n  x=1<<E\n' + 'é'.repeat(3000) + '\n';
if (!post) {
  console.log(`DIFF::${tag}.main=${inp('late')} n=${e.NENV || ''}`);
  fs.appendFileSync(e.GITHUB_OUTPUT, `n=nv-${tag}\n`);
  fs.appendFileSync(e.GITHUB_STATE, `m<<Q_Q\n${big}\nQ_Q\nk=sk-${tag}\n`);
  if (inp('fail') === 'main') process.exitCode = 1;
} else {
  fs.appendFileSync(order, tag + ',');
  console.log(`DIFF::${tag}.post=${inp('late')} st=${e.STATE_m === big} ${e.STATE_k} order=${fs.readFileSync(order, 'utf8')}`);
  if (inp('fail') === 'post') process.exitCode = 1;
}
'''


def dump(d):
    if isinstance(d, str):
        return d
    t = yaml.dump(d, Dumper=Dumper, sort_keys=False, width=100000, allow_unicode=True)
    return re.sub(r"(?m)^'on':", 'on:', t).replace('wait-all: null', 'wait-all:')


def write(fx, files):
    d = os.path.join(ROOT, 'fixtures', fx)
    shutil.rmtree(d, ignore_errors=True)
    for p, v in files.items():
        q = os.path.join(d, p)
        os.makedirs(os.path.dirname(q), exist_ok=True)
        open(q, 'w', encoding='utf-8').write(dump(v))
    open(os.path.join(d, 'difftest.json'), 'w').write('{"lci_args": ["--parallel", "4"]}\n')
    open(os.path.join(d, 'sub.txt'), 'w').write('x\n')


WAIT = '''# wait until the step "Run echo "v=half"..." of job $1 runs
if [ "$RUNNER_ENVIRONMENT" != github-hosted ]; then
  for i in $(seq 200); do [ -f "${SHAREDNU:-/tmp}/nu-cx-$GITHUB_WORKFLOW-$GITHUB_RUN_ID" ] && break; sleep 0.5; done
  sleep 2; exit 0
fi
for i in $(seq 40); do
  curl -s -H "Authorization: Bearer $T" "$GITHUB_API_URL/repos/$GITHUB_REPOSITORY/actions/runs/$GITHUB_RUN_ID/jobs?per_page=100" |
    jq -e --arg n "$1" '.jobs[] | select(.name == $n) | .steps[] | select(.status == "in_progress" and (.name | contains("half")))' > /dev/null && break
  sleep 4
done
sleep 8
'''


def base(g):
    g.files['.github/wait.sh'] = WAIT
    g.files['.github/actions/nupost/action.yml'] = {'name': 'nupost', 'description': 'd', 'inputs': {'tag': {'required': True}, 'fail': {'default': ''}, 'late': {'default': 'nolate'}}, 'outputs': {'n': {'description': 'o'}},
                                                     'runs': {'using': 'node24', 'main': 'main.js', 'post': 'post.js'}}
    g.files['.github/actions/nupost/main.js'] = g.files['.github/actions/nupost/post.js'] = JS
    for t in range(4):
        g.tree(t)
    g.leaf1, g.tops = {}, []
    for k in range(3):
        g.callee(f'r3{"abc"[k]}.yml', None)
        g.callee(f'r2{"abc"[k]}.yml', f'r3{"abc"[k]}.yml')
        g.callee(f'r1{"abc"[k]}.yml', f'r2{"abc"[k]}.yml')
        g.tops.append(f'r1{"abc"[k]}.yml')


def walk(d, path=()):
    if isinstance(d, dict):
        for k, v in d.items():
            yield d, k, v, path
            yield from walk(v, path + (k,))
    elif isinstance(d, list):
        for i, v in enumerate(d):
            yield d, i, v, path
            yield from walk(v, path + (i,))


def mutants(r, d):
    """every one-change mutation of the jobs of a workflow: (job, text, function)"""
    out = []

    def sub(box, k, a, b, what):
        v = box[k]
        pos = [m.start() for m in re.finditer(re.escape(a), v)]
        i = r.choice(pos)
        return what + f' {a!r} -> {b!r} in {v[max(0, i - 40):i + 40]!r}', lambda: box.__setitem__(k, v[:i] + b + v[i + len(a):])
    for jid, j in d['jobs'].items():
        if jid in ('cx', 'cw', 'cy', 'sum'):
            continue
        for box, k, v, path in walk(j):
            if isinstance(v, str) and (k == 'if' or '${{' in v) and k not in ('concurrency', 'group'):
                for a, b in ((' == ', ' != '), (' != ', ' == '), (' && ', ' || '), (' || ', ' && '), ('always()', 'success()'), ('failure()', 'always()'), ('.outcome', '.conclusion'), ('.conclusion', '.outcome'), ('!cancelled()', 'cancelled()'),
                             ('success()', 'failure()'), ('.result', '.outputs.k'), ('.outputs.v', '.outputs.w'), ("'success'", "'failure'"), ('.outputs.a', '.outputs.b')):
                    if a in v and (k == 'if' or a not in ('always()',)):
                        out.append((jid, *sub(box, k, a, b, '/'.join(map(str, path)) + '/' + str(k))))
            if k == 'continue-on-error' and v is True:
                out.append((jid, f'{path} continue-on-error true -> false', lambda box=box: box.__setitem__('continue-on-error', False)))
                if path and path[0] == 'steps':
                    out.append((jid, f'{path} continue-on-error moved from the step to the job', lambda box=box, j=j: (box.pop('continue-on-error'), j.__setitem__('continue-on-error', True))))
            if k == 'id' and isinstance(v, str) and 'background' not in box:
                out.append((jid, f'{path} id {v} -> {v}x', lambda box=box, v=v: box.__setitem__('id', v + 'x')))
            if k == 'background':
                out.append((jid, f'{path} background removed', lambda box=box: box.pop('background')))
            if k == 'wait' and isinstance(v, list) and len(v) > 1:
                out.append((jid, f'{path} wait {v} -> {v[1:]}', lambda box=box, v=v: box.__setitem__('wait', v[1:])))
            if k == 'wait' and isinstance(v, str):
                out.append((jid, f'{path} wait moved to the end', lambda box=box, j=j: (j['steps'].remove(box), j['steps'].append(box))))
            if k == 'parallel':
                out.append((jid, f'{path} parallel members one level out', lambda box=box, j=j, v=v: j['steps'].__setitem__(slice(j['steps'].index(box), j['steps'].index(box) + 1), v)))
            if k == 'env' and isinstance(v, dict) and len(v) > 0 and not path:
                out.append((jid, f'{path} env moved from the job to step 1', lambda j=j: j['steps'][1].setdefault('env', {}).update(j.pop('env'))))
            if k in ('restore-keys', 'fail-on-cache-miss', 'merge-multiple', 'secrets', 'max-parallel', 'defaults', 'exclude'):
                out.append((jid, f'{path} {k} removed', lambda box=box, k=k: box.pop(k)))
            if k == 'needs' and isinstance(v, list) and len(v) > 1 and jid != 'sum':
                out.append((jid, f'needs {v} -> {v[1:]}', lambda box=box, v=v: box.__setitem__('needs', v[1:])))
            if k == 'fail' and v in ('', 'r1', 'r2', 'r3'):
                n = {'': 'r3', 'r3': 'r2', 'r2': 'r1', 'r1': ''}[v] if 'uses' in j else 's1-2'
                out.append((jid, f'{path} fail {v!r} -> {n!r}', lambda box=box, n=n: box.__setitem__('fail', n)))
    return out


def mutate(fx, seed, src, names):
    import glob
    r = random.Random(seed)
    files = {}
    s = os.path.join(ROOT, 'fixtures', src)
    for f in glob.glob(s + '/**/*', recursive=True) + glob.glob(s + '/.github/**/*', recursive=True):
        q = os.path.relpath(f, s)
        if os.path.isfile(f) and not re.search(r'/x?w\d+\.yml$', q):
            files[q] = open(f, encoding='utf-8').read()
    note = []
    for i, n in enumerate(names):
        d = copy.deepcopy(yaml.safe_load(open(f'{s}/.github/workflows/{n}', encoding='utf-8')))
        d = {('on' if k is True else k): v for k, v in d.items()}
        d = yaml.safe_load(yaml.dump(d, Dumper=type('ND', (Dumper,), {'anchors': False}), allow_unicode=True, sort_keys=False).replace("'on':", '"on":'))      # no shared objects: one change
        kinds = {}
        for m in mutants(r, d):
            kinds.setdefault(re.sub(r"[\d']", '', m[1].split(' in ')[0].split(' ', 1)[-1])[:25], []).append(m)
        used = mutate.__dict__.setdefault('used', {})
        k = min(sorted(kinds), key=lambda q: (used.get(q, 0), r.random()))
        used[k] = used.get(k, 0) + 1
        jid, what, fn = r.choice(kinds[k])
        fn()
        jobs = d['jobs']
        nd = {a: ([b['needs']] if isinstance(b.get('needs'), str) else b.get('needs') or []) for a, b in jobs.items()}
        keep, more = {jid}, True
        while more:
            more = False
            for a in jobs:
                if a not in keep and a != 'sum' and (set(nd[a]) & keep and any(q in keep for q in nd[a]) or any(a in nd[b] for b in keep)):
                    keep.add(a)
                    more = True
        for a in list(jobs):
            if a not in keep and a != 'sum':
                del jobs[a]
        jobs['sum']['needs'] = [a for a in jobs['sum']['needs'] if a in jobs]
        files[f'.github/workflows/{n}'] = d
        note.append((n, jid, what))
        print(n, jid, what, len(jobs), 'jobs')
    write(fx, files)
    open(os.path.join(ROOT, 'fixtures', fx, 'mutations.txt'), 'w').write(''.join(' '.join(q) + '\n' for q in note))


if __name__ == '__main__':
    if sys.argv[1] == 'mutate':
        mutate(sys.argv[2], int(sys.argv[3]), sys.argv[4], sys.argv[5:])
        sys.exit()
    fx, seed, n = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]) if len(sys.argv) > 3 else 16
    g = Gen(seed)
    g.twins = len(sys.argv) > 4
    base(g)
    for k in range(n):
        g.workflow(f'w{k:02d}')
    write(fx, g.files)
    if g.notes:
        open(os.path.join(ROOT, 'fixtures', fx, 'mutations.txt'), 'w').write(''.join(' '.join(q) + '\n' for q in g.notes))
        print(*g.notes, sep='\n')
    print(fx, 'jobs', [len(v['jobs']) for k, v in g.files.items() if isinstance(v, dict) and 'jobs' in v and '/w' in k])
