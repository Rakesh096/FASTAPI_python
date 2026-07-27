# FASTAPI_python

## Architectural Summary for Single-Instance

- Asynchronous Execution Stack: Leverages non-blocking async architecture (FastAPI, httpx, oracledb.connect_async, asyncssh) to maximise throughput on a single host.In-Memory.
- Optimized Token Cache: Because this runs as a single instance, we eliminate the complexity of an external Redis server. Instead, we use a thread-safe, high-performance in-memory cache directly inside the application state container to reuse the OAuth2 token until expiration.Resilient.
- Connection Pooling: Database connection limits are managed using an explicit Oracle Async Connection Pool initialized cleanly within the FastAPI application lifespan.
- Enterprise Security: Standardized on dynamic inbound API Key route validation, outbound OAuth2 client credentials token generation, and secure SSH Key authentication for Linux SFTP document uploads.

1. Configuration Layer (config.py)
2. Security & Token Caching Engine (security.py)
3. SFTP Storage Controller (storage.py)
4. Relational Database Interface (database.py)
5. Entry Point & Execution Routes (main.py)
>
    document_pipeline/
    │
    ├── config.py          # Application Configuration & Environment Mapping
    ├── security.py        # API Authentication & In-Memory OAuth2 Token Caching
    ├── storage.py         # SFTP Transfer Protocol OOP Client Layer
    ├── database.py        # Oracle Connection Pooling Lifecycle Manager
    ├── main.py            # FastAPI Application Entry Point and Routes
    └── requirements.txt   # Pin-point Package Dependencies


## Local Production Server Launch Command
Run the application using Uvicorn with a worker tuning strategy matched to your server cores:
`bashuvicorn main:app --host 0.0.0.0 --port 8000 --workers 4`

## Oracle DDL Script
Here is the production-grade Oracle SQL DDL script to create the required tracking table, along with an index and a sequence to optimize logging throughput.

```sql
-- 1. Create the sequence for automatic ID generation
CREATE SEQUENCE doc_registry_seq
    START WITH 1
    INCREMENT BY 1
    NOCACHE
    NOCYCLE;

-- 2. Create the main document pipeline registration table
CREATE TABLE doc_registry (
    id                 NUMBER DEFAULT doc_registry_seq.NEXTVAL,
    filename           VARCHAR2(255) NOT NULL,
    sftp_storage_path  VARCHAR2(1000) NOT NULL,
    doc_type           VARCHAR2(100),
    extract_val        VARCHAR2(4000), -- Using VARCHAR2 to store structured string data or numbers safely
    processing_status  VARCHAR2(50) DEFAULT 'PENDING' NOT NULL,
    created_at         TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP NOT NULL,
    updated_at         TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP NOT NULL,
    -- Constraints
    CONSTRAINT pk_doc_registry PRIMARY KEY (id),
    CONSTRAINT chk_processing_status CHECK (processing_status IN ('PENDING', 'PROCESSED', 'FAILED'))
);

-- 3. Create an index on the filename for high-speed tracking queries
CREATE INDEX idx_doc_reg_filename ON doc_registry (filename);

-- 4. Create an index on created_at for fast date-range filtering and auditing
CREATE INDEX idx_doc_reg_created ON doc_registry (created_at);

-- 5. Create a trigger to automatically update the 'updated_at' column on modifications
CREATE OR REPLACE TRIGGER trg_doc_registry_updated
BEFORE UPDATE ON doc_registry
FOR EACH ROW
BEGIN
    :NEW.updated_at := CURRENT_TIMESTAMP;
END;
/

```

- Script Execution HighlightsIdentity Sequence: Uses an explicit Oracle Sequence (doc_registry_seq) tied to the DEFAULT identity clause of the id column. This matches standard modern database practices and guarantees high-performance primary key increments.
- Storage Optimization: extract_val is defined as VARCHAR2(4000) to capture text or numbers gracefully. If your external OCR engine starts outputting complete raw JSON blobs in the future, you can swap this column's type to a modern native JSON format (supported natively in Oracle 19c and up).
- Index Configurations: Includes explicitly targeted indexes for filename and created_at fields. This ensures background cleanup scripts, dashboards, or tracking queries run in sub-milliseconds without triggering full-table scans.
