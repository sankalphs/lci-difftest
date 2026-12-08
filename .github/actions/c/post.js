'use strict';
const core = require('../vendor/core.js');
const c = core.getInput('case');
if (c === 'state') {
  for (const k of ['num', 'obj', 'nl', 'cr', 'missing']) {
    console.log('DIFF::post.state.' + k + '=' + JSON.stringify(core.getState(k)));
  }
}
