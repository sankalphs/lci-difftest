import type { CodegenConfig } from "@graphql-codegen/cli";

const config: CodegenConfig = {
  schema: "api/schema.graphql",
  generates: { "gen/ts/graphql.ts": { plugins: ["typescript"] } },
};
export default config;
