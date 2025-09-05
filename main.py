from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse
from db import create_db_and_tables
from routers import inmuebles, inquilinos, contratos, pagos, reportes


@asynccontextmanager
async def lifespan(app: FastAPI):
    create_db_and_tables()
    yield

app = FastAPI(lifespan=lifespan,
              title="API - Alquileres",
              description="Api para gestionar alquileres")

app.include_router(inmuebles.router)
app.include_router(inquilinos.router)
app.include_router(contratos.router)
app.include_router(pagos.router)
app.include_router(reportes.router)
