import chromadb
from sentence_transformers import SentenceTransformer

# 1. Load the exact same model we used to create the database
print("Loading model...")
model = SentenceTransformer('all-MiniLM-L6-v2')

# 2. Connect to the database
chroma_client = chromadb.PersistentClient(path="./chroma_db")
collection = chroma_client.get_collection(name="media_recommendations")

# 3. Take user input
print("\n=========================================")
query = input("What kind of vibe or story are you looking for?\n> ")

# 4. Turn the user's text into a mathematical vector
query_embedding = model.encode(query).tolist()

# The 4 types of media we have in our database
media_types = ["book", "film", "song", "poem"]

print("\nHere are your best matches across different media types:")

# 5. Search the database 4 separate times, filtering by the media type
for media in media_types:
    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=1,           
        where={"type": media}  
    )
    
    # 6. THE FIX: Check if ChromaDB actually found something before trying to print it
    if len(results["metadatas"][0]) > 0:
        # It found something! Safe to grab the metadata.
        metadata = results["metadatas"][0][0] 
        print("-------------------------")
        print(f"Type:    {metadata['type'].upper()}")
        print(f"Title:   {metadata['title']}")
        print(f"Creator: {metadata['creator']}")
    else:
        # It found nothing. Fail gracefully instead of crashing.
        print("-------------------------")
        print(f"Type:    {media.upper()}")
        print(f"Result:  Nothing for you rn.")

print("-------------------------\n")