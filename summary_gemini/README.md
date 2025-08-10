# Generador de Resúmenes de PDFs (Versión Gemini)

Esta aplicación utiliza la API de Google Generative Language (Gemini 2.0 Flash) para generar resúmenes de archivos PDF.

## Requisitos

- Python 3.8+
- API Key de Google Generative Language (Gemini)

## Instalación

1. Instalar las dependencias:
```bash
pip install -r requirements.txt
```

2. Configurar la API Key:
   - Crea un archivo `.env` en la carpeta `summary_gemini`
   - Agrega la siguiente línea con tu API Key:
     ```
     GEMINI_API_KEY=tu-api-key-de-gemini
     ```

## Uso

1. Coloca los PDFs que deseas resumir en la carpeta `pdfs1` (fuera de `summary_gemini`)
2. Asegúrate de tener el archivo `prompt.yaml` en la carpeta `summary_gemini`.
3. Ejecuta el script:
```bash
python pdf_summarizer_gemini.py
```

Los resúmenes se guardarán en la carpeta `summaries_gemini` con el formato `nombre_archivo_summary.txt`

## Configuración

- Asegúrate de tener el archivo `prompt.yaml` con el prompt que deseas utilizar.
- La variable de entorno necesaria es:
  - GEMINI_API_KEY 