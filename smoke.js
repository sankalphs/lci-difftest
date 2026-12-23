const g = (p) => fetch('http://localhost:9080' + p);
(async () => { for (const p of ['/a/x', '/b/y?q=1', '/c', '/a/slow']) { const r = await g(p); console.log('DIFF::' + p.replace(/\W/g, '_') + '=' + r.status + ' ' + r.headers.get('x-back') + ' ' + (await r.text()).replace(/[:,]/g, ' ')); }
  const j = await (await g('/b/y')).json(); if (j.url !== '/b/y') { console.error('planted: prefix is stripped, got', j.url); process.exit(5); } })();
