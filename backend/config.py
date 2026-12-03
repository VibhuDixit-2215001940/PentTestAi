import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    DATABASE_URL = os.getenv(
        "DATABASE_URL",
        "postgresql+asyncpg://postgres:postgres@localhost:5432/postgres",
    )
    INTERFACE_URL = os.getenv("INTERFACE_URL", "http://localhost:5173")
    BACKEND_URL = os.getenv("BACKEND_URL", "http://localhost:5032")
    PORT = int(os.getenv("PORT", 5032))
    JWT_SECRET = os.getenv("JWT_SECRET", "wewillrockit")
    JWT_ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")
    JWT_EXPIRATION_MINUTES = int(os.getenv("JWT_EXPIRATION_MINUTES", 21600))
    PREMIUM_KEY = os.getenv("PREMIUM_KEY", "Premium")
    STATIC_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")
    LATEST_AGENT_VERSION = "1.2.4"

config = Config()
