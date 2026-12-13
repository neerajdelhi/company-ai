from database import client, database, collection, embeddings


def main():
    print("\nTesting MongoDB...")
    print("MongoDB ping:", client.admin.command("ping"))
    print("Database:", database.name)
    print("Collection:", collection.name)
    print("Collections:", database.list_collection_names())
    print("Document count:", collection.count_documents({}))

    print("\nTesting Ollama embeddings...")
    vector = embeddings.embed_query("What is company AI?")
    print("Embedding generated successfully!")
    print("Vector dimensions:", len(vector))
    print("\nAll tests completed!")


if __name__ == "__main__":
    main()
