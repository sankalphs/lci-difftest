from datetime import datetime

from fastapi import FastAPI
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env")
    api_key: str
    shop: str = "Shop"


app = FastAPI()


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "day": datetime.utcnow().strftime("%Y")}


@app.get("/shop")
def shop():
    return {"name": Settings().shop}
