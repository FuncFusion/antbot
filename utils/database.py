from settings import MONGO_URI
from pymongo import AsyncMongoClient


mongo_client = AsyncMongoClient(MONGO_URI).antbot
