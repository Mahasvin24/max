from fastapi import FastAPI
from routers import chat, routines
from contextlib import asynccontextmanager
import asyncio
import routine_worker
from database import routines as routine_db
import database

@asynccontextmanager
async def lifespan(app):
    database.tables.create_tables()
    routine_db.initialize()
    task = asyncio.create_task(routine_worker.run())
    try:
        yield
    finally:
        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            pass

app = FastAPI(lifespan=lifespan)

@app.get("/health")
def health_check():
    return {"status": "ok"}

app.include_router(chat.router)


app.include_router(routines.router)
