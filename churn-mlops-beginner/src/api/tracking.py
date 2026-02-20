"""
Utility module for tracking API usage and logging.
"""

import logging
import hashlib
import json
import time
from datetime import datetime, timedelta
from typing import Dict, Optional
from sqlalchemy import func

# Configure logging
log_path = 'api_logs.log'
logging.basicConfig(
    filename=log_path,
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def hash_input(data: dict) -> str:
    """Create anonymized hash of input data for privacy."""
    try:
        json_str = json.dumps(data, sort_keys=True)
        return hashlib.sha256(json_str.encode()).hexdigest()[:16]
    except Exception as e:
        logger.warning(f"Could not hash input: {e}")
        return "unknown"


def log_api_call(user_name: str, api_key: str, endpoint: str, message: str):
    """Log API call to file."""
    masked_key = f"{api_key[:8]}..." if len(api_key) > 8 else api_key
    log_message = f"User: {user_name} | Key: {masked_key} | Endpoint: {endpoint} | {message}"
    logger.info(log_message)
    print(f"✓ Logged: {log_message}")


def log_success(user_name: str, api_key: str, endpoint: str, latency: float, prediction: str = None):
    """Log successful API call."""
    msg = f"SUCCESS | Latency: {latency:.4f}s"
    if prediction:
        msg += f" | Prediction: {prediction}"
    log_api_call(user_name, api_key, endpoint, msg)


def log_error(user_name: str, api_key: str, endpoint: str, error: str):
    """Log failed API call."""
    msg = f"ERROR | {error}"
    log_api_call(user_name, api_key, endpoint, msg)
    logger.error(msg)


def log_quota_warning(user_name: str, api_key: str, remaining: int):
    """Log quota warning."""
    msg = f"QUOTA WARNING | Remaining calls today: {remaining}"
    masked_key = f"{api_key[:8]}..." if len(api_key) > 8 else api_key
    logger.warning(f"User: {user_name} | Key: {masked_key} | {msg}")


def get_quota_status(db_session, api_key: str, limits: Dict[str, int]) -> Dict:
    """Get quota status for API key."""
    from src.models.usage import APIUsage
    
    # Count calls today
    today = datetime.utcnow().replace(hour=0, minute=0, second=0)
    calls_today = db_session.query(func.count(APIUsage.id)).filter(
        APIUsage.api_key == api_key,
        APIUsage.timestamp >= today,
        APIUsage.success == True
    ).scalar() or 0
    
    # Count calls this month
    month_start = datetime.utcnow().replace(day=1, hour=0, minute=0, second=0)
    calls_month = db_session.query(func.count(APIUsage.id)).filter(
        APIUsage.api_key == api_key,
        APIUsage.timestamp >= month_start,
        APIUsage.success == True
    ).scalar() or 0
    
    daily_limit = limits.get("daily", 100)
    monthly_limit = limits.get("monthly", 10000)
    
    return {
        "daily_used": calls_today,
        "daily_limit": daily_limit,
        "daily_remaining": max(0, daily_limit - calls_today),
        "monthly_used": calls_month,
        "monthly_limit": monthly_limit,
        "monthly_remaining": max(0, monthly_limit - calls_month),
        "daily_exceeded": calls_today >= daily_limit,
        "monthly_exceeded": calls_month >= monthly_limit
    }


def record_api_usage(db_session, api_key: str, user_name: str, endpoint: str, 
                    latency: float, status_code: int, input_data: dict = None, 
                    success: bool = True):
    """Record API usage to database."""
    from src.models.usage import APIUsage
    
    try:
        usage_record = APIUsage(
            api_key=api_key,
            user_name=user_name,
            endpoint=endpoint,
            latency=latency,
            status_code=status_code,
            input_hash=hash_input(input_data) if input_data else "none",
            success=success
        )
        db_session.add(usage_record)
        db_session.commit()
        print(f"✓ Recorded usage: {user_name} {endpoint} ({status_code})")
    except Exception as e:
        logger.error(f"Failed to record usage: {e}")
        db_session.rollback()


def get_usage_stats(db_session, days: int = 7) -> Dict:
    """Get usage statistics for the last N days."""
    from src.models.usage import APIUsage
    
    cutoff_date = datetime.utcnow() - timedelta(days=days)
    
    # Total calls
    total_calls = db_session.query(func.count(APIUsage.id)).filter(
        APIUsage.timestamp >= cutoff_date
    ).scalar() or 0
    
    # Calls per user
    calls_per_user = db_session.query(
        APIUsage.user_name,
        func.count(APIUsage.id).label('count')
    ).filter(
        APIUsage.timestamp >= cutoff_date
    ).group_by(APIUsage.user_name).all()
    
    # Success rate
    successful = db_session.query(func.count(APIUsage.id)).filter(
        APIUsage.timestamp >= cutoff_date,
        APIUsage.success == True
    ).scalar() or 0
    
    success_rate = (successful / total_calls * 100) if total_calls > 0 else 0
    
    # Average latency
    avg_latency = db_session.query(func.avg(APIUsage.latency)).filter(
        APIUsage.timestamp >= cutoff_date
    ).scalar() or 0
    
    return {
        "total_calls": total_calls,
        "success_rate": round(success_rate, 2),
        "avg_latency_ms": round(avg_latency * 1000, 2),
        "calls_per_user": {user: count for user, count in calls_per_user}
    }


if __name__ == "__main__":
    # Test logging
    log_api_call("TestUser", "test-key-12345", "/predict", "Test message")
    print("Logging configured successfully!")
