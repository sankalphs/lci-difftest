"""Generate fixtures/wn-state/.github/workflows/wn-state.yml."""
import os, sys

ROOT = sys.argv[1]
ACT = 'sankalphs/lci-difftest/.github/actions/st@fx/wn-state'
COMP = 'sankalphs/lci-difftest/.github/actions/comp@fx/wn-state'
MAT = """    strategy: {fail-fast: false, matrix: {os: [ubuntu-latest, windows-latest]}}
    runs-on: ${{ matrix.os }}
"""
MAIN_CASES = ['ok', 'emptyname', 'eqonly', 'noeq', 'unclosed', 'emptydelim', 'emptynamehd', 'crlf', 'bom',
              'nonl', 'hdnonl', 'big', 'spacey', 'lonecr', 'hdeqname']

y = ['name: wn-state', 'on: push', 'jobs:']

# Main-phase GITHUB_STATE cases from a repository node action.
y.append('  smain:')
y.append(MAT.rstrip('\n'))
y.append('    steps:')
for c in MAIN_CASES:
    y.append(f"      - {{id: {c}, continue-on-error: true, uses: {ACT}, with: {{case: {c}}}}}")
y.append('      - if: always()\n        shell: bash\n        run: |')
for c in MAIN_CASES:
    y.append(f'          echo "DIFF::o_{c}=${{{{ steps.{c}.outcome }}}}"')

# NUL in a state value (own job).
y.append('  snul:')
y.append(MAT.rstrip('\n'))
y.append('    steps:')
y.append(f"      - {{id: nul, continue-on-error: true, uses: {ACT}, with: {{case: nul}}}}")
y.append('      - if: always()\n        shell: bash\n        run: echo "DIFF::o_nul=${{ steps.nul.outcome }}"')

# GITHUB_STATE from run steps.
RUN = [('r_emptyname', 'GITHUB_STATE', r'before=1\n=x\nafter=2\n'),
       ('r_eqonly', 'GITHUB_STATE', r'=\n'),
       ('r_noeq', 'GITHUB_STATE', r'garbage\n'),
       ('r_unclosed', 'GITHUB_STATE', r'h<<EOF\nv\n'),
       ('r_env_emptyname', 'GITHUB_ENV', r'WN_R1=1\n=x\nWN_R2=2\n'),
       ('r_out_emptyname', 'GITHUB_OUTPUT', r'before=1\n=x\nafter=2\n')]
y.append('  srun:')
y.append(MAT.rstrip('\n'))
y.append('    steps:')
for i, f, txt in RUN:
    y.append(f"      - id: {i}\n        continue-on-error: true\n        shell: bash\n"
             f"        run: printf '{txt}' >> \"${f}\"")
y.append('      - if: always()\n        shell: bash\n        run: |')
for i, _, _ in RUN:
    y.append(f'          echo "DIFF::o_{i}=${{{{ steps.{i}.outcome }}}}"')
y.append('          echo "DIFF::r_out_before=${{ steps.r_out_emptyname.outputs.before }}"')
y.append('          echo "DIFF::r_out_after=${{ steps.r_out_emptyname.outputs.after }}"')
y.append('          echo "DIFF::r_env=${WN_R1-unset}_${WN_R2-unset}"')

# Composite inner steps that write bad content.
COMPC = [('c_state_emptyname', r'before=1\n=x\nafter=2\n', 'GITHUB_STATE', 'ok'),
         ('c_state_noeq', r'garbage\n', 'GITHUB_STATE', 'ok'),
         ('c_env_noeq', r'WN_C1=1\ngarbage\n', 'GITHUB_ENV', 'ok'),
         ('c_node_emptyname', r'x=1\n', 'GITHUB_STATE', 'emptyname'),
         ('c_node_noeq', r'x=1\n', 'GITHUB_STATE', 'noeq')]
y.append('  scomp:')
y.append(MAT.rstrip('\n'))
y.append('    steps:')
for i, content, f, case in COMPC:
    y.append(f"      - id: {i}\n        continue-on-error: true\n        uses: {COMP}\n"
             f"        with: {{content: '{content}', file: {f}, case: {case}, tag: {i}}}")
y.append('      - if: always()\n        shell: bash\n        run: |')
for i, _, _, _ in COMPC:
    y.append(f'          echo "DIFF::o_{i}=${{{{ steps.{i}.outcome }}}}"')
y.append('          echo "DIFF::c_env=${WN_C1-unset}"')

# Pre/post phases: one case per job (a failed pre/post decides the job result).
PHASE = [('p_post_state_emptyname', 'post', 'state', 'emptyname'),
         ('p_post_state_noeq', 'post', 'state', 'noeq'),
         ('p_post_env_emptyname', 'post', 'env', 'emptyname'),
         ('p_post_env_noeq', 'post', 'env', 'noeq'),
         ('p_post_env_ok', 'post', 'env', 'ok'),
         ('p_pre_state_emptyname', 'pre', 'state', 'emptyname'),
         ('p_pre_state_noeq', 'pre', 'state', 'noeq'),
         ('p_pre_env_noeq', 'pre', 'env', 'noeq'),
         ('p_pre_env_emptyname', 'pre', 'env', 'emptyname'),
         ('p_pre_out_ok', 'pre', 'output', 'ok')]
for j, where, f, case in PHASE:
    y.append(f'  {j}:')
    y.append(MAT.rstrip('\n'))
    y.append('    steps:')
    # The reader's post runs last (posts run in reverse order).
    y.append(f"      - {{uses: {ACT}, with: {{case: read, tag: {j}_rd}}}}")
    y.append(f"      - {{id: w, uses: {ACT}, with: {{case: {case}, where: {where}, file: {f}, tag: {j}}}}}")
    y.append('      - if: always()\n        shell: bash\n        run: |')
    y.append(f'          echo "DIFF::{j}_w_outcome=${{{{ steps.w.outcome }}}}"')
    y.append(f'          echo "DIFF::{j}_w_out=${{{{ steps.w.outputs.a }}}}_${{{{ steps.w.outputs.h }}}}"'.replace('\n', ''))
    y.append(f'          echo "DIFF::{j}_env=${{WN_before-unset}}_${{WN_after-unset}}_${{WN_a-unset}}"')

os.makedirs(os.path.join(ROOT, '.github', 'workflows'), exist_ok=True)
with open(os.path.join(ROOT, '.github', 'workflows', 'wn-state.yml'), 'w', newline='\n') as fh:
    fh.write('\n'.join(y) + '\n')
print(len(y), 'lines')
