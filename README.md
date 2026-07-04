# pdf-chatbot

A RAG (retrieval-augmented generation) web app: upload PDFs, then chat with
them. Answers are generated strictly from the uploaded documents — no outside
knowledge.

## How it works

1. **Upload** — PDFs are split page-wise into chunks with LangChain's
   `PyPDFLoader`.
2. **Index** — chunks are embedded with OpenAI embeddings and stored in ChromaDB
   with per-page chunk IDs (`{file}_page_{n}`).
3. **Ask** — the question is embedded, the most relevant chunks are retrieved
   from ChromaDB, and OpenAI generates an answer constrained to that context.

## Stack

- **Backend**: Python, FastAPI, LangChain, OpenAI API
- **Vector store**: ChromaDB
- **Frontend**: React
- **Deployment**: Docker Compose or Kubernetes (`k8s/`: deployments + ingress)

## API

| Method | Path              | Description                        |
| ------ | ----------------- | ---------------------------------- |
| POST   | `/upload-pdf`     | Upload and index one or more PDFs  |
| POST   | `/ask`            | Ask a question about the documents |
| GET    | `/list-documents` | List indexed documents             |
| GET    | `/get_all`        | Dump all stored chunks             |
| DELETE | `/delete-all`     | Clear the vector store             |

## Run

Requires an OpenAI API key in `backend/.env`:

```
OPENAI_API_KEY=sk-...
```

With Docker:

```sh
docker compose up    # chromadb + backend + frontend
```

On a cluster:

```sh
kubectl apply -f k8s/
```

Local development:

```sh
cd backend && pip install -r requirements.txt && uvicorn main:app --reload
cd frontend && npm install && npm start
```
