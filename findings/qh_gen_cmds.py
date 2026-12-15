"""Generate fixtures/qh-cmds: workflow commands on stdout, parsing corners."""
import os, sys, json

root = sys.argv[1]  # fixture dir
CAN0 = b'::set-output name=zz0::1\n'
CAN9 = b'::set-output name=zz9::1\n'

cases = {
    # legacy ##[ form: escapes (%AZP25 is the runner's legacy % escape)
    'L1': b'##[set-output name=a]x%25y\n',
    'L2': b'##[set-output name=a]x%AZP25y\n',
    'L3': b'##[set-output name=a]x%AZP250Ay\n',
    'L4': b'##[set-output name=a%25b]v1\n##[set-output name=c%AZP25d]v2\n',
    'L5': b'##[set-output name=a]x%0Ay%0Dz%3Bw%5Dv%2Cu%3At\n',
    'L6': b'##[set-output name=a%3Bb]v\n##[set-output name=c%5Dd]v2\n',
    'L7': b'##[set-output name=a]x%aZp25y\n',
    'L8': b'##[set-output name=a]%AZP%25%AZP25\n',
    'L9': b'::set-output name=a::x%AZP25y\n',
    'LA': b'##[save-state name=a]x%AZP25y\n##[set-output name=b]ok\n',
    # legacy masks
    'LM1': b'##[add-mask]qhsecA%AZP25ret\nDIFF::LM1a=qhsecA%ret\nDIFF::LM1b=qhsecA%AZP25ret\nDIFF::LM1c=qhsecA%25ret\n',
    'LM2': b'##[add-mask]qhsecB%25ret\nDIFF::LM2a=qhsecB%ret\nDIFF::LM2b=qhsecB%25ret\n',
    'LM3': b'##[add-mask]qhsecC%0Aqh2ndC\nDIFF::LM3a=qhsecC\nDIFF::LM3b=qh2ndC\n',
    # legacy stop-commands
    'LS1': b'##[stop-commands]qhtokLS1\n::set-output name=a::1\n::qhtokLS1::\n::set-output name=b::2\n',
    'LS2': b'##[stop-commands]qhtk%AZP25zz\n::set-output name=a::1\n::qhtk%zz::\n::set-output name=b::2\n::qhtk%AZP25zz::\n::set-output name=c::3\n',
    'LS3': b'::stop-commands::qhtokLS3\n::set-output name=a::1\n##[qhtokLS3]\n::set-output name=b::2\n::qhtokLS3::\n::set-output name=c::3\n',
    # legacy echo
    'LE1': b'##[echo]bogus\n',
    'LE2': b'##[echo]on\n',
    # add-mask with a lone CR and other line ends
    'MC1': b'::add-mask::qhcrA1%0DqhcrB2\nDIFF::MC1a=qhcrA1\nDIFF::MC1b=qhcrB2\n',
    'MC2': b'::add-mask::qhcrC3%0D%0D%0AqhcrD4\nDIFF::MC2a=qhcrC3\nDIFF::MC2b=qhcrD4\n',
    'MC3': b'::add-mask::qhnlE5%0A%0DqhnlF6\nDIFF::MC3a=qhnlE5\nDIFF::MC3b=qhnlF6\n',
    'MC4': b'::add-mask::%0AqhnlG7%0A\nDIFF::MC4a=qhnlG7\n',
    'MC5': b'::add-mask::qhvtH8\x0bqhvtI9\nDIFF::MC5a=qhvtH8\nDIFF::MC5b=qhvtI9\n',
    'MC6': b'::add-mask::qhffJ1\x0cqhffK2\nDIFF::MC6a=qhffJ1\nDIFF::MC6b=qhffK2\n',
    'MC7': b'::add-mask::qhlsL3\xe2\x80\xa8qhlsM4\nDIFF::MC7a=qhlsL3\nDIFF::MC7b=qhlsM4\n',
    'MC8': b'::add-mask::qhnelN5\xc2\x85qhnelO6\nDIFF::MC8a=qhnelN5\nDIFF::MC8b=qhnelO6\n',
    # echo values
    'E1': b'::echo::ON\n',
    'E2': b'::echo:: on \n',
    'E3': '::echo::ｏｎ\n'.encode('utf-8'),
    'E4': b'::echo::on%0A\n',
    'E5': b'::echo::of\n',
    'E6': b'::echo::off%0D\n',
    'E7': b'::echo::o%6E\n',
    # NUL bytes
    'N1': b'::set-output name=a::x\x00y\n',
    'N2': b'::set-output name=a\x00b::v\n',
    'N3': b'::add-mask::qhnulH8\x00\nDIFF::N3a=qhnulH8\n',
    'N4': b'\x00::set-output name=a::v\n',
    'N5': b'::set-output\x00name=a::v\n',
}

def step(cid, data):
    body = CAN0 + data + CAN9
    return (f"      - id: {cid}\n"
            f"        continue-on-error: true\n"
            f"        shell: python\n"
            f"        run: |\n"
            f"          import sys\n"
            f"          sys.stdout.buffer.write({body!r})\n"
            f"          sys.stdout.buffer.flush()\n")

ids = list(cases)
wf = ["name: cmds\non: push\njobs:\n  py:\n    strategy:\n      fail-fast: false\n      matrix:\n        os: [ubuntu-latest, windows-latest]\n    runs-on: ${{ matrix.os }}\n    steps:\n      - uses: actions/checkout@v4\n"]
for cid in ids:
    wf.append(step(cid, cases[cid]))

