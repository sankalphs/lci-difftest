#!/usr/bin/env node
import { order, type Task } from "@mono/core";
import { readFileSync } from "node:fs";

const file = process.argv[2] ?? 0;
const tasks = JSON.parse(readFileSync(file, "utf8")) as Task[];
try {
  console.log(order(tasks).join(" "));
} catch (e) {
  console.error((e as Error).message);
  process.exitCode = 4;
}
