import hashlib
import hmac
import os
import secrets
from datetime import datetime, timedelta
from typing import Dict, List, Optional

from dotenv import find_dotenv, load_dotenv
from fastapi import FastAPI, Request, Depends, Header, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel
import uvicorn


from core.writing.block import BlockCategory
from core.parse_input import InputParser
from core.pipeline.generate import pipeline_generate
from utils.logger import Logger
import traceback


class Authenticator:
    """
    Authentication handler for the private server.
    Uses secure password hashing and session management.
    """
    authorized_users: Dict[str, tuple[str, str]] = {}
    active_sessions: Dict[str, Dict] = {}  # session_token -> {user_id, expires_at}

    database_file_path = "persistent_data/authenticator.csv"

    @classmethod
    def initialize(cls):
        """Initialize the authenticator with users from environment variables."""
        load_dotenv(find_dotenv())
        var = os.getenv("AUTHORIZED_USERS")
        if not var:
            raise ValueError("AUTHORIZED_USERS environment variable is not set.")

        users = var.split(",")
        for user_entry in users:
            user_parts = user_entry.strip().split(":")
            if len(user_parts) != 3:
                raise ValueError(f"Invalid user format: {user_entry}. Expected 'user_id:salt:hashed_password'.")
            user_id, salt, hashed_password = user_parts
            cls.authorized_users[user_id.strip()] = (salt.strip(), hashed_password.strip())

        try:
            with open(cls.database_file_path, 'r') as f:
                for line in f:
                    line = line.strip()
                    if not line:
                        continue
                    user_id, token, expires_at = line.split(',')
                    cls.active_sessions[token] = {
                        "user_id": user_id,
                        "expires_at": datetime.fromisoformat(expires_at),
                        "created_at": datetime.now()
                    }
        except FileNotFoundError:
            Logger.warning(f"Database file {cls.database_file_path} not found. Starting with an empty session store.")
        except Exception as e:
            Logger.error(f"Failed to read database file {cls.database_file_path}: {e}")

        Logger.info(f"Initialized {len(cls.authorized_users)} authorized users.")

    @classmethod
    def verify_password(cls, password: str, stored_salt: str, stored_hash: str) -> bool:
        """
        Verify a password against a stored hash.

        :param password: The password to verify
        :param stored_hash: The stored hash (salt:hash format)
        :return: True if password matches
        """
        compare_hash = hashlib.pbkdf2_hmac('sha256', password.encode('utf-8'), stored_salt.encode('utf-8'), 100000)
        return hmac.compare_digest(stored_hash, compare_hash.hex())

    @classmethod
    def generate_session_token(cls) -> str:
        """Generate a secure session token."""
        return secrets.token_urlsafe(32)

    @classmethod
    def create_session(cls, user_id: str) -> str:
        """
        Create a new session for the user.

        :param user_id: The user ID
        :return: Session token
        """
        token = cls.generate_session_token()
        expires_at = datetime.now() + timedelta(hours=72)  # 72 hour sessions

        cls.active_sessions[token] = {
            "user_id": user_id,
            "expires_at": expires_at,
            "created_at": datetime.now()
        }

        try:
            os.makedirs(os.path.dirname(cls.database_file_path), exist_ok=True)
            with open(cls.database_file_path, 'a') as f:
                f.write(f"{user_id},{token},{expires_at}\n")
        except Exception as e:
            Logger.error(f"Failed to write session to database file: {e}")

        Logger.info(f"Created session for user {user_id}")
        return token

    @classmethod
    def validate_session(cls, token: str) -> Optional[str]:
        """
        Validate a session token.

        :param token: The session token to validate
        :return: User ID if valid, None otherwise
        """
        if not token or token not in cls.active_sessions:
            return None

        session = cls.active_sessions[token]
        if datetime.now() > session["expires_at"]:
            # Session expired
            del cls.active_sessions[token]
            Logger.info(f"Expired session removed for user {session['user_id']}")
            return None

        return session["user_id"]

    @classmethod
    def revoke_session(cls, token: str) -> bool:
        """
        Revoke a session token.

        :param token: The session token to revoke
        :return: True if session was revoked
        """
        if token in cls.active_sessions:
            user_id = cls.active_sessions[token]["user_id"]
            del cls.active_sessions[token]
            Logger.info(f"Revoked session for user {user_id}")
            return True
        return False

    @classmethod
    def is_authorized(cls, user_id: str, password: str) -> bool:
        """
        Check if the user_id and password match the authorized users.

        :param user_id: The user ID to check
        :param password: The password to check
        :return: True if authorized, False otherwise
        """
        if user_id not in cls.authorized_users:
            Logger.warning(f"User {user_id} is not in authorized users list.")
            return False

        stored_salt, stored_hash = cls.authorized_users[user_id]
        if cls.verify_password(password, stored_salt, stored_hash):
            Logger.info(f"User {user_id} successfully authenticated.")
            return True
        else:
            Logger.warning(f"User {user_id} provided incorrect password.")
            return False

Authenticator.initialize()
app = FastAPI(title="ScriptGen API", docs_url="/docs")

# -----------------------------
# Pydantic Models
# -----------------------------

