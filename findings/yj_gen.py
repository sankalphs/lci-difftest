"""YJ: secrets and log masking fixtures. Dummy values only.

python findings/yj_gen.py write          # write fixtures/yj-* (yj.env, .lci.yml)
python findings/yj_gen.py setsecrets     # gh secret set YJ_* on sankalphs/lci-difftest
python findings/yj_gen.py delsecrets     # delete them
python findings/yj_gen.py scan <dir>...  # grep dirs for raw values (and %q forms)
"""
import os
import subprocess
import sys

REPO = 'sankalphs/lci-difftest'
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

SECRETS = {
    'YJ_PLAIN': 'yj-plain-4471',
    'YJ_SPACE': 'yj space val 88',
    'YJ_QUOTE': 'yj"quo\'te-31',
    'YJ_DOLLAR': 'yj$HOME$1-dl',
    'YJ_BSL': 'yj\\back\\\\sl-9',
    'YJ_LAT': 'yj-p\u00e4ssw\u00f6rd-\u00f17',
    'YJ_CJK': 'yj-\u65e5\u672c-\u79d8\u5bc6',
    'YJ_MULTI': 'yj-ml-one\nyj-ml-two\nyj-ml-three',
    'YJ_JSON': '{"user":"yj-u","pass":"yj-json-pw-55"}',
    'YJ_SUB': 'plainsub7',
    'YJ_CRLF': 'yj-cr-one\r\nyj-cr-two',
    'YJ_PCT': 'yj%25pct%3Ax',
    'YJ_ESC': 'yj"esc\\q-22',
    'YJ_HPAT': 'yj"[!]\\pat',
    'YJ_FMT': 'yj"fmt\\{0',
    'YJ_PCT2': 'yj%pct-5',
    # short ones: only in fixture yj-short
    'YJ_S1': '~',
    'YJ_S2': 'Jw',
    'YJ_S3': 'Wyk',
}
SHORT = ('YJ_S1', 'YJ_S2', 'YJ_S3')


def dq(v):
    return '"' + v.replace('\\', '\\\\').replace('"', '\\"').replace('\n', '\\n').replace('\r', '\\r').replace('\t', '\\t') + '"'


def env_text(names):
    return '# Dummy test values only (same as the YJ_ repo secrets of sankalphs/lci-difftest).\n' + ''.join(
        f'{n}={dq(SECRETS[n])}\n' for n in names)


def w(path, text):
    path = os.path.join(ROOT, 'fixtures', path)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        f.write(text)


def lens_step(names):
    keys = ','.join(f"'{n}'" for n in names)
    return f"""      - name: lens
        shell: python
        run: |
          import hashlib, os
          for n in [{keys}]:
              v = os.environ.get(n, '').encode('utf-8')
              print('DIFF::len_' + n.lower() + '=' + str(len(v)) + ':' + hashlib.sha256(v).hexdigest()[:10].replace('a', 'g').replace('b', 'h').replace('c', 'i').replace('d', 'r').replace('e', 's').replace('f', 't'))
"""


def env_block(names, indent='      '):
    return ''.join(f'{indent}{n}: ${{{{ secrets.{n} }}}}\n' for n in names)


MAIN = [n for n in SECRETS if n not in SHORT and n != 'YJ_PCT2']


