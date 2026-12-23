import test from 'node:test'; import assert from 'node:assert/strict'; import fs from 'node:fs'; import os from 'node:os'; import path from 'node:path';
import { open, report } from '../app.mjs';
const d = open(path.join(fs.mkdtempSync(path.join(os.tmpdir(), 'full-')), 't.db')); d.exec(fs.readFileSync('seed.sql', 'utf8'));
test('report', () => assert.deepEqual(report(d).map((r) => r.name + r.c), ['Ana5', 'bob0', 'zoë1349']));
test('unique', () => assert.throws(() => d.exec("insert into u(name) values('bob')"), /UNIQUE/));
