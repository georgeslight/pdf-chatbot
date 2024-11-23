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
    allow_origins=["*"],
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
        context_texts = " ".join([result["text"] for result in results])

        if not results:
            return JSONResponse(content={"error": "No relevant chunks found."}, status_code=404)

        openai_response = openai.chat.completions.create(
            model=os.getenv("OPENAI_MODEL_NAME"),
            messages=[
                {"role": "system",
                 "content": "You are a helpful assistant for answering questions based on provided context."},
                {"role": "user", "content": f"Context: {context_texts}\n\nQuestion: {query.question}"}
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

        with open(file_location, "wb") as f:
            f.write(await file.read())

        messages.append(f"{file.filename} erfolgreich hochgeladen")

        try:
            indexer.start_index(file_location)
            messages.append(f"Indexierung abgeschlossen für {file.filename} und in ChromaDB gespeichert.")
        except Exception as e:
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
        collection.delete(ids=[
        "cd8ea739-762a-4a51-beba-2b839ec58ff4",
        "4fc8928f-839c-475c-b801-a631de70b330",
        "c66ece1d-17cc-4be9-8281-5001b0c8cf3a",
        "74fbeabc-9f05-4e02-a9cd-c03216bdfe24",
        "e9eb85af-4133-4364-9c52-9097e179841b",
        "375c97eb-162c-41dd-93f2-23a799706145",
        "b5e57e52-d28f-4b94-8045-ae62bc464556",
        "a3064740-b4df-434e-9adc-e97787da246c",
        "8ab1693b-5896-4908-9e47-bf3a220e7260",
        "41e6b1fc-fbf2-48df-96e1-7b8608dbd847",
        "eb083299-3810-4d2f-81dd-178db855bc15",
        "039535f0-22d6-4797-9cf0-df2e278c3233",
        "7e4b74ba-7c2e-442e-a633-5a7e332b92b1",
        "b0b71d20-a7a8-4951-9a80-61a109701e92",
        "9ed61b7f-6e13-4642-8fae-6661733256fa",
        "cf3bfa21-2c45-4217-affa-6acdb6f3da34",
        "d9322574-2e16-4982-96fd-7972cab82df8",
        "cce1ccce-caa6-464b-aaea-0e5dde32280d",
        "3d0f3db1-caa7-41fc-a076-f88ed51cf130",
        "1edda688-a6ce-4c60-a7f3-6fcfccfe899d",
        "ebae1860-4e9a-47ff-836a-b0a509478aeb",
        "4237d314-da7c-4be3-97d7-fc76a86839ac",
        "c16db595-d15b-4ade-a4ff-e95c057fc7cb",
        "de58712c-c284-4320-9ba6-1635d32c357f",
        "e667d975-1132-44e6-95b4-df046cfc793e",
        "ee51e025-3d55-42a8-84c1-14fdc2fb815c",
        "2408fee0-548b-4d49-8710-2cdb6622b013",
        "424b74d3-4834-4959-b7af-614aaa670ae2",
        "be21a7a2-200f-4dc8-b62e-b6d5dd87d6a6",
        "96272c15-e693-4297-8c20-dd5723376607",
        "9feb8ea9-ce70-46a9-b5bf-101c266912d0",
        "b13062ee-617b-495f-a0bc-7dfc6f3cfdb5"
    ])  # Safely access the 'ids' key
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