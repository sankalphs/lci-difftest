#!/usr/bin/env python3
"""Verdict per catalogue entry -> findings/ms_verdicts.json, the verdicts in ms_catalogue.json, and the table part of findings/ms.md."""
import collections, json, os, re, sys
F = os.environ['ROOT'] + '/findings/'; O = os.environ['ROOT'] + '/out/'
R = os.environ['DT'] + '/res/'
M = ('default', 'isolate', 'hosted')
C = json.load(open(F + 'ms_catalogue.json')); ENT = C if isinstance(C, list) else C['entries']
TREE = 'design (ADR 0030): shared work tree; caught with --isolate'
# verdicts that a person decided: id -> (verdict, note)
MAN = {
 'reu07': ('known #1043', 'text for a boolean call input'), 'rel12': ('known #1156', 'false alarm: `type: bool` of a dispatch input is refused'),
 'rel07': ('design (ADR 0077)', 'new branch from a root commit: lci runs a workflow whose paths are unknown'), 'rel08': ('design (ADR 0077)', 'as rel07'),
 'syn48': ('caught', 'lci: no workflow files'),
 'syp04': ('design (ADR 0041)', 'gap `version:`; --hosted fails'), 'syp15': ('new ms4', TREE), 'syp16': ('new ms4', TREE),
 'art04': ('said (gap)', 'deprecated action: gap `unsupported:invalid-step`'), 'art05': ('said (gap)', 'as art04'), 'per08': ('said (gap)', 'gap checkout-other-repo'),
 'git16': ('said (gap)', 'gap checkout-path; caught with --isolate'), 'git02': ('said (warning)', 'identity warning in all modes'),
 'job15': ('known #1192', 'home folder of the user, ADR 0087'), 'env03': ('new ms1', 'TERM'), 'env13': ('new ms1', 'both green, other value'),
 'env07': ('design (ADR 0083)', 'false alarm: the paths of this machine are not `/home/runner/work`'), 'env02': ('known #1141', 'both green, LANG'), 'env06': ('known #1299', 'lci ran as root'),
 'env14': ('environment', 'LOGNAME is not set in this container'), 'shl46': ('environment', 'NODE_OPTIONS of this container; the class is #1098'),
 'per01': ('environment', 'the proxy of this machine gives git a login; not judged'), 'per09': ('new ms2', 'shown with a dummy credential helper'),
 'ctr09': ('known #1001', 'both fail, lci earlier (`--entrypoint ""`)'), 'ctr11': ('known #999', 'both fail, in another step'), 'ctr12': ('known #1299', 'lci ran as root'),
 'exq13': (TREE, 'both green, other value'), 'art02': ('caught', 'both fail; default mode lists other files (shared work tree)'), 
 'st04': ('known #1098', 'exported variable; see #1137'), 'st07': ('known #976', 'comment ms_c976.md'), 'st11': ('known #1229', 'hidden change copied; see #736'), 'st27': ('known #1229', 'see #736'),
 'st12': ('design (ADR 0002)', 'tools of the host'), 'st13': ('design (ADR 0087)', 'real home'), 'st14': ('known #1141', 'time zone'), 'st15': ('new ms2', ''), 'st18': ('known #1079', ''),
 'st19': ('known #1229', 'README: uncommitted files are tested'), 'st20': ('known #1229', 'as st19'), 'st22': ('known #1097', ''), 'st28': ('new ms3', ''), 'st29': ('new ms3', 'caught with --hosted'),
 'st30': ('known #1192', 'user site of Python'), 'st31': ('known #1098', ''), 'st32': ('known #1233', 'see #1060'), 'st34': ('said (warning)', 'identity warning'),
 'st05': ('new ms6', TREE), 'st25': ('new ms6', TREE), 'st23': ('new ms5', TREE), 'st24': ('new ms5', TREE), 'st35': ('new ms5', TREE), 'st36': ('new ms5', TREE),
 'st08': ('new ms7', TREE), 'st09': ('new ms7', TREE),
}
inv = {m: json.load(open(R + f'inv-{m}.json')) for m in M}; GI = json.load(open(O + 'ms-cat-inv/gh_all.json'))
cmpd = {}
for f in ('main', 'state', 'ctr'): cmpd.update(json.load(open(R + f'cmp-ms-cat-{f}.json')))
GH = json.load(open(O + 'ms-cat-gh/gh.json'))
def one(cs):  # conclusion of an entry with one or more jobs
    cs = list(cs)
    return 'failure' if any(c not in ('success', 'skipped') for c in cs) else 'success' if 'success' in cs else 'skipped' if cs else '-'
def invstate(l):
    e = l['err']
    if e and e['code'].startswith('config'): return 'refused' if 'no workflow files' not in e['message'] else 'no run'
    if l['exit'] == 0: return 'success' if any(v[0] == 'success' for v in l['jobs'].values()) else 'no run'
    return 'refused' if not l['jobs'] else 'failure'
