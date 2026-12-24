import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
F, S = {}, []
IMG = 'FROM alpine:3.20\n'


def use(i, path, w='', pre=''):
    S.append((f'- run: |\n    {pre}\n' if pre else '') + f'- uses: {path}\n  id: {i}\n  continue-on-error: true\n  env: {{ K: {i} }}\n' + (f'  with: {w}\n' if w else '') + f'- env: {{ S: "${{{{ toJSON(steps.{i}) }}}}" }}\n  run: echo "DIFF::{i}=$(jq -cS . <<<"$S")"\n')


def act(n, dockerfile, yml, **files):
    F[n + '/Dockerfile'] = dockerfile
    F[n + '/action.yml'] = f'name: {n}\ndescription: d\n' + yml
    for k, v in files.items():
        F[n + '/' + k.replace('__', '.')] = v


EP = '''#!/bin/sh
echo "DIFF::$K.args=$#:$(printf '[%s]' "$@")"
echo "DIFF::$K.env=$FROM_IMG|$FROM_YML|$INPUT_WHO|$(id -u)|$PWD|$HOME|$(env | grep -c '^INPUT_')|$GITHUB_WORKSPACE|$GITHUB_ACTION_PATH|$GITHUB_ACTION|$RUNNER_TEMP|$RUNNER_TOOL_CACHE|$RUNNER_WORKSPACE"
echo "DIFF::$K.sees=$(ls /ctx 2>/dev/null | tr '\\n' ' ')|$(test -f README.md && echo ws)|$(test -S /var/run/docker.sock && echo sock)"
echo "out=hello $INPUT_WHO" >> $GITHUB_OUTPUT
echo "STATE=st-$INPUT_WHO" >> $GITHUB_STATE
echo "DOCKER_ENV=$INPUT_WHO" >> $GITHUB_ENV
echo "made by docker" > from-docker.txt
echo "::notice title=t,file=README.md,line=1::note of $K"
exit ${INPUT_CODE:-0}
'''
POST = '#!/bin/sh\necho "DIFF::$K.post=$STATE_STATE|$INPUT_STATUS|$#:$(printf "[%s]" "$@")|$DOCKER_ENV"\n'
act('base', IMG + 'ENV FROM_IMG=img FROM_YML=overridden\nCOPY . /ctx\nCOPY entry.sh post.sh /\nRUN chmod +x /entry.sh /post.sh\nENTRYPOINT ["/entry.sh"]\nCMD ["default", "cmd"]\n',
    '''inputs: { who: { default: world }, code: { default: '0' }, status: { default: '${{ job.status }}' }, dash-in: { default: d } }
outputs: { out: { description: o } }
runs:
  using: docker
  image: Dockerfile
  env: { FROM_YML: '${{ inputs.who }}!' }
  args: [ 'a b', '${{ inputs.who }}', "", '"q"', "it's", '$HOME', '*' ]
  post-entrypoint: /post.sh
''', entry__sh=EP, post__sh=POST, __dockerignore='*.secret\nnode_modules\n', x__secret='s', keep__txt='k')
use('b1', './base'); use('b2', './base', '{ who: two words, code: 3 }'); use('b3', './base', '{ args: from with, entrypoint: /post.sh }'); use('b4', './base', '{ who: "multi\\nline" }')
act('noargs', IMG + 'CMD ["sh", "-c", "echo DIFF::noargs.v=$0 $INPUT_A"]\n', 'inputs: { a: { default: A } }\nruns: { using: docker, image: Dockerfile }\n'); use('noargs', './noargs')
act('user', IMG + 'RUN adduser -D app\nUSER app\nWORKDIR /srv\nCOPY e.sh /e.sh\nENTRYPOINT ["sh", "/e.sh"]\n', 'runs: { using: docker, image: Dockerfile }\n',
    e__sh='echo "DIFF::user.id=$(id -u) $PWD"; echo o=1 >> $GITHUB_OUTPUT; echo "DIFF::user.wrote=$?"; touch u.txt; echo "DIFF::user.touch=$?"; echo E=1 >> $GITHUB_ENV; mkdir -p "$HOME/x"; echo "DIFF::user.home=$? $HOME"\n'); use('user', './user')
act('multi', 'FROM alpine:3.20 AS build\nRUN echo built > /b\nFROM busybox:1.36\nCOPY --from=build /b /b\nENTRYPOINT echo "DIFF::multi.v=$(cat /b) $0 $1"\n', 'runs: { using: docker, image: Dockerfile, args: [x] }\n'); use('multi', './multi')
act('noexec', IMG + 'COPY entry.sh /entry.sh\nENTRYPOINT ["/entry.sh"]\n', 'runs: { using: docker, image: Dockerfile }\n', entry__sh='#!/bin/sh\necho hi\n'); use('noexec', './noexec')
act('badbuild', IMG + 'RUN echo building && exit 9\n', 'runs: { using: docker, image: Dockerfile }\n'); use('badbuild', './badbuild')
act('badcopy', IMG + 'COPY dist /dist\n', 'runs: { using: docker, image: Dockerfile }\n'); use('badcopy', './badcopy')
act('crlf', IMG + 'COPY e.sh /e.sh\nRUN chmod +x /e.sh\nENTRYPOINT ["/e.sh"]\n', 'runs: { using: docker, image: Dockerfile }\n', e__sh='#!/bin/sh\r\necho hi\r\n'); use('crlf', './crlf')
act('preep', IMG + 'COPY . /c\nENTRYPOINT ["sh", "/c/m.sh"]\n', 'runs: { using: docker, image: Dockerfile, pre-entrypoint: /c/p.sh, entrypoint: /bin/sh, args: [/c/m.sh] }\n', m__sh='echo "DIFF::preep.main=ran"\n', p__sh='echo "DIFF::preep.pre=ran"\n'); use('preep', './preep')
F['incomp/action.yml'] = 'name: c\ninputs: { w: { default: comp } }\noutputs: { o: { value: "${{ steps.d.outputs.out }}" } }\nruns:\n  using: composite\n  steps:\n    - uses: ./base\n      id: d\n      with: { who: "${{ inputs.w }}" }\n    - run: echo "DIFF::incomp.env=$DOCKER_ENV $(cat from-docker.txt) $(stat -c %U from-docker.txt)"\n      shell: bash\n'
use('incomp', './incomp')
use('changed', './noargs', pre='echo "ENTRYPOINT echo DIFF::changed.v=rebuilt" >> noargs/Dockerfile')
use('dfonly', './dfonly'); F['dfonly/Dockerfile'] = IMG + 'ENTRYPOINT echo "DIFF::dfonly.v=$INPUT_X $#"\n'; use('dfwith', './dfonly', '{ x: 1, args: hi }')
F['README.md'] = 'x\n'; F['.gitattributes'] = '* -text\n'
CO = '- uses: actions/checkout@v5\n'
J = {'all': 'steps:\n' + '\n'.join('  ' + l for l in (CO + ''.join(S) + '- run: echo "DIFF::env=$DOCKER_ENV"; ls -la | grep -c root || true').split('\n')),
     'gone': 'steps:\n' + '\n'.join('  ' + l for l in (CO + '- uses: ./base\n  env: { K: gone }\n- run: mv base base2').split('\n')),
     'noco': 'steps:\n  - uses: ./base\n'}
F['.github/workflows/ci.yml'] = wf('ci', J)
if __name__ == '__main__':
    write('mp-docker', F, {'lci_args': ['--isolate'], 'exec': []})
