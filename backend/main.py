"""FastAPI entry point & React routing (placeholder)."""

from fastapi import FastAPI

app = FastAPI()


@app.get("/health")
def health():
    return {"status": "ok"}
