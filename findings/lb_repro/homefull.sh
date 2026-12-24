git clone -q --single-branch -b fx/lb-min-homefull https://github.com/sankalphs/lci-difftest.git lb6 && cd lb6
unshare -rm bash -c '
  mkdir ../h && mount -t tmpfs -o size=32M none ../h && export HOME=$(realpath ../h)
  { printf "[user]\n\tname = Dev\n[alias]\n"; for i in $(seq 100); do printf "\ta$i = log --oneline --graph --decorate -n $i\n"; done; } > ~/.gitconfig
  wc -c < ~/.gitconfig                                 # about 4600
  lci run --no-cache
  wc -c < ~/.gitconfig; tail -n 1 ~/.gitconfig'        # 4096, the last line is cut
