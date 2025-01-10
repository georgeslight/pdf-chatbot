import os
import uuid

from langchain_community.document_loaders import PyPDFLoader


class IndexerHelper:
    def __init__(self, collection):
        self.data_path = "./RAG/data/documentation/"
        self.collection = collection

    def start_index(self, file_path):
        """
        Indexes a single PDF document by splitting it into chunks, creating embeddings, and storing them in ChromaDB.
        """
        try:
            # Load and split a single PDF file into chunks
            loader = PyPDFLoader(file_path)
            pages = loader.load_and_split()

            if not pages:
                raise ValueError(f"No pages found in the file: {file_path}")

            indexed_chunks = []  # List to store indexed chunks for response

            # Process and add each page chunk to the ChromaDB collection
            for page in pages:
                file_name =  os.path.basename(file_path)
                page_number = page.metadata.get("page", 1) if page.metadata else 1
                chunk_id = f"{file_name}_page_{page_number}"

                # Update the metadata for the chunk
                metadata = {
                    "file_name": file_name,
                    "page_number": page_number,
                    "chunk_id": chunk_id
                }

                # Generate a unique ID for the document
                unique_id = str(uuid.uuid4())

                print(f"Indexing chunk: {metadata.get('chunk_id')}, for file: {metadata.get('file_name')}")

                # Add the document text and metadata to ChromaDB
                self.collection.add(
                    ids=[unique_id],
                    documents=[page.page_content],  # Use page.page_content to pass the text content
                    metadatas=[metadata]  # Pass metadata explicitly
                )

                # Store indexed chunk information for feedback
                indexed_chunks.append({
                    "id": unique_id,
                    "text": page.page_content,
                    "metadata": metadata
                })

            print("Indexing completed and documents stored in ChromaDB.")
            return indexed_chunks

        except Exception as exc:
            print("Failed to index documents:", str(exc))
        raise  # Re-raise the exception for upstream handling


    def get_relevant_chunks(self, query_text):
        if not self.collection:
            print("ChromaDB collection not set. Please ensure it is initialized.")
            return []

        try:
            # Query ChromaDB for the top relevant chunks based on similarity to the query embedding
            results = self.collection.query(
                query_texts=[query_text],
                n_results=5
            )

            relevant_chunks = []

            for doc_list, meta_list in zip(results["documents"], results["metadatas"]):
                # For each document-metadata pair, create the relevant chunk dictionary
                for text, metadata in zip(doc_list, meta_list):
                    relevant_chunks.append({
                        "text": text,
                        "file_name": metadata.get("file_name"),
                        "page_number": metadata.get("page_number"),
                        "chunk_id": metadata.get("chunk_id")
                    })

            print(f"relevant_chunks: {relevant_chunks}")
            return relevant_chunks
        except Exception as e:
            print(f"Error retrieving relevant chunks: {e}")
            return []

    def load_existing_index(self):
        """
        Loops through all files in the data_path and indexes each one.
        """
        if not os.path.exists(self.data_path) or not os.listdir(self.data_path):
            print(f"The directory {self.data_path} is empty or does not exist. Skipping indexing.")
            return []

        indexed_files = []
        for filename in os.listdir(self.data_path):
            file_path = os.path.join(self.data_path, filename)
            if os.path.isfile(file_path) and filename.endswith(".pdf"):
                print(f"Indexing file: {filename}")
                indexed_chunks = self.start_index(file_path)
                indexed_files.extend(indexed_chunks)
        return indexed_files
