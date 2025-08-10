import os
from typing import List
from langchain_community.document_loaders import PyPDFLoader
from dotenv import load_dotenv
from google import genai
from google.genai import types

# Cargar variables de entorno
load_dotenv()

class PDFSummarizerGemini:
    def __init__(self):
        # Obtener la API key desde las variables de entorno
        api_key = os.getenv('GEMINI_API_KEY')
        if not api_key:
            raise ValueError("GEMINI_API_KEY no encontrada en las variables de entorno")
        
        # Configurar el cliente de Gemini usando API key
        self.client = genai.Client(api_key=api_key)
        
        # Definir el modelo a utilizar
        self.model_name = "gemini-2.5-pro"
        
        # Cargar el prompt desde el archivo YAML
        with open("prompt.yaml", "r") as f:
            self.prompt_template = f.read()
            
        # Crear el directorio de salida si no existe
        self.output_dir = "summaries2"
        os.makedirs(self.output_dir, exist_ok=True)
    
    def process_pdf(self, pdf_path: str) -> str:
        """Procesa un PDF y genera un resumen."""
        try:
            # Cargar el PDF
            loader = PyPDFLoader(pdf_path)
            pages = loader.load()
            
            # Extraer el texto
            text = " ".join([page.page_content for page in pages])
            
            # Preparar el contenido para la API de Gemini
            full_prompt = self.prompt_template + "\n\n" + text
            
            # Preparar los contenidos para la API
            contents = [
                types.Content(
                    role="user",
                    parts=[
                        types.Part.from_text(text=full_prompt),
                    ],
                ),
            ]
            
            # Generar el resumen usando streaming
            response_parts = []
            print(f"Generando resumen para {os.path.basename(pdf_path)}...")
            
            for chunk in self.client.models.generate_content_stream(
                model=self.model_name,
                contents=contents,
            ):
                if chunk.text:
                    response_parts.append(chunk.text)
                    # Opcional: descomentar para ver el streaming en tiempo real
                    # print(chunk.text, end="")
            
            # Unir todas las partes de la respuesta
            complete_response = "".join(response_parts)
            
            if not complete_response:
                print(f"Error al generar resumen para {pdf_path}: Respuesta vacía.")
                return "Error: No se pudo generar el resumen (respuesta vacía)."
                
            return complete_response
            
        except Exception as e:
            print(f"Error al procesar el PDF {pdf_path}: {str(e)}")
            # Imprimir detalles adicionales del error si están disponibles
            if hasattr(e, 'response'):
                print(f"Detalles de la respuesta del error: {e.response}")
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
    summarizer = PDFSummarizerGemini()
    # Usamos la carpeta de PDFs
    summaries = summarizer.process_directory("../pdfs1") 
    print(f"Se generaron {len(summaries)} nuevos resúmenes (Gemini) exitosamente.")