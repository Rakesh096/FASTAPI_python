import os
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    # App General Security
    APP_API_KEY: str = os.getenv("APP_API_KEY", "prod_secret_api_key_override")
    
    # Oracle Database Variables
    DB_USER: str = os.getenv("DB_USER", "system_user")
    DB_PASSWORD: str = os.getenv("DB_PASSWORD", "secure_db_password")
    DB_DSN: str = os.getenv("DB_DSN", "oracle-host:1521/XEPDB1")
    
    # Remote Outbound OCR OAuth2 Identifiers
    OAUTH_TOKEN_URL: str = os.getenv("OAUTH_TOKEN_URL", "https://provider.com")
    OCR_API_URL: str = os.getenv("OCR_API_URL", "https://provider.com")
    OAUTH_CLIENT_ID: str = os.getenv("OAUTH_CLIENT_ID", "client_id_placeholder")
    OAUTH_CLIENT_SECRET: str = os.getenv("OAUTH_CLIENT_SECRET", "client_secret_placeholder")
    
    # Linux SFTP Server Identifiers
    SFTP_HOST: str = os.getenv("SFTP_HOST", "sftp.linuxserver.internal")
    SFTP_USER: str = os.getenv("SFTP_USER", "sftp_automation_user")
    SSH_PRIVATE_KEY_PATH: str = os.getenv("SSH_PRIVATE_KEY_PATH", "/app/secrets/id_rsa")
    SFTP_REMOTE_DIR: str = os.getenv("SFTP_REMOTE_DIR", "/var/www/uploads")

settings = Settings()
