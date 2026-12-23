import http from 'node:http'; import { DatabaseSync } from 'node:sqlite'; import fs from 'node:fs';
export const open = (f) => { const d = new DatabaseSync(f); d.exec('pragma foreign_keys=on; pragma journal_mode=wal;' + fs.readFileSync(new URL('./schema.sql', import.meta.url))); return d; };
export const report = (d) => d.prepare("select u.name, count(o.id) n, coalesce(sum(o.cents),0) c, max(date(o.at,'localtime')) last from u left join o on o.u=u.id group by u.id order by u.name").all();
export const serve = (d) => http.createServer((q, r) => {
  try { if (q.url === '/report') { r.setHeader('content-type', 'text/csv'); return r.end('name,n,c,last\n' + report(d).map((x) => Object.values(x).join(',')).join('\n') + '\n'); }
    if (q.url.startsWith('/u/')) { d.prepare('delete from u where id=?').run(q.url.slice(3)); return r.end('deleted'); } // planted: foreign key error is a 500
    r.statusCode = 404; r.end(); } catch (e) { console.error('ERROR', e.message); r.statusCode = 500; r.end(e.message); } });
if (process.argv[2]) serve(open(process.env.DB)).listen(+process.argv[2], () => console.log('listening'));
