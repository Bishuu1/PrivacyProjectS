import tiktoken
import sys
import os
from PyPDF2 import PdfReader
import json
from datetime import datetime

def extract_text_from_pdf(pdf_path):
    try:
        print(f"Procesando: {pdf_path}")
        reader = PdfReader(pdf_path)
        num_pages = len(reader.pages)
        text = ""
        for i, page in enumerate(reader.pages):
            page_text = page.extract_text()
            text += page_text
        return text, num_pages
    except Exception as e:
        print(f"Error al procesar {pdf_path}: {str(e)}")
        return None, 0

def count_tokens(file_path):
    try:
        # Cargar el codificador para el modelo GPT-4
        encoding = tiktoken.get_encoding("cl100k_base")
        
        # Extraer texto del PDF
        text, num_pages = extract_text_from_pdf(file_path)
        if text is None:
            return None, 0
        
        # Codificar el texto y contar los tokens
        tokens = encoding.encode(text)
        token_count = len(tokens)
        
        return token_count, num_pages
        
    except Exception as e:
        print(f"Error: {str(e)}")
        return None, 0

def process_directory(directory_path):
    results = []
    total_tokens = 0
    total_files = 0
    successful_files = 0
    
    # Obtener lista de archivos PDF
    pdf_files = [f for f in os.listdir(directory_path) if f.endswith('.pdf')]
    total_files = len(pdf_files)
    
    print(f"\nIniciando procesamiento de {total_files} archivos PDF...")
    
    for pdf_file in pdf_files:
        file_path = os.path.join(directory_path, pdf_file)
        token_count, num_pages = count_tokens(file_path)
        
        if token_count is not None:
            total_tokens += token_count
            successful_files += 1
            results.append({
                "archivo": pdf_file,
                "tokens": token_count,
                "paginas": num_pages
            })
            print(f"✓ {pdf_file}: {token_count} tokens, {num_pages} páginas")
        else:
            results.append({
                "archivo": pdf_file,
                "error": "No se pudo procesar"
            })
            print(f"✗ {pdf_file}: Error en el procesamiento")
    
    # Generar informe
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    report_filename = f"token_report_{timestamp}.json"
    
    report = {
        "fecha": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "total_archivos": total_files,
        "archivos_procesados": successful_files,
        "total_tokens": total_tokens,
        "resultados": results
    }
    
    with open(report_filename, 'w', encoding='utf-8') as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    
    print(f"\nResumen:")
    print(f"Total de archivos: {total_files}")
    print(f"Archivos procesados exitosamente: {successful_files}")
    print(f"Total de tokens: {total_tokens}")
    print(f"\nReporte guardado en: {report_filename}")

if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Uso: python token_counter.py <ruta_del_directorio>")
        sys.exit(1)
    
    directory_path = sys.argv[1]
    if not os.path.isdir(directory_path):
        print(f"Error: {directory_path} no es un directorio válido")
        sys.exit(1)
    
    process_directory(directory_path) 