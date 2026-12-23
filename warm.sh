# fills the download caches of $HOME as daily work of the developer does; usage: bash warm.sh <new folder>
set -e
F=$(cd "$(dirname "$0")" && pwd); mkdir "$1"; cd "$1"; W=$PWD
mkdir npm; cp "$F/web/package.json" npm
(cd npm && npm install --no-audit --no-fund > /dev/null)
# the Go proxy of the company, here a folder
mkdir -p proxy/git.corp.example/team/greet/@v m/git.corp.example/team/greet@v1.2.0; cd m
printf 'module git.corp.example/team/greet\n\ngo 1.22\n' > git.corp.example/team/greet@v1.2.0/go.mod
printf 'package greet\n\nfunc Hello() string { return "hello" }\n' > git.corp.example/team/greet@v1.2.0/greet.go
V=$W/proxy/git.corp.example/team/greet/@v
python3 -c "import zipfile,sys
z=zipfile.ZipFile(sys.argv[1],'w')
for f in ('go.mod','greet.go'): z.writestr(zipfile.ZipInfo('git.corp.example/team/greet@v1.2.0/'+f), open('git.corp.example/team/greet@v1.2.0/'+f).read())" $V/v1.2.0.zip
cp git.corp.example/team/greet@v1.2.0/go.mod $V/v1.2.0.mod; echo '{"Version":"v1.2.0"}' > $V/v1.2.0.info; echo v1.2.0 > $V/list
cp -R "$F/svc" $W/svc; (cd $W/svc && GOPROXY=file://$W/proxy GONOSUMDB=git.corp.example GOFLAGS=-mod=mod go mod tidy)
cp -R "$F/rs" $W/rs; (cd $W/rs && cargo fetch -q)
