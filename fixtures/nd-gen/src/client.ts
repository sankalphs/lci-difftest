import type { components } from "../gen/ts/openapi.js";
import type { Order as GqlOrder } from "../gen/ts/graphql.js";
import type { Config } from "../gen/ts/jsonschema.js";

export const o: components["schemas"]["Order"] = { id: "1", total: 2 };
export const g: GqlOrder = { id: "1", total: "2" };
export const c: Config = { name: "a", mode: "fast" };