def write():
    lci_yml = 'secret_file: yj.env\n'
    # ---------------- yj-sec ----------------
    w('yj-sec/yj.env', env_text(MAIN))
    w('yj-sec/.lci.yml', lci_yml)
    w('yj-sec/.github/workflows/sec.yml', f"""name: sec
on: push
jobs:
  out:
    strategy:
      fail-fast: false
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{{{ matrix.os }}}}
    defaults:
      run:
        shell: bash
    env:
{env_block(MAIN)}    outputs:
      o_plain: ${{{{ steps.o.outputs.plain }}}}
      o_lat: ${{{{ steps.o.outputs.lat }}}}
      o_ml: ${{{{ steps.o.outputs.ml }}}}
      o_sppart: ${{{{ steps.o.outputs.sppart }}}}
    steps:
{lens_step(MAIN)}      - name: stdout
        run: |
          echo "DIFF::o_plain=[$YJ_PLAIN]"
          echo "DIFF::o_space=[$YJ_SPACE]"
          echo "DIFF::o_space_part=[${{YJ_SPACE% *}}]"
          echo "DIFF::o_quote=[$YJ_QUOTE]"
          echo "DIFF::o_dollar=[$YJ_DOLLAR]"
          echo "DIFF::o_bsl=[$YJ_BSL]"
          echo "DIFF::o_lat=[$YJ_LAT]"
          echo "DIFF::o_cjk=[$YJ_CJK]"
          printf 'DIFF::o_multi=[%s]\\n' "$YJ_MULTI"
          echo "DIFF::o_ml2=[$(printf %s "$YJ_MULTI" | sed -n 2p)]"
          echo "DIFF::o_json=[$YJ_JSON]"
          echo "DIFF::o_sub=[xx${{YJ_SUB}}yy]"
          echo "DIFF::o_cr1=[$(printf %s "$YJ_CRLF" | head -1 | tr -d '\\r')]"
          echo "DIFF::o_cr2=[$(printf %s "$YJ_CRLF" | tail -1)]"
          echo "DIFF::o_pct=[$YJ_PCT]"
          echo "DIFF::o_esc=[$YJ_ESC]"
          echo "DIFF::o_expr=[${{{{ secrets.YJ_PLAIN }}}}]"
      - name: stderr
        run: |
          echo "DIFF::e_plain=[$YJ_PLAIN]" >&2
          echo "DIFF::e_quote=[$YJ_QUOTE]" >&2
          echo "DIFF::e_lat=[$YJ_LAT]" >&2
          echo "DIFF::e_cjk=[$YJ_CJK]" >&2
          printf 'DIFF::e_multi=[%s]\\n' "$YJ_MULTI" >&2
      - name: annotations
        run: |
          echo "::error::ann-plain [$YJ_PLAIN]"
          echo "::warning::ann-quote [$YJ_QUOTE]"
          echo "::notice::ann-lat [$YJ_LAT] [$YJ_CJK]"
          echo "::notice::ann-pct [$YJ_PCT]"
          echo "::notice::ann-multi [${{YJ_MULTI//$'\\n'/%0A}}]"
          echo "::warning file=f-$YJ_PLAIN.txt,line=1::ann-file"
          echo "::notice title=t-$YJ_ESC::ann-title"
      - name: nm [${{{{ secrets.YJ_QUOTE }}}}] [${{{{ secrets.YJ_LAT }}}}] [${{{{ secrets.YJ_CJK }}}}] [${{{{ secrets.YJ_BSL }}}}]
        run: echo "DIFF::named=ok"
      - id: o
        name: outputs
        run: |
          {{
            echo "plain=$YJ_PLAIN"
            echo "lat=$YJ_LAT"
            echo "cjk=$YJ_CJK"
            echo "quote=$YJ_QUOTE"
            echo "mlpart=$(printf %s "$YJ_MULTI" | sed -n 2p)"
            echo "sppart=${{YJ_SPACE% *}}"
            echo "ml<<YJEOF"
            printf '%s\\n' "$YJ_MULTI"
            echo "YJEOF"
          }} >> "$GITHUB_OUTPUT"
      - name: read outputs
        env:
          A: ${{{{ steps.o.outputs.plain }}}}
          B: ${{{{ steps.o.outputs.lat }}}}
          C: ${{{{ steps.o.outputs.cjk }}}}
          D: ${{{{ steps.o.outputs.quote }}}}
          E: ${{{{ steps.o.outputs.mlpart }}}}
          F: ${{{{ steps.o.outputs.sppart }}}}
          G: ${{{{ steps.o.outputs.ml }}}}
        run: |
          echo "DIFF::so_plain=[$A]"
          echo "DIFF::so_lat=[$B]"
          echo "DIFF::so_cjk=[$C]"
          echo "DIFF::so_quote=[$D]"
          echo "DIFF::so_mlpart=[$E]"
          echo "DIFF::so_sppart=[$F]"
          echo "DIFF::so_ml_len=${{#G}}"
      - name: summary
        run: |
          {{
            echo "summary plain [$YJ_PLAIN]"
            echo "summary lat [$YJ_LAT] cjk [$YJ_CJK]"
            echo "summary quote [$YJ_QUOTE] bsl [$YJ_BSL]"
            printf 'summary multi [%s]\\n' "$YJ_MULTI"
            echo "summary part [${{YJ_SPACE% *}}]"
          }} >> "$GITHUB_STEP_SUMMARY"
      - name: child env
        run: |
          python -c "import os,sys; sys.stdout.buffer.write(('DIFF::c_lat=[' + os.environ['YJ_LAT'] + ']\\n').encode('utf-8'))"
          python -c "import os,sys; sys.stdout.buffer.write(('DIFF::c_cjk=[' + os.environ['YJ_CJK'] + ']\\n').encode('utf-8'))"
          python -c "import os,sys; sys.stdout.buffer.write(('DIFF::c_quote=[' + os.environ['YJ_QUOTE'] + ']\\n').encode('utf-8'))"
          env | grep -c '^YJ_' | sed 's/^/DIFF::c_env_count=/'
          env | grep '^YJ_PLAIN=' | sed 's/^/DIFF::c_env_line=/'
  need:
    needs: out
    runs-on: ubuntu-latest
    steps:
      - run: |
          echo "DIFF::jo_plain_len=$(printf %s '${{{{ needs.out.outputs.o_plain }}}}' | wc -c)"
          echo "DIFF::jo_lat_len=$(printf %s '${{{{ needs.out.outputs.o_lat }}}}' | wc -c)"
          echo "DIFF::jo_ml_len=$(printf %s '${{{{ needs.out.outputs.o_ml }}}}' | wc -c)"
          echo "DIFF::jo_sppart=[${{{{ needs.out.outputs.o_sppart }}}}]"
  win:
    strategy:
      fail-fast: false
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{{{ matrix.os }}}}
    env:
      P: ${{{{ secrets.YJ_PLAIN }}}}
      LAT: ${{{{ secrets.YJ_LAT }}}}
      CJK: ${{{{ secrets.YJ_CJK }}}}
    steps:
      - name: pwsh
        shell: pwsh
        run: |
          Write-Output "DIFF::pw_plain=[$env:P]"
          Write-Output "DIFF::pw_lat=[$env:LAT]"
          Write-Output "DIFF::pw_cjk=[$env:CJK]"
          [Console]::Error.WriteLine("DIFF::pwe_lat=[$env:LAT]")
      - name: cmd
        if: runner.os == 'Windows'
        shell: cmd
        run: |
          echo DIFF::cmd_plain=[%P%]
          echo DIFF::cmd_lat=[%LAT%]
          echo DIFF::cmd_cjk=[%CJK%]
      - name: python default encoding lat
        continue-on-error: true
        shell: python
        run: |
          import os
          print("DIFF::pyd_lat=[" + os.environ["LAT"] + "]")
      - name: python default encoding cjk
        continue-on-error: true
        shell: python
        run: |
          import os
          print("DIFF::pyd_cjk=[" + os.environ["CJK"] + "]")
      - name: bash
        shell: bash
        run: echo "DIFF::bash_lat=[$LAT]"
      - name: pwsh child
        shell: pwsh
        run: |
          python -c "import os; print('DIFF::pwc_lat=[' + os.environ['LAT'] + ']')"
""")
    # errors: one job per case, ubuntu only
    cases = {
        'timeout': ('      - timeout-minutes: ${{ secrets.YJ_ESC }}\n        continue-on-error: true\n'
                    '        run: echo "DIFF::e_timeout_ran=1"\n'),
        'coe': '      - continue-on-error: ${{ secrets.YJ_ESC }}\n        run: echo "DIFF::e_coe_ran=1"\n',
        'hash': ('      - continue-on-error: true\n        run: echo "DIFF::e_hash=[${{ hashFiles(secrets.YJ_HPAT) }}]"\n'),
        'envfile': ('      - continue-on-error: true\n        env:\n          V: ${{ secrets.YJ_ESC }}\n'
                    '        run: printf \'%s\\n\' "$V" >> "$GITHUB_ENV"\n'),
        'delim': ('      - continue-on-error: true\n        env:\n          V: ${{ secrets.YJ_ESC }}\n'
                  '        run: printf \'k<<%s\\nv\\n\' "$V" >> "$GITHUB_OUTPUT"\n'),
        'fromjson': ('      - continue-on-error: true\n        run: echo "DIFF::e_fromjson=[${{ fromJSON(secrets.YJ_ESC) }}]"\n'),
        'format': ('      - continue-on-error: true\n        run: echo "DIFF::e_format=[${{ format(secrets.YJ_FMT, \'a\') }}]"\n'),
        'wd': ('      - continue-on-error: true\n        working-directory: ${{ secrets.YJ_ESC }}\n'
               '        run: echo "DIFF::e_wd_ran=1"\n'),
        'artname': ('      - continue-on-error: true\n        uses: actions/upload-artifact@v4\n        with:\n'
                    '          name: ${{ secrets.YJ_ESC }}\n          path: README.md\n'),
        'envname': ('      - continue-on-error: true\n        env:\n          V: ${{ secrets.YJ_ESC }}\n'
                    '        run: printf \'%s=x\\n\' "$V" >> "$GITHUB_ENV"\n'),
    }
    jobs = ''
    for k, body in cases.items():
        jobs += f"""  e-{k}:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
{body}      - run: echo "DIFF::e_{k}_after=1"
"""
    w('yj-sec/.github/workflows/errs.yml', 'name: errs\non: push\njobs:\n' + jobs)
    w('yj-sec/README.md', '# yj-sec\n\nSecrets and masking fixture (dummy values).\n')

    # ---------------- yj-short ----------------
    w('yj-short/yj.env', env_text(SHORT))
    w('yj-short/.lci.yml', lci_yml)
    w('yj-short/.github/workflows/short.yml', f"""name: short
on: push
jobs:
  short:
    strategy:
      fail-fast: false
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{{{ matrix.os }}}}
    env:
{env_block(SHORT)}    steps:
{lens_step(SHORT)}      - shell: bash
        run: |
          echo "DIFF::s1=[a${{YJ_S1}}b]"
          echo "DIFF::s2=[x${{YJ_S2}}y]"
          echo "DIFF::s3=[x${{YJ_S3}}y]"
          echo "DIFF::s2lower=[xjwy]"
          echo "DIFF::s3part=[xWyy]"
          echo "::warning::short [$YJ_S2] [$YJ_S3]"
""")
    w('yj-short/README.md', '# yj-short\n')

    # ---------------- yj-amask ----------------
    w('yj-amask/.github/actions/nmask/action.yml', """name: nmask
description: add-mask from a node action
runs:
  using: node20
  pre: pre.js
  main: main.js
  post: post.js
""")
    w('yj-amask/.github/actions/nmask/pre.js', "console.log('::add-mask::yj-node-pre-10');\n")
    w('yj-amask/.github/actions/nmask/main.js', """console.log('DIFF::nd_pre_in_main=[yj-node-pre-10]');
console.log('::add-mask::yj-node-main-11');
console.log('DIFF::nd_main=[yj-node-main-11]');
process.stderr.write('::add-mask::yj-node-err-12\\n');
console.log('DIFF::nd_err=[yj-node-err-12]');
""")
    w('yj-amask/.github/actions/nmask/post.js', """console.log('DIFF::nd_post_pre=[yj-node-pre-10]');
console.log('DIFF::nd_post_main=[yj-node-main-11]');
console.log('DIFF::nd_post_err=[yj-node-err-12]');
console.log('DIFF::nd_post_bash=[yj-am-late-1]');
""")
    w('yj-amask/.github/workflows/amask.yml', """name: amask
on: push
jobs:
  am:
    strategy:
      fail-fast: false
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{ matrix.os }}
    defaults:
      run:
        shell: bash
    steps:
      - uses: actions/checkout@v4
      - name: add-mask forms
        run: |
          echo "DIFF::am_before=[yj-am-late-1]"
          echo "::add-mask::yj-am-late-1"
          echo "DIFF::am_after=[yj-am-late-1]"
          echo "::add-mask::yj-am-err-2" >&2
          echo "DIFF::am_err=[yj-am-err-2]"
          echo "::add-mask::yj::colon::3"
          echo "DIFF::am_colon=[yj::colon::3]"
          echo "::add-mask::yj-cr%0D%0Ayj-lf-4"
          echo "DIFF::am_crlf1=[yj-cr]"
          echo "DIFF::am_crlf2=[yj-lf-4]"
          echo "::add-mask::yj-ämask-ñ9"
          echo "DIFF::am_lat=[yj-ämask-ñ9]"
          L=$(head -c 100000 /dev/zero | tr '\\0' 'L')yj6
          echo "::add-mask::$L"
          echo "DIFF::am_long=[pre${L}post]"
          echo "DIFF::am_long_tail=[${L: -20}]"
          B=yj-bnd-secret-7
          echo "::add-mask::$B"
          pad=$(head -c 65530 /dev/zero | tr '\\0' 'a')
          echo "BNDLINE${pad}${B}zz"
          echo "DIFF::am_bnd_short=[${B}]"
          M=$(head -c 70000 /dev/zero | tr '\\0' 'M')yj8
          echo "::add-mask::$M"
          echo "BIGLINE x${M}y"
          echo "DIFF::am_big_tail=[${M: -10}]"
          echo "::add-mask::yj-sum-13"
          echo "summary [yj-sum-13] [yj-am-late-1]" >> "$GITHUB_STEP_SUMMARY"
      - id: o
        name: later step
        run: |
          echo "DIFF::am_later=[yj-am-late-1] [yj-am-err-2] [yj::colon::3]"
          echo "v=yj-am-late-1" >> "$GITHUB_OUTPUT"
      - name: dyn [${{ steps.o.outputs.v }}]
        run: echo "DIFF::am_dynname=ok"
      - name: pwsh lat
        shell: pwsh
        run: Write-Output "DIFF::am_pw_lat=[yj-ämask-ñ9]"
      - name: node action
        uses: ./.github/actions/nmask
      - name: after node
        run: |
          echo "DIFF::nd_after_pre=[yj-node-pre-10]"
          echo "DIFF::nd_after_main=[yj-node-main-11]"
          echo "DIFF::nd_after_err=[yj-node-err-12]"
  other:
    needs: am
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::am_other_job=[yj-am-late-1]"
""")
    w('yj-amask/README.md', '# yj-amask\n')

    # ---------------- yj-min-qerr: %q error text leaks the secret ----------------
    w('yj-min-qerr/yj.env', env_text(['YJ_ESC']))
    w('yj-min-qerr/.lci.yml', lci_yml)
    w('yj-min-qerr/README.md', '# yj-min-qerr\n')
    w('yj-min-qerr/.github/workflows/qerr.yml', """name: qerr
on: push
jobs:
  qerr:
    strategy:
      fail-fast: false
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{ matrix.os }}
    steps:
      - uses: actions/checkout@v4
      - name: timeout from a secret
        timeout-minutes: ${{ secrets.YJ_ESC }}
        continue-on-error: true
        run: echo "DIFF::ran=1"
      - name: artifact name from a secret
        continue-on-error: true
        uses: actions/upload-artifact@v4
        with:
          name: ${{ secrets.YJ_ESC }}
          path: README.md
      - name: download name from a secret
        continue-on-error: true
        uses: actions/download-artifact@v4
        with:
          name: ${{ secrets.YJ_ESC }}
      - run: echo "DIFF::after=1"
""")

    # ---------------- yj-min-cp437: secret printed in the OEM code page ----------------
    w('yj-min-cp437/yj.env', env_text(['YJ_LAT']))
    w('yj-min-cp437/.lci.yml', lci_yml)
    w('yj-min-cp437/README.md', '# yj-min-cp437\n')
    w('yj-min-cp437/.github/workflows/cp.yml', """name: cp
on: push
jobs:
  cp:
    runs-on: windows-latest
    env:
      LAT: ${{ secrets.YJ_LAT }}
    steps:
      - shell: pwsh
        run: |
          Write-Output "DIFF::pw_lat=[$env:LAT]"
          [Console]::Error.WriteLine("DIFF::pwe_lat=[$env:LAT]")
      - shell: cmd
        run: |
          for /f "tokens=2 delims=:" %%a in ('chcp') do echo DIFF::cp=%%a
          echo DIFF::cmd_lat=[%LAT%]
""")

    # ---------------- yj-min-annot-pct: %-escaped annotation text ----------------
    w('yj-min-annot-pct/yj.env', env_text(['YJ_PCT2']))
    w('yj-min-annot-pct/.lci.yml', lci_yml)
    w('yj-min-annot-pct/README.md', '# yj-min-annot-pct\n')
    w('yj-min-annot-pct/.github/workflows/pct.yml', """name: pct
on: push
jobs:
  pct:
    strategy:
      fail-fast: false
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{ matrix.os }}
    env:
      V: ${{ secrets.YJ_PCT2 }}
    steps:
      - shell: bash
        run: |
          # what @actions/core core.error()/warning() writes: % escaped as %25
          echo "::error::err [${V//%/%25}]"
          echo "::warning title=t::warn [${V//%/%25}]"
          echo "DIFF::plain=[$V]"
          echo "DIFF::urlform=[${V//%/%25}]"
""")
    print('written')


