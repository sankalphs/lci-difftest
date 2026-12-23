import asyncio, os
from fastapi import FastAPI, WebSocket
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
app = FastAPI(title="nf")
class Item(BaseModel):
    name: str
    price: float
@app.get("/health")
def health(): return {"env": os.environ.get("APP_ENV", "dev"), "ci": os.environ.get("CI")}
@app.post("/items", status_code=201)
def add(i: Item): return i
@app.get("/stream")
async def stream():
    async def g():
        for n in range(3): yield f"data: {n}\n\n"; await asyncio.sleep(0.05)
    return StreamingResponse(g(), media_type="text/event-stream")
@app.websocket("/ws")
async def ws(s: WebSocket):
    await s.accept(); await s.send_text((await s.receive_text())[::-1]); await s.close(code=4001)
