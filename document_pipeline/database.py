from fastapi import HTTPException
oracledb = __import__("oracledb")
from config import settings

class OracleDatabaseManager:
    def __init__(self):
        self.pool = None

    async def initialize_pool(self):
        """Asynchronously triggers pool creation on web application start."""
        if not self.pool:
            self.pool = await oracledb.create_pool_async(
                user=settings.DB_USER,
                password=settings.DB_PASSWORD,
                dsn=settings.DB_DSN,
                min=5,
                max=20,
                increment=2
            )

    async def log_metadata(self, filename: str, sftp_path: str, metadata: dict):
        """Borrows connection from active pool to commit parsed transaction parameters."""
        if not self.pool:
            raise HTTPException(status_code=500, detail="Database Connection Pool uninitialized.")

        try:
            async with self.pool.acquire() as connection:
                async with connection.cursor() as cursor:
                    insert_dml = """
                        INSERT INTO doc_registry (
                            filename, sftp_storage_path, doc_type, extract_val, processing_status
                        ) VALUES (:1, :2, :3, :4, :5)
                    """
                    await cursor.execute(
                        insert_dml,
                        (
                            filename,
                            sftp_path,
                            metadata.get("document_type", "Unknown"),
                            str(metadata.get("extracted_amount", "0")),
                            "PROCESSED"
                        )
                    )
                    await connection.commit()
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Oracle Transaction Engine Abort: {str(e)}")

    async def close_pool(self):
        if self.pool:
            await self.pool.close()

db_manager = OracleDatabaseManager()
