#!/usr/bin/env node
const e = process.env, p = require('path'); console.log('DIFF::' + (e.K || 'k') + '.v=' + [p.relative(e.GITHUB_WORKSPACE, __filename), e.INPUT_A, e.INPUT_B, Object.keys(e).filter(k => /^INPUT_/.test(k)).sort(), e.GITHUB_ACTION_PATH || '-', process.version.split('.')[0]].join('|').replaceAll(e.GITHUB_WORKSPACE, 'WS'))
