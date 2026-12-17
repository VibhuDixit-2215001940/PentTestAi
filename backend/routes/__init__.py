from .auth import router as auth_router
from .scan import router as scan_router
from .type_scan import router as type_scan_router
from .smtp import router as smtp_router
from .home import router as home_router
from .profile import router as profile_router
from .scan_result import router as scan_result_router
from .dashboard import router as dashboard_router
from .notification import router as notification_router
from .scannerHealth import router as scannerHealth_router
from .aboutUs import router as aboutUs_router
from .agent import router as agent_router
from .contact import router as contact_router
from .chat import router as chat_router

# Aggregate routers for easier inclusion in the main app
api_router = [
    auth_router, 
    scan_router, 
    smtp_router, 
    profile_router, 
    type_scan_router, 
    scan_result_router, 
    dashboard_router,
    notification_router, 
    scannerHealth_router, 
    aboutUs_router, 
    agent_router,
    contact_router,
    chat_router,
]

__all__ = [
    "auth_router",
    "scan_router",
    "type_scan_router",
    "smtp_router",
    "home_router",
    "profile_router",
    "scan_result_router",
    "dashboard_router",
    "notification_router",
    "scannerHealth_router",
    "aboutUs_router",
    "agent_router",
    "contact_router",
    "chat_router",
    "api_router"
]