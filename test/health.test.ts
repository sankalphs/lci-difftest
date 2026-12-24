import request from "supertest";
import { app } from "../src/app.js";
test("health", async () => { expect((await request(app).get("/health")).body).toMatchSnapshot(); });
