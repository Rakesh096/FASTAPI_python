import asyncssh
from fastapi import HTTPException
from config import settings

class SFTPStorageClient:
    def __init__(self):
        self.host = settings.SFTP_HOST
        self.user = settings.SFTP_USER
        self.key_path = settings.SSH_PRIVATE_KEY_PATH

    async def upload_file_async(self, file_name: str, file_bytes: bytes) -> str:
        """Initiates async connection to write file stream cleanly via SSH keys."""
        target_remote_path = f"{settings.SFTP_REMOTE_DIR}/{file_name}"
        
        try:
            ssh_key = asyncssh.import_private_key_file(self.key_path)
            
            async with asyncssh.connect(
                self.host, 
                username=self.user, 
                client_keys=[ssh_key], 
                known_hosts=None,
                login_timeout=15.0
            ) as conn:
                async with conn.start_sftp_client() as sftp:
                    async with sftp.open(target_remote_path, 'wb') as remote_file:
                        await remote_file.write(file_bytes)
                        
            return target_remote_path
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Linux SFTP Subsystem Failure: {str(e)}")
