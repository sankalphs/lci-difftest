import os, asyncio, httpx, websockets, json, pathlib
B = os.environ["BASE"]
def test_health(): assert httpx.get(B + "/health").json() == {"env": "test", "ci": "true"}
def test_422(): assert httpx.post(B + "/items", json={"name": 1}).status_code == 422
def test_sse(): assert httpx.get(B + "/stream").text.count("data:") == 3
def test_ws():
    async def f():
        async with websockets.connect(B.replace("http", "ws") + "/ws") as w:
            await w.send("abc"); assert await w.recv() == "cba"
            try: await w.recv()
            except websockets.ConnectionClosed as e: return e.rcvd.code
    assert asyncio.run(f()) == 4001
def test_schema():  # planted: openapi.json in the repository is stale
    assert httpx.get(B + "/openapi.json").json()["paths"].keys() == json.loads(pathlib.Path("openapi.json").read_text())["paths"].keys()
