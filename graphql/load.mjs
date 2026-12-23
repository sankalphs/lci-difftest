import { readFileSync, readdirSync } from 'node:fs';
import { Source, buildASTSchema, concatAST, parse } from 'graphql';
const dir = new URL('./schema/', import.meta.url);
export const schema = () => buildASTSchema(concatAST(readdirSync(dir).sort().map((f) => parse(new Source(readFileSync(new URL(f, dir), 'utf8'), 'graphql/schema/' + f)))));
