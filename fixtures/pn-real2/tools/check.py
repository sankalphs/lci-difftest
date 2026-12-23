import sys
check, svc = sys.argv[1:]
print(f'### {check} {svc}')
if check == 'lint':
    print('::warning file=svc/%s/VERSION,line=1::style' % svc, file=sys.stderr)
    sys.exit(4)
if check == 'types' and svc == 'search':
    sys.exit(1)
