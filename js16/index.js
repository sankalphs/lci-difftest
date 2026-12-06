const c = require('./common.js');
c.info('main');
c.out('greeting', 'hello ' + (process.env['INPUT_WHO-TO-GREET'] || ''));
c.out('dflt', process.env.INPUT_DFLT || '');
c.state('phase', 'from-main');
if ((process.env.INPUT_FAIL || '') === 'true') {
  console.log('::error::planted failure');
  process.exitCode = 3;
}
