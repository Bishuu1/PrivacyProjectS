# Generador de Resúmenes de PDFs

Esta aplicación utiliza LangChain y el modelo Llama 3.1 de Vertex AI para generar resúmenes de archivos PDF.

## Requisitos

- Python 3.8+
- Cuenta de Google Cloud Platform con acceso a Vertex AI
- Credenciales de servicio de GCP

## Instalación

1. Instalar las dependencias:
```bash
pip install -r requirements.txt
```

2. Configurar las variables de entorno:
   - Copia el archivo `.env.example` a `.env`
   - Actualiza las variables con tus credenciales de GCP

## Uso

1. Coloca los PDFs que deseas resumir en la carpeta `pdfs1`
2. Ejecuta el script:
```bash
python pdf_summarizer.py
```

Los resúmenes se guardarán en la carpeta `summary` con el formato `nombre_archivo_summary.txt`

## Configuración

- Asegúrate de tener el archivo `prompt.yaml` con el prompt que deseas utilizar
- Las variables de entorno necesarias son:
  - GOOGLE_CLOUD_PROJECT
  - GOOGLE_CLOUD_LOCATION
  - GOOGLE_APPLICATION_CREDENTIALS 