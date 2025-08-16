from sqlalchemy import Column, Integer, String, DateTime, Text
from sqlalchemy.ext.declarative import declarative_base
from datetime import datetime

Base = declarative_base()

class Document(Base):
    __tablename__ = "documents"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(255))
    source = Column(String(100))  # e.g., "newsapi", "upload"
    url = Column(Text, nullable=True)
    checksum = Column(String(64), index=True)  # sha256 hash for dedup
    content = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)
