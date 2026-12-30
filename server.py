"""Étape 2 : exposer l'agent en API REST avec LangServe."""
import os

import uvicorn
from fastapi import FastAPI
from langserve import add_routes

from agent import agent

app = FastAPI(title="Agent LangChain")


@app.get("/")
def accueil():
    return {"statut": "ok", "documentation": "/docs", "appel": "POST /invoke"}


add_routes(app, agent)  # crée /invoke, /batch, /stream et /playground

if __name__ == "__main__":
    # 127.0.0.1 : accessible seulement depuis cet ordinateur. Docker utilise 0.0.0.0.
    uvicorn.run(app, host=os.environ.get("HOTE", "127.0.0.1"), port=8000)
