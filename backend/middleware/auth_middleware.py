from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse
from config import config
import jwt

class AuthMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        # ✅ Allow all OPTIONS requests (Preflight requests)
        if request.method == "OPTIONS":
            return await call_next(request)

        # Public endpoints that do not require authentication
        public_paths = [
            "/auth/signin", 
            "/auth/signup",
            "/auth/demo",
            "/api/auth/signin",
            "/api/auth/signup",
            "/api/auth/demo", 
            "/", 
            "/health",
            "/openapi.json", 
            "/docs", 
            "/docs/oauth2-redirect",
            "/redoc",
            "/contact/submit",
            "/api/contact/submit",
        ]

        def is_public_path(path: str) -> bool:
            # Strictly public
            if path in public_paths or path.startswith("/static"):
                return True
            
            # Agent-to-Server routes that use verify_token (Agent Token, not User Token)
            # We skip middleware auth for these because they use a different mechanism
            agent_service_routes = [
                "/agent/register", "/api/agent/register",
                "/agent/heartbeat", "/api/agent/heartbeat",
                "/agent/task", "/api/agent/task",
                "/agent/report", "/api/agent/report",
                "/agent/log", "/api/agent/log"
            ]
            # Dashboard polling (online-status) is NOT public - it needs the user session.
            # Removed from here to ensure request.state.user is populated.
            
            if path in agent_service_routes or path.rstrip("/") in agent_service_routes:
                return True
                
            # Typescan is mostly public for viewing
            if path.startswith("/typescan"):
                return True
                
            return False
        
        if not is_public_path(request.url.path):
            token = None
            auth_header = request.headers.get("Authorization")

            if auth_header and auth_header.startswith("Bearer "):
                token = auth_header.split("Bearer ")[-1]
            elif request.query_params.get("token"):
                token = request.query_params.get("token")
            
            if not token:
                return JSONResponse({"message": "Authorization header or token missing"}, status_code=401)
            try:
                payload = jwt.decode(token, config.JWT_SECRET, algorithms=[config.JWT_ALGORITHM])
                request.state.user = payload  # Attach token data to request state
            except jwt.ExpiredSignatureError:
                return JSONResponse({"message": "Token has expired"}, status_code=401)
            except jwt.DecodeError:
                return JSONResponse({"message": "Invalid token format"}, status_code=401)
            except jwt.InvalidTokenError:
                return JSONResponse({"message": "Invalid token"}, status_code=401)

        return await call_next(request)