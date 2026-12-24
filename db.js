import {GenericContainer} from 'testcontainers';
import {createClient} from 'redis';
import {pathToFileURL} from 'node:url';
// one definition for the tests and for `npm run dev:db`; withReuse() makes the second start fast
export async function open() {
  const c = await new GenericContainer('redis:7-alpine').withExposedPorts(6379).withLabels({app: 'aj-shop'}).withReuse().start();
  return createClient({url: `redis://${c.getHost()}:${c.getMappedPort(6379)}`}).connect();
}
if (import.meta.url === pathToFileURL(process.argv[1]).href) {
  const db = await open();
  if (process.argv[2]) await db.set(process.argv[2], process.argv[3]);
  console.log('keys:', (await db.keys('*')).sort().join(' '));
  await db.close();
}
