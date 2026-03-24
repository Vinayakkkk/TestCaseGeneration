from langchain_astradb import AstraDBVectorStore
from langchain_core.documents import Document
from LangChain_QA.config import ASTRA_DB_ENDPOINT, ASTRA_DB_TOKEN, ASTRA_DB_COLLECTION


def create_vectorstore(docs, embeddings):
    """Create Astra DB vector store with documents"""
    print(f"\n📦 Creating Astra DB Vector Store...")
    
    try:
        # Create AstraDB vector store
        vector_store = AstraDBVectorStore(
            collection_name=ASTRA_DB_COLLECTION,
            embedding=embeddings,
            token=ASTRA_DB_TOKEN,
            api_endpoint=ASTRA_DB_ENDPOINT
        )
        
        # Add documents to the vector store
        print(f"📝 Adding {len(docs)} documents to Astra DB...")
        docids = vector_store.add_documents(docs)
        print(f"✅ Successfully added {len(docids)} documents to Astra DB collection '{ASTRA_DB_COLLECTION}'")
        
        return vector_store
    except Exception as e:
        print(f"❌ Error creating Astra DB vector store: {str(e)}")
        raise


def get_retriever(db, top_k):
    """Get retriever from Astra DB vector store"""
    return db.as_retriever(search_kwargs={"k": top_k})
