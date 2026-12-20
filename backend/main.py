from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from .service import Service
from .routes import router
from src.collecte import ROOT


@asynccontextmanager
async def duree(app):
    app.state.service = Service()
    yield


app = FastAPI(title="Nuitée", description="Tarif affiché d’un logement sans historique",version="2.0", lifespan=duree)
app.include_router(router)
app.mount("/static",StaticFiles(directory=ROOT/"frontend"),name="static")


@app.get("/",include_in_schema=False)
def interface():
    return FileResponse(ROOT / 'frontend/index.html')
