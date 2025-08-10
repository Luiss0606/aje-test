## AJE Chatbot – Asistente Inteligente (Multimodal RAG)

Aplicación full‑stack que permite chatear sobre AJE Group, su estrategia de internacionalización y su portafolio de productos. Implementa RAG multimodal: ingesta de PDF, análisis de imágenes de productos con visión, almacenamiento vectorial en ChromaDB y generación de respuestas con OpenAI.

### Características
- Ingesta de PDF: extrae texto, tablas e imágenes y las relaciona para retrieval.
- Análisis de imágenes de productos con LLM Vision (marca, sabor, tipo, etc.).
- Búsqueda híbrida sobre colecciones: conocimiento, productos e información visual.
- Frontend React + Tailwind con chat, subida de PDF e imágenes, sugerencias y fuentes.
- Backend FastAPI con endpoints REST y documentación OpenAPI.

---

### Requisitos
- Docker y Docker Compose (recomendado) o bien:
  - Python 3.11+, Poppler (para pdf2image), Node 18+/Bun para el frontend.
- Una clave válida de OpenAI (`OPENAI_API_KEY`). Costes pueden aplicar.

### Puesta en marcha rápida (recomendado)
1) Copia el archivo de entorno y añade tu API key:

```bash
cp .env.example .env
# edita .env y reemplaza OPENAI_API_KEY
```

2) Arranca todo con el script de ayuda:

```bash
bash start.sh
```

Esto construye y levanta:
- Backend en http://localhost:8000 (docs en http://localhost:8000/docs)
- Frontend en http://localhost:3000

Comandos útiles:

```bash
docker-compose logs -f         # ver logs
docker-compose restart         # reiniciar
docker-compose down            # parar y eliminar contenedores
```

Notas:
- El script intenta disparar procesamiento de datos de muestra. Es opcional; si no existen los archivos/directorios en el host, verás avisos y se omite.

---

### Variables de entorno principales
Define estas variables en `.env` (ver `.env.example`):

- OPENAI_API_KEY: clave de OpenAI.
- LLM_MODEL: modelo de chat (por defecto `gpt-4o`).
- LLM_VISION_MODEL: modelo de visión (por defecto `gpt-4o`).
- EMBEDDING_MODEL: modelo de embeddings (por defecto `text-embedding-3-large`).
- VITE_API_URL: URL base del backend para el frontend (por defecto `http://localhost:8000/api/v1`).
- CHROMA_PERSIST_DIRECTORY: carpeta de persistencia de Chroma (`./chroma_db`).
- CHROMA_COLLECTION_NAME: nombre base de las colecciones.
- MAX_FILE_SIZE: tamaño máximo de subida (bytes, por defecto 52428800 = 50MB).
- CORS_ORIGINS: orígenes permitidos para CORS.
- IMAGE_ANALYSIS_BATCH_SIZE / IMAGE_MAX_DIMENSION: control del procesamiento de imágenes.

Otros (reservados/futuros):
- REDIS_HOST/PORT/DB, SECRET_KEY/ALGORITHM/ACCESS_TOKEN_EXPIRE_MINUTES.

---

### Arquitectura (alto nivel)
- Backend: FastAPI, LangChain, OpenAI, ChromaDB.
  - `app/services/vector_store.py`: gestión de colecciones Chroma (knowledge/products/visual).
  - `app/services/chatbot.py`: orquestación RAG (intención, retrieval, prompting y respuesta).
  - `app/processors/pdf_processor.py`: extracción estructurada de PDF + visión para páginas renderizadas.
  - `app/processors/image_processor.py`: análisis de imágenes de productos con visión + embeddings.
  - `app/api/endpoints.py`: endpoints REST (chat, upload, estado, stats, etc.).
- Frontend: React + Vite + Tailwind, Zustand, Axios.
  - `src/components/*`: interfaz de chat, subida de archivos, sugerencias, indicadores, etc.
  - `src/services/api.ts`: cliente axios tipado hacia `/api/v1`.
- Persistencia: ChromaDB en volumen, subidas en volumen, Redis incluido en Docker (para caché futura).

Estructura del repositorio (resumen):

```text
backend/
  app/
    api/endpoints.py
    core/{config.py, logging_config.py}
    processors/{pdf_processor.py, image_processor.py}
    services/{chatbot.py, vector_store.py}
    main.py
  pyproject.toml
frontend/
  src/{components, services, stores}
docker-compose.yml
start.sh
```

---

### Backend API
Base URL en local: `http://localhost:8000/api/v1`

- POST `/chat`
  - Body JSON: `{ "message": string, "conversation_id?": string, "include_images?": boolean }`
  - Respuesta JSON: `{ response_text, confidence_score, sources[], supporting_visuals?, suggested_follow_ups[], conversation_id }`

