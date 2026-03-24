from langchain_text_splitters import RecursiveCharacterTextSplitter
from LangChain_QA.config import CHUNK_SIZE, CHUNK_OVERLAP


def split_docs(documents):
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE,
        chunk_overlap=CHUNK_OVERLAP,
        separators=["\n\n", "\n", ". ", " ", ""]  # Split on logical boundaries first
    )
    return splitter.split_documents(documents)
