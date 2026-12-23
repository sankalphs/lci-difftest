import signal,time,os,sys
for s in (signal.SIGINT,signal.SIGTERM):
    signal.signal(s,lambda n,f:open(os.environ['RUNNER_TEMP']+'/ev','a').write('sig%d\n'%n))
for i in range(200):
    open(os.environ['RUNNER_TEMP']+'/beat','a').write('.')
    time.sleep(1)
