git init -q lb5 && cd lb5
unshare -rm bash -c '
  mount -t tmpfs -o size=16k none .git/hooks
  printf "#!/bin/sh\necho user hook\n" > .git/hooks/pre-push; chmod 755 .git/hooks/pre-push
  head -c 100k /dev/zero > .git/hooks/fill             # the disk is full
  lci hook install --chain; echo "exit $?"             # 10, no space left on device
  ls .git/hooks'                                       # fill, pre-push.lci-chained: no pre-push any more
