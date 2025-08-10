import os
from typing import List
from langchain_community.document_loaders import PyPDFLoader
from langchain.prompts import PromptTemplate
from dotenv import load_dotenv
from google.auth import default
from google.auth.transport.requests import Request
import openai
from google.oauth2 import service_account
import requests

# Cargar variables de entorno
load_dotenv()

class PDFSummarizer:
    def __init__(self):
        # Imprimir información de depuración
        print("Configuración del proyecto:", os.getenv("GOOGLE_CLOUD_PROJECT"))
        print("Ubicación:", os.getenv("GOOGLE_CLOUD_LOCATION"))
        print("Ruta de credenciales:", os.getenv("GOOGLE_APPLICATION_CREDENTIALS"))
        
        # Inicializar credenciales
        credentials = service_account.Credentials.from_service_account_file(
            os.getenv("GOOGLE_APPLICATION_CREDENTIALS"),
            scopes=['https://www.googleapis.com/auth/cloud-platform']
        )
        
        # Obtener el token de acceso
        auth_req = Request()
        credentials.refresh(auth_req)
        self.access_token = credentials.token
        
        # Configurar el cliente de OpenAI
        self.client = openai.OpenAI(
            base_url=f"https://{os.getenv('GOOGLE_CLOUD_LOCATION')}-aiplatform.googleapis.com/v1/projects/{os.getenv('GOOGLE_CLOUD_PROJECT')}/locations/{os.getenv('GOOGLE_CLOUD_LOCATION')}/endpoints/openapi/chat/completions?",
            api_key=self.access_token
        )
        
        # Cargar el prompt desde el archivo YAML
        with open("prompt.yaml", "r") as f:
            self.prompt_template = f.read()
        
        # Crear el directorio de salida si no existe
        self.output_dir = "summaries"
        os.makedirs(self.output_dir, exist_ok=True)
    
    def process_pdf(self, pdf_path: str) -> str:
        """Procesa un PDF y genera un resumen."""
        try:
            # Cargar el PDF
            loader = PyPDFLoader(pdf_path)
            pages = loader.load()
            
            # Extraer el texto
            text = " ".join([page.page_content for page in pages])
            
            # Generar el resumen usando la API de chat completions
            response = self.client.chat.completions.create(
                model="meta/llama-3.1-405b-instruct-maas",
                messages=[
                    {"role": "system", "content": self.prompt_template},
                    {"role": "user", "content": text}
                ],
                temperature=0.7,
                max_tokens=1024
            )
            
            return response.choices[0].message.content
            
        except Exception as e:
            print(f"Error al procesar el PDF {pdf_path}: {str(e)}")
            return f"Error: {str(e)}"
    
    def process_directory(self, directory_path: str) -> List[str]:
        """Procesa solo los PDFs que no tienen resumen generado."""
        summaries = []
        processed_count = 0
        skipped_count = 0
        
        for filename in os.listdir(directory_path):
            if filename.endswith(".pdf"):
                # Verificar si ya existe el archivo de resumen
                output_path = os.path.join(
                    self.output_dir,
                    f"{os.path.splitext(filename)[0]}_summary.txt"
                )
                
                if os.path.exists(output_path):
                    print(f"Saltando {filename} (resumen ya existe)")
                    skipped_count += 1
                    continue
                
                print(f"Procesando archivo: {filename}")
                pdf_path = os.path.join(directory_path, filename)
                summary = self.process_pdf(pdf_path)
                
                # Guardar el resumen en un archivo
                with open(output_path, "w", encoding="utf-8") as f:
                    f.write(summary)
                
                summaries.append(summary)
                processed_count += 1
        
        print(f"Archivos procesados: {processed_count}")
        print(f"Archivos omitidos (ya tenían resumen): {skipped_count}")
        
        return summaries

if __name__ == "__main__":
    # Verificar que las variables de entorno estén configuradas
    required_vars = ["GOOGLE_CLOUD_PROJECT", "GOOGLE_CLOUD_LOCATION", "GOOGLE_APPLICATION_CREDENTIALS"]
    missing_vars = [var for var in required_vars if not os.getenv(var)]
    
    if missing_vars:
        print(f"Error: Faltan las siguientes variables de entorno: {', '.join(missing_vars)}")
        print("Por favor, asegúrate de que el archivo .env esté configurado correctamente.")
        exit(1)
    
    # Verificar que el archivo de credenciales existe
    credentials_path = os.getenv("GOOGLE_APPLICATION_CREDENTIALS")
    if not os.path.exists(credentials_path):
        print(f"Error: El archivo de credenciales no existe en {credentials_path}")
        exit(1)
    
    # Verificar el contenido del archivo de credenciales
    try:
        with open(credentials_path, "r") as f:
            creds = f.read()
            print("El archivo de credenciales existe y es legible")
    except Exception as e:
        print(f"Error al leer el archivo de credenciales: {str(e)}")
        exit(1)
    
    summarizer = PDFSummarizer()
    summaries = summarizer.process_directory("../pdfs1")
    print(f"Se generaron {len(summaries)} nuevos resúmenes exitosamente.") 