# pwsh and cmd streams (Windows legs only: WSL has no pwsh)
wf.append("""      - id: P1
        if: runner.os == 'Windows'
        continue-on-error: true
        shell: pwsh
        run: |
          Write-Host "::set-output name=h::host"
          Write-Output "::set-output name=o::out"
          [Console]::Error.WriteLine("::set-output name=e::err")
          Write-Information "::set-output name=i::info" -InformationAction Continue
          Write-Verbose "::set-output name=v::verb" -Verbose
          Write-Warning "::set-output name=w::warn"
          Write-Host -NoNewline "::set-output name=n::"; Write-Host "joined"
          $Host.UI.WriteErrorLine("::set-output name=u::uierr")
          Write-Error "::set-output name=x::werr" -ErrorAction Continue
          "::set-output name=p::pipe" | Out-Host
          [Console]::Out.Write("::set-output name=c::cr`r::set-output name=d::afterCR`n")
          Write-Host "::add-mask::qhpwshP9"
          Write-Output "DIFF::P1m=qhpwshP9"
          $global:LASTEXITCODE = 0
      - id: P2
        if: runner.os == 'Windows'
        continue-on-error: true
        shell: powershell
        run: |
          Write-Host "::set-output name=h::host"
          Write-Output "::set-output name=o::out"
          [Console]::Error.WriteLine("::set-output name=e::err")
          Write-Verbose "::set-output name=v::verb" -Verbose
          Write-Warning "::set-output name=w::warn"
          $Host.UI.WriteErrorLine("::set-output name=u::uierr")
      - id: C1
        if: runner.os == 'Windows'
        continue-on-error: true
        shell: cmd
        run: |
          echo ::set-output name=a::c1
          echo ::set-output name=b::c2 1>&2
          echo ::set-output name=c::c3& echo ::set-output name=d::c4
          echo ::add-mask::qhcmdQ1
          echo DIFF::C1m=qhcmdQ1
""")
ids += ['P1', 'P2', 'C1']

# composite: command state across inner steps
wf.append("""      - id: K1
        continue-on-error: true
        uses: ./.github/actions/qhstop
      - id: K2
        continue-on-error: true
        uses: ./.github/actions/qhunreg
      - id: K3
        continue-on-error: true
        shell: python
        run: |
          import sys
          sys.stdout.buffer.write(b'::set-output name=zz0::1\\n::set-output name=a::after\\n::warning::qh-k3-warn\\n::set-output name=zz9::1\\n')
""")
ids += ['K1', 'K2', 'K3']

env = []
for cid in ids:
    env.append(f"          O_{cid}: ${{{{ toJSON(steps.{cid}.outputs) }}}}\n")
    env.append(f"          C_{cid}: ${{{{ steps.{cid}.outcome }}}}\n")
wf.append("      - name: report\n        if: always()\n        shell: python\n        env:\n" + ''.join(env) +
          "        run: |\n"
          "          import os, json\n"
          f"          for i in {ids!r}:\n"
          "              o = json.loads(os.environ.get('O_' + i) or 'null')\n"
          "              print('DIFF::%s=%s|%s' % (i, os.environ.get('C_' + i), json.dumps(o, sort_keys=True)))\n")

os.makedirs(os.path.join(root, '.github', 'workflows'), exist_ok=True)
open(os.path.join(root, '.github', 'workflows', 'cmds.yml'), 'w', newline='\n').write(''.join(wf))

acts = {
    'qhstop': """name: qhstop
description: stop-commands state across composite inner steps
outputs:
  a: {value: '${{ steps.i1.outputs.a }}'}
  b: {value: '${{ steps.i2.outputs.b }}'}
  c: {value: '${{ steps.i3.outputs.c }}'}
runs:
  using: composite
  steps:
    - id: i1
      shell: python
      run: |
        import sys
        sys.stdout.buffer.write(b'::stop-commands::qhcomptok1\\n::set-output name=a::1\\n')
    - id: i2
      shell: python
      run: |
        import sys
        sys.stdout.buffer.write(b'::set-output name=b::2\\n')
    - id: i3
      shell: python
      run: |
        import sys
        sys.stdout.buffer.write(b'::echo::on\\n::set-output name=c::3\\n')
""",
    'qhunreg': """name: qhunreg
description: a stop token that is a command name, across composite inner steps
outputs:
  a: {value: '${{ steps.i1.outputs.a }}'}
  b: {value: '${{ steps.i2.outputs.b }}'}
runs:
  using: composite
  steps:
    - id: i1
      shell: python
      env:
        ACTIONS_ALLOW_UNSECURE_STOPCOMMAND_TOKENS: 'true'
      run: |
        import sys
        sys.stdout.buffer.write(b'::stop-commands::set-output\\n::set-output::\\n::set-output name=a::1\\n')
    - id: i2
      shell: python
      run: |
        import sys
        sys.stdout.buffer.write(b'::set-output name=b::2\\n')
""",
}
for name, text in acts.items():
    d = os.path.join(root, '.github', 'actions', name)
    os.makedirs(d, exist_ok=True)
    open(os.path.join(d, 'action.yml'), 'w', newline='\n').write(text)
open(os.path.join(root, 'README.md'), 'w', newline='\n').write('qh-cmds: workflow command parsing corners.\n')
json.dump({"lci_args": ["--parallel", "1"]}, open(os.path.join(root, 'difftest.json'), 'w'))
print(len(ids), 'cases')
