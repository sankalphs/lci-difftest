import test from 'node:test';
import {GenericContainer} from 'testcontainers';
test('starts', async () => {
  await new GenericContainer('redis:7-alpine').withExposedPorts(6379).withLabels({app: 'aj-once'}).start();
});
