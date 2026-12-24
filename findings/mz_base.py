"""baseline env: what a developer's plain shell has. prints NUL separated or execs"""
import os,sys
D=os.environ['MZ_DIR']  # private folder: home/, tmp/, work/<clone>, tools/, L, L.conf, parents.txt
KEEP='HTTPS_PROXY https_proxy NO_PROXY no_proxy YARN_HTTPS_PROXY npm_config_https_proxy npm_config_noproxy SSL_CERT_FILE CURL_CA_BUNDLE REQUESTS_CA_BUNDLE NODE_EXTRA_CA_CERTS GIT_SSL_CAINFO CARGO_HTTP_CAINFO PIP_CERT NIX_SSL_CERT_FILE DENO_CERT UV_NATIVE_TLS JAVA_HOME RUSTUP_HOME RBENV_ROOT PATH'.split()
def base(extra=None,drop=()):
    e={k:os.environ[k] for k in KEEP if k in os.environ}
    e.update(HOME=D+'/home',TMPDIR=D+'/tmp',USER='dev',LOGNAME='dev',SHELL='/bin/bash',LANG='C.UTF-8')
    e['JAVA_TOOL_OPTIONS']=os.environ.get('JAVA_TOOL_OPTIONS','')+' -Duser.home='+D+'/home'
    e['GRADLE_USER_HOME']=D+'/home/.gradle'
    e['MAVEN_ARGS']='-Dmaven.repo.local='+D+'/home/.m2/repository'
    e.setdefault('RUSTUP_HOME',os.path.expanduser('~/.rustup'))
    for k in drop: e.pop(k,None)
    e.update(extra or {}); return e
if __name__=='__main__':
    e=base(); os.execvpe(sys.argv[1],sys.argv[1:],e)
