"""
Script para almacenar la ley en una base de datos vectorial usando ChromaDB.
"""

import os
from langchain_community.document_loaders import PyPDFLoader
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_community.vectorstores import Chroma
from langchain_openai import OpenAIEmbeddings
import tiktoken
import json
from dotenv import load_dotenv

# Cargar variables de entorno
load_dotenv()

# Configuración
DB_DIR = "chroma_db"
LEY_FILE = "LEY-19628.pdf"
COLLECTION_NAME = "law_documents"

# Configuración del splitter
text_splitter = RecursiveCharacterTextSplitter(
    chunk_size=1000,
    chunk_overlap=200,
    length_function=len,
    is_separator_regex=False,
)

def load_and_split_document(file_path):
    """Carga y divide el documento en chunks"""
    try:
        loader = PyPDFLoader(file_path)
        pages = loader.load()
        
        # Combinar todas las páginas en un solo documento
        full_text = "\n".join([page.page_content for page in pages])
        
        # Dividir el texto en chunks
        chunks = text_splitter.split_text(full_text)
        
        return chunks, len(pages)
    except Exception as e:
        print(f"Error procesando {file_path}: {str(e)}")
        return [], 0

def process_document():
    """Procesa la ley y la guarda en la base de datos ChromaDB"""
    # Crear directorio para la base de datos si no existe
    if not os.path.exists(DB_DIR):
        os.makedirs(DB_DIR)
    
    # Inicializar embeddings con el modelo text-embedding-3-large
    embeddings = OpenAIEmbeddings(
        model="text-embedding-3-large",
        openai_api_key=os.getenv("OPENAI_API_KEY")
    )
    
    print(f"Procesando la ley: {LEY_FILE}")
    
    # Lista para almacenar todos los chunks y metadatos
    all_chunks = []
    all_metadatas = []
    
    # Cargar y dividir el documento
    chunks, num_pages = load_and_split_document(LEY_FILE)
    
    if chunks:
        # Agregar metadatos para cada chunk
        for j, chunk in enumerate(chunks):
            all_chunks.append(chunk)
            all_metadatas.append({
                "source": LEY_FILE,
                "page": j,
                "total_pages": num_pages
            })
        
        print(f"✓ {LEY_FILE}: {len(chunks)} chunks, {num_pages} páginas")
    else:
        print(f"✗ {LEY_FILE}: No se pudo procesar")
    
    if all_chunks:
        print("\nCreando base de datos vectorial ChromaDB...")
        db = Chroma.from_texts(
            texts=all_chunks,
            embedding=embeddings,
            metadatas=all_metadatas,
            persist_directory=DB_DIR,
            collection_name=COLLECTION_NAME
        )
        print(f"\nBase de datos guardada en: {DB_DIR}")
        print(f"Total de chunks procesados: {len(all_chunks)}")
    else:
        print("\nNo se pudo crear la base de datos: no hay chunks para procesar")

def query_database(query, n_results=5):
    """Realiza una búsqueda en la base de datos ChromaDB"""
    try:
        embeddings = OpenAIEmbeddings(
            model="text-embedding-3-large",
            openai_api_key=os.getenv("OPENAI_API_KEY")
        )
        db = Chroma(
            persist_directory=DB_DIR,
            embedding_function=embeddings,
            collection_name=COLLECTION_NAME
        )
        results = db.similarity_search_with_score(query, k=n_results)
        print(f"Resultados para la consulta: '{query}'")
        print("=" * 50)
        for i, (doc, score) in enumerate(results, 1):
            print(f"\nResultado {i}:")
            print(f"Página: {doc.metadata['page']}")
            print(f"Score coseno: {score:.4f}")
            print(f"\n{doc.page_content}")
            print("-" * 50)
    except Exception as e:
        print(f"Error al realizar la búsqueda: {str(e)}")

if __name__ == "__main__":
    # Procesar la ley
    process_document()