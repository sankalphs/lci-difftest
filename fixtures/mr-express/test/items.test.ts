import request from "supertest";
import { app, pool } from "../src/app.js";

beforeAll(async () => { await pool.query("INSERT INTO items (name) VALUES ('b'), ('a'), ('B')"); });
afterAll(() => pool.end());
test("items in order", async () => {
  const r = await request(app).get("/items");
  expect(r.body.map((x: { name: string }) => x.name)).toEqual(["a", "b", "B"]);
});
