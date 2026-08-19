from pymongo import MongoClient

uri = "mongodb+srv://tejasshitole126_db_user:Shasta1219@comai-user.x82r1fw.mongodb.net/?appName=comai-user"


client = MongoClient(uri)

try:
    client.admin.command("ping")
    print("✅ Connected Successfully")
except Exception as e:
    print(e)