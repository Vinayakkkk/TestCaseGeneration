from langchain_ollama import OllamaLLM, OllamaEmbeddings
from LangChain_QA.config import MODEL_NAME, EMBEDDING_MODEL

def get_llm():
    return OllamaLLM(model=MODEL_NAME)

def get_embeddings():
    return OllamaEmbeddings(model=EMBEDDING_MODEL)
