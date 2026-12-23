import { appendFileSync, readFileSync } from 'node:fs';
import { GraphQLError, buildSchema, findBreakingChanges, findDangerousChanges, validateSchema } from 'graphql';
import { schema } from './load.mjs';
try {
  const s = schema();
  const old = buildSchema(readFileSync('released.graphql', 'utf8'));
  const errors = validateSchema(s);
  const breaking = findBreakingChanges(old, s);
  for (const e of errors) console.log(`::error::${e.message}`);
  for (const b of breaking) console.log(`::error file=graphql/released.graphql,title=${b.type}::${b.description}`);
  for (const d of findDangerousChanges(old, s)) console.log(`::warning title=${d.type}::${d.description}`);
  if (process.env.GITHUB_OUTPUT) appendFileSync(process.env.GITHUB_OUTPUT, `breaking=${JSON.stringify(breaking.map((b) => b.type))}\n`);
  process.exitCode = errors.length + breaking.length;
} catch (e) {
  if (!(e instanceof GraphQLError)) throw e;
  const l = e.locations?.[0];
  console.log(`::error file=${e.source?.name},line=${l?.line},col=${l?.column}::${e.message}`);
  process.exitCode = 100;
}
