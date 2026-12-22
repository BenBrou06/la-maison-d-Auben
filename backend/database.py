import os
from pathlib import Path
from dotenv import load_dotenv
from motor.motor_asyncio import AsyncIOMotorClient
from local_demo_config import local_demo_enabled, validate_local_demo

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / ".env")

if local_demo_enabled():
    validate_local_demo()

mongo_url = os.environ["MONGO_URL"]
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ["DB_NAME"]]
