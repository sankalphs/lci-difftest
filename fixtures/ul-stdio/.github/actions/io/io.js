const fs = require('fs');
const path = require('path');
const mode = process.env.INPUT_MODE;
const mark = (k, v) => console.log(`DIFF::${mode}.${k}=${v}`);
const kind = (fd) => {
  try {
    const s = fs.fstatSync(fd);
    return ['FIFO', 'File', 'Socket', 'CharacterDevice'].filter((n) => s['is' + n]()).join('+') || 'other';
  } catch (e) {
    return 'err-' + e.code;
  }
};
const out = (k, v) => fs.appendFileSync(process.env.GITHUB_OUTPUT, `${k}=${v}\n`);

switch (mode) {
  case 'fstat':
    mark('fd1', kind(1));
    mark('fd2', kind(2));
    mark('tty1', String(!!process.stdout.isTTY));
    mark('exec', path.basename(process.execPath).toLowerCase().replace(/\.exe$/, ''));
    mark('argv0', path.basename(process.argv0).toLowerCase().replace(/\.exe$/, ''));
    mark('argv1', path.basename(process.argv[1]));
    mark('argc', process.argv.length);
    mark('cwd_is_ws', String(path.resolve(process.cwd()).toLowerCase() === path.resolve(process.env.GITHUB_WORKSPACE).toLowerCase()));
    mark('release', process.release.name);
    break;
  case 'bigexit': {
    // 2 MiB in one write, then a marker and an exit right away.
    process.stdout.write(('x'.repeat(1023) + '\n').repeat(2048));
    process.stdout.write(`DIFF::${mode}.tail=ok\n`);
    process.stdout.write(`::set-output name=tail::ok\n`);
    process.exit(0);
  }
  case 'bigerr': {
    process.stderr.write(('e'.repeat(1023) + '\n').repeat(2048));
    process.stderr.write(`DIFF::${mode}.tail=ok\n`);
    process.exit(0);
  }
  case 'bigexit3': {
    out('before', 'yes');
    process.stdout.write(('y'.repeat(1023) + '\n').repeat(1024));
    process.stdout.write(`DIFF::${mode}.tail=ok\n`);
    process.exit(3);
  }
  case 'partial':
    process.stdout.write(`DIFF::${mode}.last=nonl`);
    break;
  case 'partialexit':
    process.stdout.write(`DIFF::${mode}.last=nonl`);
    process.exit(0);
  case 'exit257': process.exit(257);
  case 'exitneg2': process.exit(-2);
  case 'exit65536': process.exit(65536);
  case 'exitcode512': process.exitCode = 512; break;
  case 'exitstr': process.exitCode = '4'; break;
  case 'kill':
    out('before', 'yes');
    process.kill(process.pid, 'SIGTERM');
    setTimeout(() => {}, 2000);
    break;
  case 'abort':
    out('before', 'yes');
    process.abort();
  default:
    mark('unknown', 'mode');
}
