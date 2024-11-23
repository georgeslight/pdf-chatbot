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

@app.delete("/delete-by-filename")
async def delete_pdf():
    try:

        collection.delete(ids=["8b64f078-5cae-46d0-9664-6dd320e1fef7","783af3bc-ad8c-4cc1-ae25-4ebee352f0e5","c23f0385-ea0c-449b-afae-769721992541","4b5ebd7d-6903-4987-8025-1584d5fc7d71","418b0c2e-1817-4598-b070-46c3c2eb89ee","03bcf162-3736-49f7-835b-5ae6ef340cbe","eba42e1c-bcaa-4d6d-a857-d455bdc20154","387ecc72-9500-44ac-8da0-6adcebfffa8d","b92b37d6-e7a4-451b-b61a-5a7e9f675204","47c0fe63-7448-4c44-a614-d37ef9daa534","c491be08-f564-4c4d-a73a-a88c056d3f54","ed87a7b5-8586-4a6b-ab63-fbea95949ccf","7de29e3d-42f2-4f31-8b22-9fe6b512369e","7e175f42-4299-482f-b4cd-2137971d3f62","a55d18b4-693b-4188-995d-5eabc7fc3505","02b9eac5-d5d0-451f-84aa-44448686f64b","71d6379f-9826-4173-a6af-ad5847ebe6eb","3c9d010a-1099-4ee1-b495-7b9b8311721d","95d7aa9c-df00-4305-ad57-328f28009b87","cc806775-915e-4407-91e9-b34a8848e2f0","00f032de-30e4-4470-990a-89d3ab8e6e40","40c7d7f5-17b3-499e-9939-d505a5e8894e","111e2c19-b40e-4bf9-b03c-56f9cb80c4cb","4efd8df5-61d7-491d-a26b-7f50f7fa5e4c","45a7efff-04ae-44e4-8fff-16ce4df83743","9d98d857-8595-46b4-8e40-1a660181de18","1d21435a-d030-4bf2-9d69-f4bcf535e71d","ae644497-d567-416e-9cef-6deba43cac30","2f3e7bc8-d8b3-47f8-a504-ad291252605e","efa8392f-32b9-4e8f-bd71-52f35228bca1","d980d93c-d3ef-46b2-97cb-6be44dd42da2","1c5497c5-e8f0-4d4e-a57f-283d2ef402bd","088d3e78-0e3f-406d-a33f-40c23909fa68","6bb23033-2bb3-4c0f-9a87-f3dc43171546","00f09c2f-1d7a-486a-9323-ee04c18d5f8e","24dc7f6c-17af-419a-ac62-5bb5e8362d45","7d66492a-edb3-4847-bcc8-6e785bc52248","9992772a-8179-43e9-a242-3986fb7c6a0a","4a23934e-3359-4536-9c0e-b30877fedc18","36342c80-f397-4727-8dfa-efc5715179db","1044bc09-b818-4f33-94f5-865ab7f92ef9","10072278-b97f-476c-932e-23aadb86d604","d387d633-6847-4f5d-a7d7-c14c9038e9e1","05d32206-bd79-4b0c-9042-1d1fcda5a9cc","a3e25d0b-2f6d-458d-a7d4-bd658a31ca00","722f4384-b6a6-4d47-871b-74a3f3c92f7c","5b1475b6-e2e8-42f9-b54b-8a6db70d9aed","06f01f39-b951-494f-8f98-086810496ff7","4ff5d50f-bcab-44d8-af87-4c65304c8b40","7af9055c-2eb4-4b5f-bc51-c0c05af9192f","d5f198f1-bcf3-4906-ac93-4482ec2ca445","1cd0bd79-5752-41cd-a4df-6ccd88a28744","09ca8935-867f-427d-ba6e-2cad117bb672","05d23b23-b9e2-4c77-965e-f0b08e750568","14589abf-58bd-4a36-8f00-847a2a2e4379","5beb7368-c7ad-4f7b-b0c5-bd0ac79b6e94","c4de5792-cd43-4f09-bf33-59c2b68d7fa8","3e10356d-cd77-444b-99ca-003cbd47de2c","1b5a955c-3b23-4ddd-96ae-0dcf2d372cd3","78cf9261-edc3-4fcd-897d-1e3ed9d9bc4e","56b31d74-2c8e-4772-a261-e90c45995e2e","bd2c746d-ad5d-4dfc-abc9-fe1512845fdc","2ad18a5c-5c48-4ac5-9cda-1df796a82ae6","68a7d956-07d3-4571-bb65-0a3762c06934","f5042dcf-81dc-42f7-9529-f6f2e1abc869","fa634099-e23f-478f-bb41-63213b725d3b","f1b95e9a-e8a5-4a1b-b764-f01908b703d3","381ce886-f47d-45c1-992d-d1a8310489bc","8b1e0e8c-a14f-4782-8ded-1926706cc82d","5b1d2099-409e-47a0-82ba-fa2ac588547f","17f839b4-6800-4a47-8647-45af9e7b47c6","96a9fbe0-332e-4f5f-887c-679dcd13b7d7","4290789a-eeda-437b-9cc8-a71ad14e8e86","9d5bcb15-aa10-49f8-a025-80810e9c7904","a29c5f3e-6711-4eaa-b604-e3504946f18d","3c3f887b-b508-43c1-8bb8-fea0fe2fe70d","88356c7b-3960-48d7-89f1-318325229907","d508bac8-3bf1-41fd-abbc-fdbae51d29b8","7372277f-47bb-49eb-ac4b-23758de89663","701f70bd-ce60-4229-9617-4dbcedb4ee4a","041e1406-006f-4424-8a21-ffc00a1b3771","183260a4-7c7e-4acc-b172-ff246860182d","a486920f-aae4-46e7-91e0-9d879c11e54d","70281408-8cca-467c-8aea-a035dcdf6dab","3cf26926-d41e-44bb-8e3f-40a3071ab50f","703efb7c-e75b-41c1-8e71-6fc4295d7ac0","a45ba9d0-3e67-43d9-b68b-ee42564221fb","b43eb135-cbb5-427b-8ec8-6d6da5bfc4de","fa154bff-564c-4e42-bf92-4c7c8a683967","4b5df109-1e3c-47fd-bf6f-889b2befd296","c2ec2a44-1406-4a59-b06f-9d6448f73dc7","deaa925e-557c-4fc5-b421-6608648f3161","2c071c72-dfbe-444c-ba78-238bc94f9538","6fd66611-ef44-4fb0-b901-68eca3ee01d1","864da3cd-da12-489b-a992-171c5403e3f9","88979f4c-fc39-435e-966e-c183c196f25f","bfef215a-7fb9-4ddc-920c-43bdac6c248c","c07f0593-8c43-4c9a-94d5-2675c48d87cf","1a09605a-ea8f-4d03-86db-deeccae0e261","185c9a8d-0369-4a76-8acf-9db3d7459c63","42d4b40d-c455-495c-9187-0c8f9e82f6f1","f07b2163-f03b-4a35-b1f6-144c3314809f","800a5321-5722-432d-b3cb-a7db5c9bdb48","ad021193-4956-4a87-a439-ccb2e11693a2","644b52fc-18a6-4ab4-983b-c9e740f290c2","26176033-517d-4d4a-b885-1ad92c09146d","4c84f398-57a4-4507-abe4-6ec274fc4828","73e6bd92-195f-4eba-ab8b-3e40b12e94e3","878f39bd-330f-4361-b703-b565d970f2f8","3ad8459a-42a8-4a87-90f6-4d2e752ff463","9b268418-95c7-43c6-bf5f-87c1c6583421","060dd61c-1e8b-442b-876a-2ef7009c69e2","253ce85f-3ee0-4806-bb4b-574dbd8a08f1","732d8d2c-4af5-499b-a146-625c9c44649e","62e6c551-c114-42ea-9feb-6007884b7e17","3a0988c6-13c9-4b00-a208-72b47e6ebcb6","97138c5e-57bf-46ff-996e-d7d556430572","52111b16-3356-459d-ad3a-99ee213d560d","7fd4feff-6c92-4605-b83b-e0733125d749","0c431fea-3e3a-4d07-8e76-508a34fb7b65","b6201773-d6e3-48d0-ba93-dee7e6af3e0b","47986143-2ba6-47b0-a628-42ed7847a765","8a5f45ad-4478-4c28-aec5-11fb5b19f755","5c97a2c1-8891-4ac4-b85f-71ceb3b884b3","37c4fb3c-779b-4970-96ac-1286af008fb7","5a786dfe-2631-4308-8382-6e04d31eff47","c6b3ac10-6e5e-4cdc-9a83-b75b0d44ec0a","239bbc00-e0fd-4bac-a118-cfbe7c641668","043ab4a1-2a19-4130-ac8d-4f552c088a99","10b936c1-86c4-4cbd-9307-4b8ffd56140b","c27a5106-a050-40b4-b6a3-1cd96cb7fa24","012bc51d-3d42-442a-ab5c-9f3e99f6ccc5","31e58634-4c61-440a-a763-8ac171b24518","5102ca11-f30d-4ed5-b49a-4d19601a80cd","2747bf49-2545-497a-9146-9b02cec65d67","3fb9ffc6-de61-4db9-b303-f0d699991fe3","1bd49f50-de23-43b3-972f-b327b671ed83","d3bdc8f7-e91b-4d7a-aea6-a28ad616154a","c1bb27fb-5d48-497d-aa1c-7ee21e440c6e","dc81612e-da2a-45c0-b03b-bf765d1ad64c","3e5b8565-0551-4d44-8f9e-11323bb54c68","1285df58-c056-4568-9c39-fbcba030b0c3","26715023-91a8-48ff-925a-f87fd618f18f","bc893b6c-2b43-4292-8cf7-4b70f5db4fe4","65ae38b6-d424-470a-8be4-8d7efe59fb81","2f5d8e69-15c3-4958-8123-c54e539a4e24","cd5c8642-2a76-4ef9-bfa9-eebed4ea8b2d","7936e167-48cf-487c-85d9-aa0f99993e66","1b1d4839-9f89-4747-b21e-ffea5cad68f9","863a533b-3223-489a-b7de-29f5c809a231","226650bc-2257-40be-9d4a-1ec600366cac","36385e28-9712-4f3a-8999-dfa19c6e18e5","bfa0b3bd-3d17-407a-bdca-4eba6636aba1","5c47c806-e838-469e-bf14-5470302ddf54","4034e923-b280-430d-820b-90bbb877a7f6","ea6592f9-5add-4ebf-aeaa-f1882b852e41","8040cd99-0dc9-45e7-a7fb-8a7ac3bc8acb","649f09bb-490e-4d02-ba6d-1f11b861dda7","d0c7ee0d-ef90-4f86-b86c-9e0f8a5c2967","11764dd4-42ad-4a83-8251-a251b4edbc7b","4a95b37e-70ec-4c15-a66d-7a2d5364fcc7","606722da-253d-4ca3-82cf-a5ba57adf0dd","84c99d23-9ab5-406e-8430-7dd09985c592","da84a854-6e75-4db0-96f5-bc20e31b49b2","e3312351-7932-4946-a42e-c3e9c8e348a8","4e019ada-1d63-4ee4-aa48-02d7ea8ce897","0b6f7583-3f4b-43c4-8193-9062ff0050e9","59fd4cee-0412-4368-86a6-fced3bc4d15b","ce01f275-ba9d-4120-a030-67b1a1daff62","fd30ee05-c97e-4f1b-9c5b-fb9e223a4f2c","e7a8fa57-095d-4586-9e0f-05fe443ebed8","657c9c39-9dc1-42bc-8881-f3c7de70978b","5ca592f2-eaf3-4962-841e-53fee08ee08e","7c29ea56-c89b-40a5-8dac-07dcc448ec20","2e46beae-28aa-4d2f-9b62-12b603754900","97662313-1ab0-4820-9305-34675846c781","d6ed1b16-f390-4cd5-8708-81871ccf7efb","2c346365-8b3c-4bff-bf75-97ce0afac372","d0b70224-8422-4225-b1e2-69dcb98abc8c","e8e1bd37-be30-498c-a67f-78918bf13645","4f7fdebb-815e-4a95-befb-39ff2ccfe0f8","e94dc7a5-ebd7-4185-a170-1fb5010ba926","2b4a3a1c-42e2-4ccb-96f4-e9c35813aada","46d786ac-3660-4b06-9eb5-a97f189b41d8","adfbafbe-b15a-4f53-88ca-bcbecc17d6ae","7fccb142-0c50-42c0-a9aa-8fa602f47eec","e723dbc0-a00e-4d17-9c1e-1bfc6ac4f662","dd5b807d-532f-438a-aa8c-132aad369e14","96feeaa3-6605-415a-bec8-82e2d64d454b","c48b14fd-71fa-4e4a-ae0f-ebaa59c44e90","3c9b152b-9534-4180-ba37-bc1cee446392","e13fd931-09ec-4516-99d5-1038d2dada70","84422983-005e-4bce-b6fb-587c7bbcec05","e1d19aa6-ca61-46a2-ae17-160ca36a9d29","201a6689-2497-4a7e-8016-0679b29e8de7","d3ccd2db-e43b-4f99-b0c1-11250c882c2a","314f9014-794b-41b5-b1df-6929b0f6301f","534816b7-4abd-4f3e-86d3-2f148803f73f","0b519b7a-f24a-4ecc-a23c-54f01b8e2579","48c1a2b0-27b2-4db0-a6ee-8e1c50e4d659","e829c1b6-36c5-4568-bd82-f00636cf0fc9","8be58139-1ef6-48ba-9a61-7621316fee93","a12f18ec-2051-46f9-8bdd-b9ac38fdbc6f","024fb7d5-1742-4692-be5c-591d2e05bc95","01867d25-cf36-4f35-aa04-41c03a0cf2d3","c5a3f039-9495-493a-8420-cf89e3fe92c1","53aa42ea-7f87-465b-bae2-75614d2480c3","b477f3a2-7e37-4de6-b627-b7e1111bec7e","b7f95116-09ac-4098-bb97-bec191576d92","fb0ac041-6121-44f6-8a99-5d2c5fab5d67","ec0d940e-1e5c-4d53-87a2-c14348349859","52679cf4-beee-4fd6-b95f-3a77a6abe0a7","25355154-1a7f-4fce-99a4-133f860547a5","fb5fb868-fe23-4784-a3c5-23580f7218b8","a517e6cc-6c96-4e95-977d-b44076198306","e7fce9b2-5454-49bd-8cb7-e6c470ff8388","178e11d1-9cf7-467d-83b3-c924f3d280c6","78466ce2-1f61-400a-8eaf-ed1badd894d1","5bfe9ff2-56dc-40c2-813d-559f4e23a308","896707e1-d5f6-46da-b536-f8ffa6c02910","81101d86-1efa-4772-b1d8-9f8d470857b8","736c2246-df53-4f8f-9b86-6de71fd9d796","54ba3139-6772-41e6-87c9-73c2cf5c4669","edc5fdf7-2a70-435b-ac7b-bf688d8aaed7","f67e425c-14dc-440e-a095-162fa83fcad4","8e48b3db-9651-48f6-aefe-f4bb997863e2","dfa3100b-5f74-438a-811a-d2d3d2e556af","4de79e60-524c-419c-8616-54598c6f0b82","a596dee1-46aa-4640-8161-edc92a46ac12","0f583af4-d9ed-4869-9526-861265ae12e0","55dde52b-5ed8-4bfa-aa9c-1d8d0e8fe6e4","ebd95dd1-38b7-45b5-b298-a3d14e677755","b983c1ea-7a83-4543-ab26-e0195f379538","c6565a53-fc54-4ac6-a314-521b370a5e47","9cf64389-f07a-419b-ba37-b5a96c6b5979","8cc9c490-6802-4695-abd8-29b311c421cc","73a17638-8148-4451-bffe-6e052d718e24","2ac30de0-70de-4e1e-a8d4-8e683724e73d","9eb2bb53-8c69-4e0b-852c-607b1ae2241a","1dbc70c3-11cd-4956-a8ee-93f3051f10ea","54913a4e-1dcb-457e-aadf-e61ad7a9581b","92178c44-7fbf-4ebc-8da4-018124c86976","cd4e167f-65af-4ca6-aecc-4316aa1e3459","3ecfe3a1-8bbe-44c1-bd36-e9259b297d31","0231341d-5173-4748-93a1-f23e3a73defd","43486f98-3b4b-4437-80f7-a97478deff87","6758caff-ae41-4780-8da9-998f5f59b95d","74fc7fe5-2820-4282-9394-cb4e954fe56f","3734117e-9ef9-4351-b89b-7010860c0cc2","c52ce050-bda0-4939-9e89-051d8c9c4ae9","839298e1-3d6a-4625-992b-e56a372340cf","b2244fd7-f334-4ecc-9bf9-2d77b0771120","90f57833-3077-4def-9b8b-716b8f283836","b18e4e59-b1da-4d32-885b-4e7a3192fc03","7778bfa4-a3f0-4aed-b330-fcc8c5ba00df","3edc1ba6-08c4-45a0-b914-fa68647a29f5","a28dd2d2-73c3-4c22-944d-e911f1acad1f","26800ecc-371b-4453-a43d-34f0aa4f5938","0032bce3-a5db-4d79-959d-f03b134da7b3","ce8737b1-7e83-4076-8ea0-5df0bfccb9d9","680e3a14-5b58-4abe-ad95-122c477db9cc","8a28f3e8-41da-40cc-9dc4-9dccb25ec5e9","c32d38ba-fc46-4dda-8efe-e2877c1a98b3","5e8729e6-0e8e-4609-aa5f-95128e8775c0","0223ec35-e00e-41a1-94d9-5435575becd8","d20f9224-6a34-4296-98b6-2294e0726811","8522429f-b260-4406-9ee1-a5e550004977","c17d2776-e6c5-441c-9a0a-f38322854f57","b335ccc3-1b75-482a-9c3e-14ae88e5b8c9","f5bbec3a-89fd-4e2d-9f81-8009b3c021b8","068f27a2-9489-4b36-b547-22fcb0a3dcd6","5a7949d9-1cc4-4e8d-9a11-7bfc32d14798","ed66c1c8-1bd7-4738-8e10-667bbfa62087","1f16c999-4bf6-4e76-a676-a5c7a7524f93","418ed69a-b5d6-479a-84dd-50d133dcabb9","58d8eff7-09cb-46cc-a299-d1068d07c5c3","c9b5748e-aa91-4a38-9fd9-e31f5e7ed202","8b6f21e1-d456-4963-be35-42497f924180","a9fe2d87-12e6-4e1d-a00c-bb05a1b70689","a99c8c8d-4b1b-487a-b2f2-49ee1fc4e0ba","f01e7d06-ba1f-4e65-b352-463e85abf89a","d9f9b3ae-1f4e-4321-8e68-7fd4cff9da92","55710c7d-dcd7-44be-9d1e-d99e5ec8e4af","928e4b3c-23f3-4f72-ae2b-7464e69c7d38","979d1917-0fb9-42fb-85f1-8a8b45b0f92d","68dab4b8-f74a-4ed0-9788-0a05a86f907b","33623aac-6f59-468e-81a9-bcd5e979344b","bafe42a8-ae77-4a78-b050-09eae56c6158","6d3d210f-b659-4245-8a8b-3ecb3e9187ba","9140f41f-7fbb-4d72-8d9b-bdf0dbdd77fb","b4250d82-5346-4880-a1b7-bf8efb408475","746e9058-9f15-41de-8dd8-9e59a5e6bed2","7550feda-e538-441a-8b1d-0b8a92456917","0736a7b2-273d-4cfa-bbe2-4f4144c34ba3","a0d96626-8141-4835-98e0-95231cc0bc09","ad958be0-cb29-43e1-b800-74da4c041f56","fd56f90a-d4aa-4c51-b9f8-e23516d9747a","4c7bfe49-5c3c-4f63-8e45-cf9fe92f28a4"])

        return JSONResponse(content={"message": "All collections and data have been deleted successfully."})
    except Exception as e:
        print(f"Error deleting all data: {str(e)}")
        return JSONResponse(content={"error": str(e)}, status_code=500)
    #     data = collection.get(include=[IncludeEnum.metadatas])
    #     chunks_to_delete = [
    #         metadata["id"] for metadata in data["metadatas"]
    #         if metadata.get("file_name") == filename
    #     ]
    #     if not chunks_to_delete:
    #         return JSONResponse(content={"message": f"No chunks found for filename {filename}"}, status_code=404)
    #     collection.delete(ids=chunks_to_delete)
    #
    #     return JSONResponse(content={"message": f"Deleted all chunks related to {filename}"})
    # except Exception as e:
    #     print(f"Error deleting by filename: {str(e)}")
    #     return JSONResponse(content={"error": str(e)}, status_code=500)
