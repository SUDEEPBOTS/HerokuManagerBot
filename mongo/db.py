import logging
from motor.motor_asyncio import AsyncIOMotorClient
from config import MONGO_URI, DB_NAME

logger = logging.getLogger("HerokuBot.DB")

try:
    if MONGO_URI:
        mongo_client = AsyncIOMotorClient(MONGO_URI)
        db = mongo_client[DB_NAME]
        logger.info("Connected to MongoDB successfully!")
    else:
        mongo_client = None
        db = None
        logger.warning("MONGO_URI not set! Running in memory/mock mode until configured.")
except Exception as e:
    logger.error(f"Failed to connect to MongoDB: {e}")
    mongo_client = None
    db = None

def get_db():
    return db
