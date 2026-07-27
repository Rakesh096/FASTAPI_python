import time
import httpx
from fastapi import HTTPException, Security
from fastapi.security import APIKeyHeader
from config import settings

class SecurityEngine:
    def __init__(self):
        self.api_key_header = APIKeyHeader(name="X-API-Key", auto_error=True)
        # Single instance in-memory token cache states
        self._oauth_token: str | None = None
        self._token_expires_at: float = 0.0

    async def verify_api_key(self, api_key: str = Security(None)) -> str:
        """Route Guard: Validates client authorization header for incoming requests."""
        if not api_key:
            raise HTTPException(status_code=403, detail="API Key header missing")
        if api_key != settings.APP_API_KEY:
            raise HTTPException(status_code=403, detail="Invalid application API Key")
        return api_key

    async def get_valid_oauth2_token(self, http_client: httpx.AsyncClient) -> str:
        """High-speed in-memory token management engine with a built-in safety window."""
        current_time = time.time()
        BUFFER_SECONDS = 60
        
        # Cache hit: verify token has outlived our safety processing timeline
        if self._oauth_token and (self._token_expires_at - current_time > BUFFER_SECONDS):
            return self._oauth_token

        # Cache miss or imminent expiration: Issue renewal
        payload = {
            "grant_type": "client_credentials",
            "client_id": settings.OAUTH_CLIENT_ID,
            "client_secret": settings.OAUTH_CLIENT_SECRET
        }
        
        try:
            response = await http_client.post(settings.OAUTH_TOKEN_URL, data=payload, timeout=10.0)
            if response.status_code != 200:
                raise HTTPException(status_code=502, detail="Identity provider token rejection.")
            
            token_data = response.json()
            self._oauth_token = token_data["access_token"]
            expires_in = token_data.get("expires_in", 3600)
            
            # Commit programmatic absolute deadline to memory state
            self._token_expires_at = current_time + expires_in
            return self._oauth_token
            
        except Exception as e:
            if isinstance(e, HTTPException): raise e
            raise HTTPException(status_code=502, detail=f"OAuth2 Identity provider timeout failure: {str(e)}")

security_engine = SecurityEngine()
