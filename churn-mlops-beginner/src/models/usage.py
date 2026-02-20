"""
Database models for API usage tracking.
"""

from sqlalchemy import create_engine, Column, String, Float, DateTime, Integer, Boolean
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from datetime import datetime
import os

# Database setup
db_path = os.path.join(os.path.dirname(__file__), '../../api_usage.db')
engine = create_engine(f'sqlite:///{db_path}')

Base = declarative_base()


class APIUsage(Base):
    """Track API usage per token."""
    
    __tablename__ = "api_usage"
    
    id = Column(Integer, primary_key=True)
    api_key = Column(String, index=True)
    user_name = Column(String)
    endpoint = Column(String)
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)
    latency = Column(Float)
    status_code = Column(Integer)
    input_hash = Column(String)  # Hash of input for privacy
    success = Column(Boolean, default=True)
    
    def __repr__(self):
        return f"<APIUsage {self.user_name} {self.endpoint} {self.status_code}>"


# Create tables
Base.metadata.create_all(engine)
SessionLocal = sessionmaker(bind=engine)


def get_db_session():
    """Get database session."""
    return SessionLocal()


def close_db_session(session):
    """Close database session."""
    session.close()
