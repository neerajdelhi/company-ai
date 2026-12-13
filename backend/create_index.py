from pymongo.operations import SearchIndexModel

from database import collection, embeddings

# Measure the real embedding dimension; do not guess it.
dimension = len(embeddings.embed_query("dimension check"))
print(f"Embedding dimension: {dimension}")

# NOTE: LangChain's MongoDBAtlasVectorSearch stores metadata fields
# flat at the top level of each document (source, department,
# access_level), NOT nested under metadata.*. Filter paths must
# therefore be the flat names, otherwise permission filters built on
# this index will never match a stored chunk.
index_definition = {
    "fields": [
        {
            "type": "vector",
            "path": "embedding",
            "numDimensions": dimension,
            "similarity": "cosine",
        },
        {"type": "filter", "path": "department"},
        {"type": "filter", "path": "access_level"},
    ]
}

index_model = SearchIndexModel(
    definition=index_definition,
    name="vector_index",
    type="vectorSearch",
)

existing = list(collection.list_search_indexes())
match = next((i for i in existing if i.get("name") == "vector_index"), None)
if match is not None:
    current_fields = (
        match.get("latestDefinition", {}).get("fields")
        or match.get("latestDefinitionVersion", {}).get("fields")
        or []
    )
    if current_fields == index_definition["fields"]:
        print("vector_index already exists with the correct definition.")
    else:
        print("Existing vector_index has an outdated definition; recreating it...")
        collection.drop_search_index("vector_index")
        result = collection.create_search_index(model=index_model)
        print("Vector index recreation requested:", result)
elif match is None:
    result = collection.create_search_index(model=index_model)
    print("Vector index creation requested:", result)

print("Current search indexes:", list(collection.list_search_indexes()))
