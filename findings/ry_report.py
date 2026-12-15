#!/usr/bin/env python3
"""Print the RY fixture table (markdown) from findings/ry_progress.json."""
import json, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VERDICT = {
    'sp-min-envdeploy': 'MATCH -> DIFF: open #680 (known main-only regression, 45e5a186)',
    'sp-env': 'e01 = #680; e04/e05 now fail as GitHub (#629 fix)',
    'sq-refs2': 'MATCH -> DIFF: repo drift (tags fxtag-sq-* deleted)',
    'sq-min-markref': 'repo drift (tag fxtag-sq-lw deleted); not checkable',
    'rr-hatch': 'first run: hatch download timeout (network); rerun MATCH',
    'rd-r-tc-min-hashsp': 'fixed: #622 (closed)',
    'st-r-th-min-flock': 'fixed: #632 (closed)',
    'st-r-th-min-held': 'fixed: #632 (closed)',
    'st-r-th-fc1': 'fixed: #632 (closed)',
    'rn-str2': 'fixed: #204 (closed, 1078238b)',
    'rf-jobs': '`rt_ab` gone: #642 (closed); `tmp_ab` design',
    'sm-probe1': '`rt_mode` gone: #624 (closed); rest random paths',
    'sb-min-rxover': 'fixed: #650 (closed)',
    'sd-min-nodever': 'fixed: #644 (closed)',
    'sd-min-nodein': 'windows fixed: #644; linux: WSL has no node (env)',
    'sd-min-nodefile': '#645 partly: parser fixed; outcomes differ by ADR 0041 gap; WSL no node',
    'sd-min-goarch': '#649 fixed (version gap gone); linux `nodearch`: WSL no node',
    'sd-min-pydef': '#646 fixed in effect; `pv` = newest cached 3.x (tool cache)',
    'sd-min-pyold': '#646 fixed in effect; `file310_pv` = newest cached 3.x (tool cache)',
    'sd-min-pytoml': 'fixed: #647 (closed)',
    'sg-min-selfref': 'shape change (linux only): comment candidate #702',
    'sl-min-cp': '`py_cp` matched this time; #670 (open) still in sl-min-cpstep',
    'sl-envpath': 'same + `cp4_cp` (#670, open); paths = layout',
    'sl-wrap': 'only improvements; random uuid marker',
    'ro-min-calledname': 'same as the 138b83f2 column of #775',
    'ss-min-mxbool2': 'job name end blank trimmed (#204 fix); rest same',
    'ss-min-mxhex2': 'job name end blank trimmed (#204 fix); rest same',
}


def cell(v, s):
    o = v['old'].get(s)
    if not o:
        return '-'
    ran = v.get('win_ok') if s == 'windows' else v.get('linux_ok')
    if ran is None:
        return f'{o} / not run' + (' (WSL tool)' if s == 'linux' and v.get('wsl_tool') else ' (no GitHub job)')
    return f'{o} / {v["new"].get(s, "NORUN")}'


def main():
    p = json.load(open(os.path.join(ROOT, 'findings', 'ry_progress.json'), encoding='utf-8'))
    print('| fixture | windows old / new | linux old / new | verdict |')
    print('|---|---|---|---|')
    for k in sorted(p):
        v = p[k]
        verdict = VERDICT.get(k)
        if not verdict:
            same = all(v['old'].get(s) == v['new'].get(s) for s in ('windows', 'linux')
                       if v['old'].get(s) and (v.get('win_ok') if s == 'windows' else v.get('linux_ok')) is not None)
            verdict = 'same as recorded' if same else 'see Notes'
        print(f'| {k} | {cell(v, "windows")} | {cell(v, "linux")} | {verdict} |')


if __name__ == '__main__':
    main()
