import uuid
from langchain_core.stores import InMemoryBaseStore
from langchain_core.documents import Document
from langchain_community.vectorstores import Chroma
from langchain_community.embeddings import OllamaEmbeddings


class SimpleMultiVectorRetriever:
    def __init__(self, vectorstore, docstore, id_key):
        self.vectorstore = vectorstore
        self.docstore = docstore
        self.id_key = id_key

    def get_relevant_documents(self, query, k=4):
        results = self.vectorstore.similarity_search(query, k=k)
        doc_ids = [doc.metadata.get(self.id_key) for doc in results if self.id_key in doc.metadata]
        raw_docs = self.docstore.mget(doc_ids)
        return [doc for doc in raw_docs if doc is not None]


def multimodal_retriever(texts, text_summaries, tables, table_summaries, images, image_summaries):

    embedding_function = OllamaEmbeddings(
        model='all-minilm:22m',
        base_url='http://localhost:11434'
    )

    vectorstore = Chroma(
        collection_name='multi_modal_rag',
        embedding_function=embedding_function,
        persist_directory='./chroma_db'
    )

    store = InMemoryBaseStore()
    id_key = "doc_id"

    retriever = SimpleMultiVectorRetriever(
        vectorstore=vectorstore,
        docstore=store,
        id_key=id_key
    )

    # Adding Texts
    if texts and text_summaries:
        doc_ids = [str(uuid.uuid4()) for _ in texts]
        summary_texts = [
            Document(
                page_content=summary,
                metadata={id_key: doc_ids[i], 'doc_type': 'text', 'source_index': i}
            ) for i, summary in enumerate(text_summaries)
        ]
        retriever.vectorstore.add_documents(summary_texts)
        retriever.docstore.mset(list(zip(doc_ids, texts)))

    # Adding Tables
    if tables and table_summaries:
        table_ids = [str(uuid.uuid4()) for _ in tables]
        summary_tables = [
            Document(
                page_content=summary,
                metadata={id_key: table_ids[i], 'doc_type': 'table', 'source_index': i}
            ) for i, summary in enumerate(table_summaries)
        ]
        retriever.vectorstore.add_documents(summary_tables)
        retriever.docstore.mset(list(zip(table_ids, tables)))

    # Adding Images
    if images and image_summaries:
        img_ids = [str(uuid.uuid4()) for _ in images]
        summary_images = [
            Document(
                page_content=summary,
                metadata={id_key: img_ids[i], 'doc_type': 'image', 'source_index': i}
            ) for i, summary in enumerate(image_summaries)
        ]
        retriever.vectorstore.add_documents(summary_images)
        retriever.docstore.mset(list(zip(img_ids, images)))

    return retriever