class AuthRequest(BaseModel):
    user_id: str
    password: str

class AuthResponse(BaseModel):
    success: bool
    session_token: str
    expires_in: int

class ScriptGenerationRequest(BaseModel):
    general_theme: str
    subject: str
    keywords: Optional[List[str]] = []
    user_sources: Optional[List[str]] = []
    style_prompt: Optional[str] = "ENTERTAINING"
    style_platform: Optional[str] = "YOUTUBE_SHORTS"
    target_audience: Optional[str] = "GENERAL"
    target_duration: Optional[str] = "MEDIUM"
    architecture: Optional[List[str]] = None

# -----------------------------
# Dependencies
# -----------------------------

async def get_user_id_from_token(authorization: Optional[str] = Header(None)) -> str:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Authorization header required")
    token = authorization.split(" ", 1)[1]
    user_id = Authenticator.validate_session(token)
    if not user_id:
        raise HTTPException(status_code=401, detail="Invalid or expired session token")
    return user_id

# -----------------------------
# Routes
# -----------------------------

@app.get("/health")
async def health_check():
    Logger.info("Health check endpoint called.")
    return {"status": "healthy", "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")}


@app.post("/auth", response_model=AuthResponse)
async def authenticate(auth: AuthRequest):
    if Authenticator.is_authorized(auth.user_id, auth.password):
        Logger.info(f"User {auth.user_id} authenticated successfully.")
        session_token = Authenticator.create_session(auth.user_id)
        return {
            "success": True,
            "session_token": session_token,
            "expires_in": 86400
        }
    Logger.warning(f"Authentication failed for user {auth.user_id}.")
    raise HTTPException(status_code=401, detail="Invalid credentials")


@app.post("/logout")
async def logout(authorization: Optional[str] = Header(None)):
    if not authorization or not authorization.startswith("Bearer "):
        Logger.warning("Logout attempted without authorization header.")
        raise HTTPException(status_code=401, detail="Authorization header required")
    token = authorization.split(" ", 1)[1]
    if Authenticator.revoke_session(token):
        Logger.info(f"Session revoked for token: {token}")
        return {"success": True, "message": "Session revoked"}
    raise HTTPException(status_code=401, detail="Invalid session token")


@app.post("/generate")
async def generate_script(
    request_data: ScriptGenerationRequest,
    user_id: str = Depends(get_user_id_from_token)
):
    try:
        Logger.info(f"User {user_id} requested script for theme: {request_data.general_theme}")
        script_input = InputParser.parse_script_input(
            general_theme=request_data.general_theme,
            subject=request_data.subject,
            keywords=request_data.keywords or [],
            user_sources=request_data.user_sources or [],
            style_prompt=request_data.style_prompt,
            style_platform=request_data.style_platform,
            target_audience=request_data.target_audience,
            target_duration=request_data.target_duration,
            architecture=request_data.architecture or [BlockCategory.HOOK.name, BlockCategory.FACTS.name, BlockCategory.CONCLUSION.name]
        )
        Logger.debug(f"Parsed script input: {script_input}")
        if not script_input:
            raise ValueError("Invalid script input parameters")

        try:
            Logger.info(f"Starting script generation for user {user_id}")
            script_result = await pipeline_generate(script_input)
        except Exception as e:
            Logger.error(f"Script generation failed for user {user_id}: {str(e)}")
            traceback.print_exc()
            raise HTTPException(status_code=500, detail="Script generation failed")

        return {
            "success": True,
            "script": script_result,
            "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "user_id": user_id
        }

    except ValueError as ve:
        Logger.error(f"Validation error: {str(ve)}")
        Logger.error(f"Traceback: {traceback.format_exc()}")
        raise HTTPException(status_code=400, detail=f"Validation error: {str(ve)}")
    except Exception as e:
        Logger.error(f"Script generation error: {str(e)}")
        Logger.error(f"Traceback: {traceback.format_exc()}")
        raise HTTPException(status_code=500, detail="Script generation failed")

# -----------------------------
# Custom Error Handlers
# -----------------------------

@app.exception_handler(404)
async def not_found_handler(request: Request, exc):
    return JSONResponse(status_code=404, content={"error": "Endpoint not found"})

@app.exception_handler(405)
async def method_not_allowed_handler(request: Request, exc):
    return JSONResponse(status_code=405, content={"error": "Method not allowed"})

@app.exception_handler(500)
async def internal_server_error_handler(request: Request, exc):
    Logger.error(f"Internal server error: {str(exc)}")
    return JSONResponse(status_code=500, content={"error": "Internal server error"})

# -----------------------------
# Uvicorn Launch (Optional)
# -----------------------------

def run_server():
    Logger.info("Starting FastAPI server with Uvicorn")
    uvicorn.run(
        "main:app",  # assumes filename is main.py
        host=os.getenv("COMPUTATIONAL_SERVER_NAME", "localhost"),
        port=int(os.getenv("COMPUTATIONAL_SERVER_PORT", 5000)),
        log_level="info",
        access_log=True,
        server_header=False,
        date_header=False
    )

if __name__ == "__main__":
    load_dotenv(find_dotenv())
    run_server()