rows = []
for e in ENT:
    i, fx = e['id'], e['fixture']; note = ''; msg = ''
    if fx == 'ms-cat-inv':
        g = GI.get(i + e.get('ext', '.yml')); gh = 'no run' if not g else 'refused' if not g['jobs'] else one(v if isinstance(v, str) else v[0] if isinstance(v, list) else v.get('conclusion') for v in g['jobs'].values()) if isinstance(g['jobs'], dict) else g['c']
        l = [invstate(inv[m][i]) for m in M]; url = (g or {}).get('url', ''); same = all(x == gh for x in l)
        w = inv['default'][i].get('warnings') or []; msg = 'warning' if w else ''
    elif fx == 'ms-cat-gh':
        k = [v for a, v in GH['jobs'].items() if re.search(r'/' + i + r'(?![0-9])', a)]; gh = one(v['conclusion'] for v in k); url = k[0]['url'] if k else ''; l = ['not run'] * 3; same = True
    else:
        c = cmpd[i]; gh = one(v[0] for v in c['gh'].values()); url = (c['url'] or [''])[0]
        l = [one(v for k, v in c[m]['c'].items()) for m in M]; same = all(x == gh for x in l)
        if i in ('exq06', 'rcp04', 'per10', 'job12', 'job13', 'job19'): l = [gh] * 3; same = True   # only the caller row or a job without legs differs
        msg = 'message' if c['default']['msgs'] else ''
    bad = gh in ('failure', 'refused', 'no run', 'skipped')
    if fx == 'ms-cat-gh': v = 'GitHub only'
    elif i in MAN: v, note = MAN[i]
    elif same: v = 'caught' if gh in ('failure', 'refused') else 'same, not started' if gh in ('no run', 'skipped') else 'same, green'
    elif bad and l[0] == 'success' and l[1] == l[2] != 'success': v = TREE
    else: v = 'OPEN'
    rows.append(dict(id=i, group=e['group'], text=e['text'], gh=gh, lci=l, message=msg, verdict=v, note=note, url=url))
    e['github'], e['lci'], e['verdict'], e['note'], e['run'] = gh, dict(zip(M, l)), v, note, url
json.dump(C, open(F + 'ms_catalogue.json', 'w'), indent=1, ensure_ascii=False)
print('OPEN', [(r['id'], r['gh'], r['lci']) for r in rows if r['verdict'] == 'OPEN'])
def cls(r):
    v = r['verdict']
    if v == 'caught': return 'caught'
    if v.startswith('same'): return 'same'
    if v.startswith('GitHub'): return 'GitHub only'
    if v.startswith('said'): return 'said'
    if v.startswith('new'): return 'new'
    if v.startswith('known'): return 'known'
    if v.startswith('design'): return 'design'
    return v
COL = ['caught', 'same', 'said', 'design', 'known', 'new', 'environment', 'GitHub only']
gs = collections.OrderedDict()
for r in rows: gs.setdefault(r['group'], collections.Counter())[cls(r)] += 1
t = '| Group | Entries | ' + ' | '.join(COL) + ' |\n|---' * 1 + '|---' * (len(COL) + 1) + '|\n'
for g, c in gs.items(): t += f'| {g} | {sum(c.values())} | ' + ' | '.join(str(c[x] or '') for x in COL) + ' |\n'
tot = sum(gs.values(), collections.Counter()); t += f'| **all** | {sum(tot.values())} | ' + ' | '.join(str(tot[x]) for x in COL) + ' |\n'
fail = [r for r in rows if r['gh'] in ('failure', 'refused') and r['lci'][0] != 'not run']
def red(r, k): return r['lci'][k] in ('failure', 'refused')
m = '| Mode | Red or refused in lci too | Green in lci |\n|---|---|---|\n' + ''.join(f'| {n} | {sum(red(r, k) for r in fail)} | {sum(not red(r, k) for r in fail)} |\n' for k, n in enumerate(M))
b = '| Id | Mistake | GitHub | default | --isolate | --hosted | Verdict |\n|---|---|---|---|---|---|---|\n'
esc = lambda s: s.replace('|', '\\|')
last = ''
for r in rows:
    if r['group'] != last: last = r['group']; b += f'| | **{last}** | | | | | |\n'
    b += f"| {r['id']} | {esc(r['text'])} | {'[' + r['gh'] + '](' + r['url'] + ')' if r['url'] else r['gh']} | " + ' | '.join(r['lci']) + f" | {esc(r['verdict'])}{'; ' + esc(r['note']) if r['note'] else ''} |\n"
json.dump({'counts': t, 'modes': m, 'table': b, 'fail': len(fail)}, open(R + 'report.json', 'w'))
print(t); print(len(fail)); print(m); print(b[:1500])

I = json.load(open(F + 'issues-ms.json'))
head = open(F + 'ms_gen/ms_head.md').read()
iss = '| Key | Fixture | Title |\n|---|---|---|\n' + ''.join(f"| {i['key']} | `{i['fx']}` | {esc(i['title'])} |\n" for i in I)
open(F + 'ms.md', 'w').write(head.replace('@ISSUES@', iss).replace('@COUNTS@', t).replace('@MODES@', m).replace('@N@', str(len(fail))).replace('@TABLE@', b))
