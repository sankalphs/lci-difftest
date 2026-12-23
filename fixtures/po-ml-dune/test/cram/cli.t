usage error:

  $ shapes
  usage: shapes FILE
  [2]

a file:

  $ printf 'rect 1 2\n' > in.txt
  $ shapes in.txt
  2.00

an uncaught exception (planted: wrong code):

  $ printf 'hex 1\n' > bad.txt
  $ shapes bad.txt 2>/dev/null
  [1]

not a terminal:

  $ shapes tty </dev/null | cat
  false false false

environment of the sandbox:

  $ shapes env
  HOME=set
  GITHUB_OUTPUT=set
  INSIDE_DUNE=set
  CI=set
