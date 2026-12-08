"""Generate fixtures/yz-srv2: shape letters of github.* fields per read location.

Letter per field: N = toJSON is null, E = '', S = set (non-empty).
"""
import os

FIELDS = ['job', 'workspace', 'action', 'action_path', 'action_ref', 'action_repository', 'event_path', 'env',
          'path', 'output', 'state', 'step_summary', 'run_attempt', 'run_id', 'run_number', 'ref', 'sha',
          'workflow_ref', 'workflow_sha', 'job_workflow_sha', 'server_url', 'api_url', 'graphql_url', 'event_name',
          'ref_name', 'ref_type', 'ref_protected', 'repository', 'repository_owner', 'head_ref', 'base_ref',
          'retention_days', 'secret_source', 'workflow', 'repositoryUrl', 'token']


def shape():
    parts = []
    for f in FIELDS:
        parts.append("${{ (toJSON(github.%s) == 'null' && 'N') || (github.%s == '' && 'E') || 'S' }}" % (f, f))
    return ''.join(parts)


S = shape()
ROOT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'fixtures', 'yz-srv2')
os.makedirs(os.path.join(ROOT, '.github', 'workflows'), exist_ok=True)
y = f"""name: yz-srv2
on: push
defaults:
  run:
    shell: bash
jobs:
  sn:
    strategy:
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{{{ matrix.os }}}}
    name: sn-${{{{ matrix.os }}}}-{S}
    env:
      JENV: {S}
    outputs:
      o: {S}
    steps:
      - name: st-{S}
        env:
          SENV: {S}
        run: |
          echo "DIFF::senv_${{{{ runner.os }}}}=$SENV"
          echo "DIFF::jenv_${{{{ runner.os }}}}=$JENV"
          echo "DIFF::run_${{{{ runner.os }}}}={S}"
  mx:
    strategy:
      matrix:
        v: ["{S}"]
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::mx=${{{{ matrix.v }}}}"
  rd:
    needs: sn
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::outs=${{{{ needs.sn.outputs.o }}}}"
"""
open(os.path.join(ROOT, '.github', 'workflows', 'srv2.yml'), 'w', newline='\n').write(y)
open(os.path.join(ROOT, 'difftest.json'), 'w', newline='\n').write('{"lci_args": ["--parallel", "1"]}\n')
print('fields:', ' '.join(FIELDS))
