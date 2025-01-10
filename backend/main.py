import os

import chromadb
import chromadb.utils.embedding_functions as embedding_functions
from chromadb.api.types import IncludeEnum
from fastapi import FastAPI, File, UploadFile
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from dotenv import load_dotenv
from fastapi.middleware.cors import CORSMiddleware
from indexer_helper import IndexerHelper
import openai
from contextlib import asynccontextmanager
import traceback

load_dotenv(override=True)

openai.api_key = os.getenv("OPENAI_API_KEY")
openai.api_type = os.getenv("OPENAI_API_TYPE", "openai")
cors_origins = os.getenv("ALLOW_ORIGINS_ADDRESS")

client = chromadb.HttpClient(host=os.getenv('CHROMA_HOST'), port=os.getenv('CHROMA_PORT'))  # ChromaDB service details

openai_ef = embedding_functions.OpenAIEmbeddingFunction(
                api_key=openai.api_key,
                model_name="text-embedding-ada-002")

collection = client.get_or_create_collection(name="my_collection",embedding_function=openai_ef)

indexer = IndexerHelper(collection=collection)


@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        indexer.load_existing_index()
        # Check if the ChromaDB collection is ready
        if indexer.collection:
            print("ChromaDB collection is ready at startup.")
        else:
            print("Error: ChromaDB collection not initialized. Please check your setup.")
        yield
    except Exception as e:
        print(f"Startup error: {str(e)}")


app = FastAPI(lifespan=lifespan)

# CORS middleware configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=[cors_origins],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class Query(BaseModel):
    question: str


@app.post("/ask")
async def ask_question(query: Query):
    try:
        results = indexer.get_relevant_chunks(query.question)

        if not results:
            # No relevant chunks found
            return JSONResponse(content={
                "answer": "I don't possess information about the given topic.",
                "used_chunks": []
            }, status_code=200)

        context_texts = " ".join([result["text"] for result in results])
        print(f"context: {context_texts}")
        openai_response = openai.chat.completions.create(
            model=os.getenv("OPENAI_MODEL_NAME"),
            messages=[
                {"role": "system",
                 "content": "You are a helpful assistant, that answers 'Users Question' based on the information provided in the 'Context'. Do not include any additional information outside of what is provided here."},
                {"role": "user", "content": f"Context: {context_texts}\n\nUser Question: {query.question}"}
            ],
            max_tokens=2000
        )

        answer_text = openai_response.choices[0].message.content.strip()

        return JSONResponse(content={
            "answer": answer_text,
            "used_chunks": results
        })
    except Exception as e:
        print("Error in /ask endpoint:", str(e))
        traceback.print_exc()  # Print the full traceback
        return JSONResponse(content={"error": str(e)}, status_code=500)


@app.post("/upload-pdf")
async def upload_pdf(files: list[UploadFile] = File(...)):
    messages = []
    for file in files:
        file_location = f"./RAG/data/documentation/{file.filename}"
        os.makedirs(os.path.dirname(file_location), exist_ok=True)

        try:
            with open(file_location, "wb") as f:
                f.write(await file.read())

            messages.append(f"{file.filename} erfolgreich hochgeladen")

            try:
                indexer.start_index(file_location)
                messages.append(f"Indexierung abgeschlossen für {file.filename} und in ChromaDB gespeichert.")
            except Exception as e:
                print(f"Failed to index file: {file.filename}. Error: {e}")
                messages.append(f"Fehler bei der Indexierung von {file.filename}: {str(e)}")
        except Exception as e:
            traceback.print_exc()
            messages.append(f"Fehler bei der Indexierung von {file.filename}: {str(e)}")

    return JSONResponse(content={"message": messages})

@app.get("/")
async def root():
    return {"message": "Welcome to the AI Chatbot API"}


@app.get("/list-documents")
async def list_documents():
    try:
        # Fetch metadata from the collection
        data = collection.get(include=[IncludeEnum.metadatas])

        # Extract unique filenames from metadata
        filenames = set(metadata["file_name"] for metadata in data["metadatas"] if "file_name" in metadata)

        return JSONResponse(content=list(filenames))
    except Exception as e:
        print(f"Error listing documents: {str(e)}")
        return JSONResponse(content={"error": str(e)}, status_code=500)

@app.delete("/delete-all")
async def delete_all():
    try:
        documents = collection.get(include=[IncludeEnum.documents, IncludeEnum.metadatas])
        ids = documents.get("ids", [])
        collection.delete(ids=ids)  # Safely access the 'ids' key
        return JSONResponse(content={"message": "All collections and data have been deleted successfully."})
    except Exception as e:
        print(f"Error deleting all data: {str(e)}")
        return JSONResponse(content={"error": str(e)}, status_code=500)

@app.get("/get_all")
async def get_all():
    try:
        documents = collection.get(include=[IncludeEnum.documents, IncludeEnum.metadatas])
        return JSONResponse(content=documents)
    except Exception as e:
        print(f"Error listing documents: {str(e)}")
    return JSONResponse(content={"error": str(e)}, status_code=500)