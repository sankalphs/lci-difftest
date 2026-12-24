export const config = {runner: 'local', specs: ['./test/*.js'], maxInstances: 1, logLevel: 'error', framework: 'mocha', reporters: ['spec'],
  capabilities: [{browserName: 'chrome', browserVersion: '146', 'goog:chromeOptions': {args: ['headless', 'no-sandbox', 'disable-gpu']}}]};
