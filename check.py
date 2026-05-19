import chromadb

chroma_client = chromadb.PersistentClient(path="./chroma_db")
collection = chroma_client.get_collection(name="media_recommendations")

print(f"Total items in database: {collection.count()}")