import logging
import os
import sys
import traceback
import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from config import config
from database import init_db
from middleware import LoggingMiddleware, AuthMiddleware
from routes import home_router, api_router, agent_router
from scheduler.cleanup import check_failed_functions
from utils.scanner import _monitor_heartbeats

# Setup logging to console for Docker
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    stream=sys.stdout
)

@asynccontextmanager
async def lifespan(app: FastAPI):
    logging.info("🚀 Starting PentestAI API lifespan...")
    try:
        await init_db()
        logging.info("LIFESPAN: init_db completed.")

        await check_failed_functions()
        logging.info("✅ Startup tasks completed.")

        # Start periodic cleanup agent task (non-blocking)
        async def background_monitoring():
             logging.info("⏰ Starting background scan monitoring (30s interval)...")
             while True:
                 try:
                     await asyncio.sleep(30)
                     await check_failed_functions()
                 except Exception as e:
                     logging.error(f"BACKGROUND MONITOR ERROR: {e}")
        
        asyncio.create_task(background_monitoring())
        asyncio.create_task(_monitor_heartbeats())
    except Exception as e:
        logging.error(f"❌ Error during startup: {e}")
        traceback.print_exc()
    
    yield
    logging.info("🛑 Shutting down PentestAI API lifespan...")

app = FastAPI(lifespan=lifespan)

# CORS Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        config.BACKEND_URL,
        config.INTERFACE_URL,
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "https://pentest.vibhudixit.in",
        "https://pentestai-indol.vercel.app",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Custom Middleware
app.add_middleware(LoggingMiddleware)
app.add_middleware(AuthMiddleware)

# Exception Handler
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logging.error(f"GLOBAL EXCEPTION: {exc}")
    traceback.print_exc()
    return JSONResponse(
        status_code=500,
        content={"detail": f"Internal Server Error: {str(exc)}"}
    )

# Static Files
static_path = os.path.join(os.path.dirname(__file__), "static")
os.makedirs(static_path, exist_ok=True)
app.mount("/static", StaticFiles(directory=static_path), name="static")

@app.get("/health")
async def health_check():
    return {"status": "ok"}

# Routes
app.include_router(home_router)
app.include_router(agent_router, prefix="/api") # For frontend (/api/agent/online-status)

for router in api_router:
    app.include_router(router) # Standard inclusion (e.g., /agent, /scans, etc.)

# Alias with /api prefix for contact / chat (frontend / production proxies)
from routes.contact import router as contact_router  # noqa: E402
from routes.chat import router as chat_router  # noqa: E402
app.include_router(contact_router, prefix="/api")
app.include_router(chat_router, prefix="/api")

if __name__ == "__main__":
    import uvicorn
    host = os.getenv("HOST", "0.0.0.0")
    port = int(os.getenv("PORT", 5032))
    uvicorn.run(app, host=host, port=port)
