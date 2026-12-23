import {GenericContainer, Wait} from 'testcontainers';
import {readFileSync} from 'node:fs';
const c = await new GenericContainer('postgres:16-alpine').withEnvironment({POSTGRES_PASSWORD: 'pw', APP: 'mc-tcreuse'})
  .withWaitStrategy(Wait.forLogMessage(/ready to accept connections/, 2)).withReuse().start();
const sql = async s => { const r = await c.exec(['psql', '-v', 'ON_ERROR_STOP=1', '-U', 'postgres', '-tAc', s]); if (r.exitCode) throw new Error(r.output); return r.output.trim(); };
console.log('DIFF::tables=' + await sql("select count(*) from information_schema.tables where table_schema='public'"));
await sql(readFileSync('schema.sql', 'utf8'));
await sql('insert into mc_users (id, email) values (1, null)');   // planted: the last commit lost the column in schema.sql
console.log('ok');
process.exit(0);
