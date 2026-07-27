import contextlib
import httpx
from fastapi import FastAPI, UploadFile, File, Depends, HTTPException
from security import security_engine
from storage import SFTPStorageClient
from database import db_manager

# Instantiating OOP functional components
sftp_client = SFTPStorageClient()

@contextlib.asynccontextmanager
async def app_lifespan(app: FastAPI):
    # Setup connection pools during application start
    await db_manager.initialize_pool()
    app.state.http_client = httpx.AsyncClient()
    yield
    # Cleanup pools cleanly on application shutdown
    await db_manager.close_pool()
    await app.state.http_client.aclose()

app = FastAPI(
    title="Single-Instance Document Pipeline API", 
    version="1.0.0", 
    lifespan=app_lifespan
)

@app.post("/api/v1/process-document", status_code=202)
async def process_document_pipeline(
    file: UploadFile = File(...),
    _auth: str = Depends(security_engine.verify_api_key)
):
    """
    Production-grade single-instance ingest pipeline executing modular components.
    """
    # Stream read incoming payload bytes
    file_bytes = await file.read()
    
    # 1. Async SFTP storage write via SSH Keys
    sftp_destination = await sftp_client.upload_file_async(file.filename, file_bytes)
    
    # 2. Extract OCR Engine data payload with Token Cache protection
    http_client: httpx.AsyncClient = app.state.http_client
    access_token = await security_engine.get_valid_oauth2_token(http_client)
    
    try:
        headers = {"Authorization": f"Bearer {access_token}"}
        form_multipart = {"document": (file.filename, file_bytes, file.content_type)}
        
        ocr_response = await http_client.post(
            settings.OCR_API_URL, 
            headers=headers, 
            files=form_multipart, 
            timeout=30.0
        )
        
        if ocr_response.status_code != 200:
            raise HTTPException(status_code=502, detail="External OCR Gateway metadata parsing exception.")
            
        extracted_metadata = ocr_response.json()
    except Exception as e:
        if isinstance(e, HTTPException): raise e
        raise HTTPException(status_code=500, detail=f"Downstream connection error: {str(e)}")

    # 3. Save telemetry data into Oracle utilizing global connection pool
    await db_manager.log_metadata(file.filename, sftp_destination, extracted_metadata)

    return {
        "tracking_id": file.filename,
        "sftp_uri": sftp_destination,
        "payload_extracted": extracted_metadata,
        "transaction_status": "COMMITTED"
    }
