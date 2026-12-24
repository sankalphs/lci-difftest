import express from "express";
import pg from "pg";

export const pool = new pg.Pool({ connectionString: process.env.DATABASE_URL });
export const app = express();

app.get("/items", async (_req, res) => {
  const { rows } = await pool.query("SELECT name, sku FROM items ORDER BY name");
  res.json(rows);
});
app.get("/health", (_req, res) => {
  res.json({ ok: true });
});
