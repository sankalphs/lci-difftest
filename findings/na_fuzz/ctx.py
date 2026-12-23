"""One context, written for lci's expr.Context (ctx_lci.json) and for the oracle (ctx_js.json). wf.py builds a workflow with the same values."""
import json, sys, os
ENV = [('E_S', 'abc'), ('E_N', '5'), ('E_F', '1.50'), ('E_T', 'true'), ('E_EMPTY', ''), ('E_SP', ' 7 '), ('E_HEX', '0x1F'), ('E_DATE', '2024-01-02'),
       ('E_U', 'Straße'), ('e_low', 'Low'), ('E_J', '{"b":[1,{"B":"x"}],"A b":null,"a":{"k":"v","K2":[true,"T"]}}'), ('E_L', '[3,"1",null,{"k":"v"},[1,2]]'), ('E_Q', "it's {0} {{x}}")]
OUT = [('json', '{"z":1,"os":["linux","WIN"],"n":{"deep":[{"id":1,"name":"One"},{"id":2,"Name":"two"},{"id":"3"}]}}'), ('a-b', 'dash'), ('A_B', 'us'), ('n', '3'), ('empty', ''), ('ver', '1.10')]
ST = [('a.b', 'dot'), ('x y', 'sp'), ('n', '3'), ('J', '[1,2,{"k":"K"}]'), ('true', 'tr'), ('1', 'one'), ('UP', 'Up')]
MX = [('s', 'abc'), ('n', 5), ('f', 1.5), ('t', True), ('nul', None), ('o', {'a': 1, 'B': {'c': [1, 2, 3]}, 'x-y': 'z'}), ('l', [1, '2', {'k': 'v'}, None, [3, 4]]), ('ver', '1.10'), ('e', ''), ('fl', False), ('z', 0)]
INP = [('is', 'In'), ('ib', True), ('n', 3.5), ('off', False), ('blank', '')]
EV = {'deleted': False, 'repository': {'name': 'lci-difftest', 'private': False, 'topics': [], 'fork': False}, 'ref': 'refs/heads/fx/na-x', 'base_ref': None}
GH = [('event_name', 'push'), ('ref_type', 'branch'), ('repository', 'sankalphs/lci-difftest'), ('repository_owner', 'sankalphs'), ('head_ref', ''), ('base_ref', '')]
if os.environ.get('NASORT', '1') == '1':  # sorted keys: lci sorts context objects (ADR 0117)
    so = lambda v: {k: so(v[k]) for k in sorted(v)} if isinstance(v, dict) else [so(x) for x in v] if isinstance(v, list) else v
    ENV, OUT, ST, MX, INP = (list(so(dict(x)).items()) for x in (ENV, OUT, ST, MX, INP)); EV = so(EV)
def main(d):
    needs = {'sk': {'outputs': {}, 'result': 'skipped'}, 'src': {'outputs': dict(OUT), 'result': 'success'}}
    steps = {'f': {'outputs': {}, 'conclusion': 'success', 'outcome': 'failure'}, 'st': {'outputs': dict(ST), 'conclusion': 'success', 'outcome': 'success'}, 'zz-3': {'outputs': {}, 'conclusion': 'skipped', 'outcome': 'skipped'}}
    strat = {'fail-fast': True, 'job-index': 0, 'job-total': 1, 'max-parallel': 1}
    js = {'github': {**dict(GH), 'event': EV}, 'env': dict(ENV), 'vars': {}, 'inputs': dict(INP), 'matrix': dict(MX), 'needs': needs, 'steps': steps, 'strategy': strat, 'job': {'status': 'success', 'workflow_file_path': '', 'workflow_ref': '', 'workflow_repository': '', 'workflow_sha': ''}, 'runner': {'os': 'Linux', 'arch': 'X64'}}
    json.dump(js, open(d + '/ctx_js.json', 'w'))
    json.dump({'Github': {'EventName': 'push', 'RefType': 'branch', 'Repository': 'sankalphs/lci-difftest', 'RepositoryOwner': 'sankalphs', 'Event': EV},
               'Env': dict(ENV), 'EnvOrder': [k for k, _ in ENV], 'Vars': {}, 'Inputs': dict(INP), 'InputsOrder': [k for k, _ in INP], 'Matrix': dict(MX), 'MatrixOrder': [k for k, _ in MX],
               'Strategy': strat, 'Runner': js['runner'], 'WorkingDir': d + '/ws',
               'Needs': {k: {'Result': v['result'], 'Outputs': v['outputs'], 'Order': i} for i, (k, v) in enumerate(needs.items())},
               'Steps': {k: {'Outcome': v['outcome'], 'Conclusion': v['conclusion'], 'Outputs': v['outputs'], 'Order': i, 'OutputOrder': list(v['outputs'])} for i, (k, v) in enumerate(steps.items())}}, open(d + '/ctx_lci.json', 'w'))
    os.makedirs(d + '/ws', exist_ok=True); open(d + '/ws/h.txt', 'w').write('na\n')
if __name__ == '__main__': main(sys.argv[1])
