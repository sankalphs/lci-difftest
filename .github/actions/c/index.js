'use strict';
const fs = require('fs');
const path = require('path');
const core = require('../vendor/core.js');

const c = core.getInput('case');
function mark(k, v) { console.log('DIFF::' + c + '.' + k + '=' + JSON.stringify(v === undefined ? null : v)); }
function size(name) {
  const p = process.env[name];
  if (!p) return 'unset';
  try { return fs.statSync(p).size; } catch (e) { return 'err:' + e.code; }
}

async function main() {
  switch (c) {
    case 'in_trim':
      mark('trim', core.getInput('val'));
      mark('notrim', core.getInput('val', { trimWhitespace: false }));
      core.setOutput('v', core.getInput('val', { trimWhitespace: false }));
      break;
    case 'in_req':
      mark('before', true);
      core.getInput('req', { required: true });
      mark('after', true);
      break;
    case 'in_req2':
      // declared required input, not given: core reads INPUT_REQ
      mark('has_env', Object.prototype.hasOwnProperty.call(process.env, 'INPUT_REQ'));
      mark('val', core.getInput('req'));
      break;
    case 'bool':
      // planted bug: a hand-made check accepts anything
      mark('hand', core.getInput('flag') === 'true');
      mark('core', core.getBooleanInput('flag'));
      break;
    case 'multi':
      mark('lines', core.getMultilineInput('list'));
      mark('notrim', core.getMultilineInput('list', { trimWhitespace: false }));
      break;
    case 'out_types':
      core.setOutput('num', 42);
      core.setOutput('flt', 1.5);
      core.setOutput('bool', true);
      core.setOutput('obj', { a: [1, 'x'], b: null });
      core.setOutput('arr', [1, 2]);
      core.setOutput('nul', null);
      core.setOutput('undef', undefined);
      core.setOutput('empty', '');
      core.setOutput('nl', 'a\nb');
      core.setOutput('trailnl', 'x\n');
      core.setOutput('crlf', 'a\r\nb');
      core.setOutput('cr', 'a\rb');
      core.setOutput('trailcr', 'x\r');
      core.setOutput('onlynl', '\n');
      core.setOutput('blank2', 'p\n\nq');
      core.setOutput('lead', '\nlead');
      core.setOutput('eq', 'k=v');
      core.setOutput('uni', 'ü€');
      break;
    case 'env_types':
      core.exportVariable('WI_NUM', 7);
      core.exportVariable('WI_OBJ', { x: 1 });
      core.exportVariable('WI_NL', 'l1\nl2');
      core.exportVariable('WI_TRAILNL', 'v\n');
      core.exportVariable('WI_CR', 'a\rb');
      core.exportVariable('WI_EMPTY', '');
      core.exportVariable('WI_NUL', null);
      mark('inproc_num', process.env.WI_NUM);
      mark('inproc_obj', process.env.WI_OBJ);
      break;
    case 'path': {
      const d = path.join(process.env.RUNNER_TEMP, 'wi-bin');
      fs.mkdirSync(d, { recursive: true });
      core.addPath(d);
      const first = process.env.PATH.split(path.delimiter)[0];
      mark('inproc_first_is_dir', first === d);
      break;
    }
    case 'secret':
      core.setSecret('wi-dummy-s3cret');
      console.log('DIFF::secret.same=wi-dummy-s3cret');
      core.setSecret('wi-ml-line-one\nwi-ml-line-two');
      console.log('DIFF::secret.ml1=wi-ml-line-one');
      console.log('DIFF::secret.ml2=wi-ml-line-two');
      core.setOutput('s', 'wi-dummy-s3cret');
      break;
    case 'fail_exit0':
      core.setFailed('wi planted failure then exit 0');
      process.exit(0);
      break;
    case 'fail_only':
      core.setFailed('wi planted failure');
      mark('code', process.exitCode);
      break;
    case 'files':
      // each step should start with empty file-command files
      mark('out', size('GITHUB_OUTPUT'));
      mark('env', size('GITHUB_ENV'));
      mark('path', size('GITHUB_PATH'));
      mark('state', size('GITHUB_STATE'));
      mark('sum', size('GITHUB_STEP_SUMMARY'));
      break;
    case 'summary': {
      mark('start', size('GITHUB_STEP_SUMMARY'));
      await core.summary.addHeading('wi summary', 2).addRaw('raw text').addEOL().write();
      const a = fs.readFileSync(process.env.GITHUB_STEP_SUMMARY, 'utf8');
      mark('after1', a);
      await core.summary.addRaw('second').write({ overwrite: true });
      mark('after2', fs.readFileSync(process.env.GITHUB_STEP_SUMMARY, 'utf8'));
      break;
    }
    case 'debug':
      mark('isDebug', core.isDebug());
      mark('runner_debug', process.env.RUNNER_DEBUG === undefined ? 'unset' : process.env.RUNNER_DEBUG);
      core.debug('wi debug line');
      break;
    case 'oidc':
      try {
        await core.getIDToken();
        mark('result', 'token');
      } catch (e) {
        mark('error', String(e.message));
      }
      break;
    case 'plat':
      mark('plat', core.toPlatformPath('a/b\\c'));
      mark('win', core.toWin32Path('a/b'));
      mark('posix', core.toPosixPath('a\\b'));
      mark('isWin', core.platform.isWindows);
      mark('isLinux', core.platform.isLinux);
      mark('arch', core.platform.arch);
      break;
    case 'state':
      core.saveState('num', 5);
      core.saveState('obj', { s: 1 });
      core.saveState('nl', 'a\nb');
      core.saveState('cr', 'a\rb');
      break;
    case 'annot':
      core.notice('wi notice', { title: 'WI T', file: 'src/a.js', startLine: 3, endLine: 4, startColumn: 1, endColumn: 2 });
      core.warning(new Error('wi warn err'));
      core.error('wi error', { file: 'b.js', startLine: 7 });
      break;
    case 'exit_handler':
      process.on('exit', () => {
        core.setOutput('late', 'from-exit-handler');
        core.exportVariable('WI_LATE', 'late-env');
      });
      break;
    case 'group':
      await core.group('wi group', async () => { console.log('DIFF::group.inside=1'); return 1; });
      break;
    default:
      throw new Error('unknown case ' + c);
  }
}
main().catch((e) => core.setFailed(e.message));
