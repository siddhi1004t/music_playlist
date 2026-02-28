from pymongo import MongoClient
import os
from dotenv import load_dotenv

load_dotenv()

MONGODB_URI = os.getenv("MONGODB_URI")
client = MongoClient(MONGODB_URI)
db = client["music_db"]

try:
    print("Connected to MongoDB successfully!")
    print("Collections in database:", db.list_collection_names())
except Exception as e:
    print("Error:", e)
