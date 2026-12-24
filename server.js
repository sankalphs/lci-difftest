const items = [];                          // planted bug: the items of the shop are gone
require('http').createServer((q, r) => r.end(`Total: ${items.reduce((a, b) => a + b, 0)}\n`)).listen(3987);