Ejemplo:

```bash
curl -X POST http://localhost:8000/api/v1/chat \
  -H 'Content-Type: application/json' \
  -d '{"message": "¿Cuál es la estrategia de internacionalización de AJE?"}'
```

- POST `/upload/pdf` (multipart/form-data)
  - Campo `file`: PDF (máx. 50MB)
  - Respuesta: `{ task_id, filename, message }`

```bash
curl -X POST http://localhost:8000/api/v1/upload/pdf \
  -F 'file=@/ruta/a/archivo.pdf'
```

- POST `/upload/images` (multipart/form-data)
  - Campo `files`: 1..n imágenes (png/jpg/jpeg/gif/bmp)
  - Respuesta: `{ task_id, images_count, message }`

```bash
curl -X POST http://localhost:8000/api/v1/upload/images \
  -F 'files=@/ruta/a/imagen1.jpg' -F 'files=@/ruta/a/imagen2.png'
```

- GET `/processing/status/{task_id}`: progreso/resultado del procesamiento en background.
- GET `/conversation/{conversation_id}` y DELETE `/conversation/{conversation_id}`: historial/limpieza.
- GET `/stats`: conteos de documentos por colección.
- GET `/health`: estado del servicio.

Notas sobre datos de muestra:
- POST `/process/sample-pdf` y `/process/sample-images` esperan rutas absolutas del host. Por defecto apuntan a:
  - PDF: `/Volumes/ExternalDisk/AJE-test/Internacionalización-de-AJE-Group.pdf`
  - Directorio de imágenes: `/Volumes/ExternalDisk/AJE-test/FOTOS MUESTRA PROD AJE`
  Si no existen dentro del contenedor, devolverán 404. Puedes adaptar rutas o montar volúmenes adicionales.

Contenido estático:
- Las imágenes subidas se sirven desde `/static` (mapea al directorio `uploads/`).

---

### Frontend (React + Vite)
- Dev server: http://localhost:3000
- Proxy hacia backend: `/api` y `/static` → `http://backend:8000` (en Docker) o `VITE_API_URL` cuando se usa directamente.
- Funcionalidades: chat, sugerencias, subida de PDF e imágenes, fuentes y visuales relacionados.

Scripts:

```bash
cd frontend
npm install   # o bun install
npm run dev   # o bun run dev
```

Si ejecutas frontend fuera de Docker, ajusta `VITE_API_URL` en `.env` para apuntar al backend.

---

### Ejecución local sin Docker (opcional)
Requiere Python 3.11+, Poppler (para `pdf2image`), y Node 18+ o Bun.

Backend:

```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -U pip
# Instala dependencias desde pyproject (opción A: uv, opción B: pip manual)
# A) con uv (recomendado):
pip install uv
uv pip install --system --no-cache -r pyproject.toml

# B) o instala paquetes clave manualmente:
pip install fastapi[standard] uvicorn[standard] python-multipart python-jose[cryptography] \
  passlib[bcrypt] python-dotenv pydantic pydantic-settings langchain langchain-openai \
  langchain-community langchain-chroma chromadb openai pypdf2 pdf2image pillow numpy pandas \
  httpx redis aiofiles anyio pdfplumber

export OPENAI_API_KEY=tu_api_key
uvicorn app.main:app --reload --port 8000
```

Frontend:

```bash
cd frontend
npm install    # o bun install
VITE_API_URL=http://localhost:8000/api/v1 npm run dev
```

Dependencias del sistema (Linux/Debian/Ubuntu) para PDF:

```bash
sudo apt-get update && sudo apt-get install -y poppler-utils
```

---

### Persistencia y volúmenes (Docker)
- `backend-uploads`: archivos subidos (servicios `/static`).
- `chroma-data`: persistencia de ChromaDB.
- `redis-data`: datos de Redis (si se usa caché).

Para resetear el índice vectorial:

```bash
docker volume rm aje-test_chroma-data   # el nombre real del volumen puede variar
```

---

### Solución de problemas
- 401/403 de OpenAI: revisa `OPENAI_API_KEY` y cuota.
- CORS al usar frontend fuera de Docker: ajusta `CORS_ORIGINS` y `VITE_API_URL`.
- `pdf2image` falla: instala `poppler-utils` en el sistema o usa Docker.
- Endpoints de muestra 404: monta los recursos o actualiza las rutas en el backend.
- Lento/caro en visión: baja `IMAGE_ANALYSIS_BATCH_SIZE` o desactiva `include_images` en la petición de chat.

---

### Licencia y aviso
Proyecto interno/demostrativo para AJE Group. Revisa implicaciones de uso de APIs de terceros (OpenAI) y datos.


