from pymongo import MongoClient



client = MongoClient(uri)

try:
    client.admin.command("ping")
    print("✅ Connected Successfully")
except Exception as e:
    print(e)