def setsecrets(names):
    for n in names:
        for attempt in range(3):
            p = subprocess.run(['gh', 'secret', 'set', n, '-R', REPO], input=SECRETS[n].encode('utf-8'),
                               capture_output=True)
            if p.returncode == 0:
                break
        print(n, 'ok' if p.returncode == 0 else p.stderr.decode(errors='replace'))


def delsecrets(names):
    for n in names:
        for attempt in range(3):
            p = subprocess.run(['gh', 'secret', 'delete', n, '-R', REPO], capture_output=True)
            if p.returncode == 0:
                break
        print(n, 'deleted' if p.returncode == 0 else p.stderr.decode(errors='replace').strip())


def forms(v):
    out = {'raw': v}
    q = v.replace('\\', '\\\\').replace('"', '\\"')
    if q != v:
        out['esc'] = q
    for i, line in enumerate(v.replace('\r', '\n').split('\n')):
        if line.strip() and line != v:
            out[f'line{i}'] = line
    return out


def scan(dirs):
    skip_ext = ()
    hits = 0
    for d in dirs:
        for root, _, files in os.walk(d):
            if os.sep + '.git' + os.sep + 'objects' in root + os.sep:
                continue
            for f in files:
                p = os.path.join(root, f)
                try:
                    data = open(p, 'rb').read()
                except OSError:
                    continue
                for n, v in SECRETS.items():
                    if n in SHORT:
                        continue
                    for kind, form in forms(v).items():
                        if form.encode('utf-8') in data:
                            hits += 1
                            print(f'HIT {n} {kind} {p}')
    print('hits', hits)


if __name__ == '__main__':
    cmd = sys.argv[1]
    if cmd == 'write':
        write()
    elif cmd == 'setsecrets':
        setsecrets(sys.argv[2:] or list(SECRETS))
    elif cmd == 'delsecrets':
        delsecrets(sys.argv[2:] or list(SECRETS))
    elif cmd == 'scan':
        scan(sys.argv[2:])
