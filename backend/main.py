from fastapi import FastAPI, UploadFile, File, Depends, HTTPException
from sqlalchemy.orm import Session
from db import engine, get_db
from models import Base, Document
import hashlib
import os
import requests
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Create FastAPI app
app = FastAPI(title="Autonomous AI Worker API")

# Create tables in DB
Base.metadata.create_all(bind=engine)

# --- ROOT ENDPOINT ---
@app.get("/")
def read_root():
    return {"message": "Backend is running!"}

# --- FILE UPLOAD ENDPOINT ---
@app.post("/upload")
async def upload_file(file: UploadFile = File(...), db: Session = Depends(get_db)):
    # Read file content
    content = await file.read()

    # Create checksum for deduplication
    checksum = hashlib.sha256(content).hexdigest()

    # Check if file already exists
    existing = db.query(Document).filter_by(checksum=checksum).first()
    if existing:
        raise HTTPException(status_code=400, detail="File already uploaded")

    # Store in DB
    doc = Document(
        title=file.filename,
        source="upload",
        checksum=checksum,
        content=content.decode(errors="ignore")
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)

    return {"message": "File uploaded successfully", "doc_id": doc.id}

# --- NEWSAPI INGESTION ENDPOINT ---
NEWSAPI_KEY = os.getenv("NEWSAPI_KEY")

@app.post("/ingest/news")
def ingest_news(query: str, db: Session = Depends(get_db)):
    if not NEWSAPI_KEY:
        raise HTTPException(status_code=500, detail="NEWSAPI_KEY not set in .env")

    url = f"https://newsapi.org/v2/everything?q={query}&apiKey={NEWSAPI_KEY}"
    resp = requests.get(url)

    if resp.status_code != 200:
        raise HTTPException(status_code=500, detail="Failed to fetch news")

    articles = resp.json().get("articles", [])
    added = 0

    for art in articles:
        content = art.get("content") or ""
        if not content:
            continue

        checksum = hashlib.sha256(content.encode()).hexdigest()
        if not db.query(Document).filter_by(checksum=checksum).first():
            doc = Document(
                title=art.get("title"),
                source="newsapi",
                url=art.get("url"),
                checksum=checksum,
                content=content
            )
            db.add(doc)
            added += 1

    db.commit()
    return {"message": f"Added {added} new articles"}
