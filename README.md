# AJE Chatbot Inteligente 🤖

Un chatbot multimodal inteligente para AJE Group que utiliza RAG (Retrieval-Augmented Generation) para responder preguntas sobre la estrategia de internacionalización y productos de la empresa.

## 🌟 Características

- **Chat Inteligente**: Responde preguntas sobre AJE Group usando documentos oficiales
- **Procesamiento de PDF**: Extrae y analiza información de documentos PDF
- **Análisis de Imágenes**: Identifica y analiza productos de AJE desde imágenes
- **RAG Multimodal**: Combina información textual y visual para respuestas enriquecidas
- **Interfaz Moderna**: UI intuitiva construida con React y Tailwind CSS
- **API RESTful**: Backend robusto con FastAPI y documentación automática

## 🛠️ Stack Tecnológico

### Backend
- **Python 3.11** con **UV** para gestión de dependencias
- **FastAPI** para API REST de alto rendimiento
- **LangChain** + **OpenAI** para procesamiento de lenguaje natural
- **ChromaDB** para almacenamiento vectorial
- **Redis** para caché
- **Docker** para containerización

### Frontend
- **React 18** con **TypeScript**
- **Bun** como runtime y bundler
- **Tailwind CSS** para estilos
- **Framer Motion** para animaciones
- **Zustand** para gestión de estado

## 📋 Requisitos Previos

- Docker y Docker Compose instalados
- Clave API de OpenAI
- 4GB+ de RAM disponible
- 10GB+ de espacio en disco

## 🚀 Instalación Rápida

### 1. Clonar el repositorio

```bash
git clone https://github.com/tu-usuario/aje-chatbot.git
cd aje-chatbot
```

### 2. Configurar variables de entorno

```bash
# Copiar archivo de ejemplo
cp .env.example .env

# Editar y agregar tu API key de OpenAI
nano .env
```

### 3. Iniciar con Docker Compose

#### Modo Desarrollo (con hot-reload)

```bash
docker-compose up --build
```

Nota: Esta app está pensada para ejecutarse localmente (solo desarrollo). No incluye configuración de producción.

### 4. Acceder a la aplicación

- **Frontend**: http://localhost:3000
- **API Docs**: http://localhost:8000/docs
- **API**: http://localhost:8000/api/v1

## 📚 Procesamiento de Datos Iniciales

### Procesar PDF de muestra

```bash
curl -X POST http://localhost:8000/api/v1/process/sample-pdf
```

### Procesar imágenes de productos

```bash
curl -X POST http://localhost:8000/api/v1/process/sample-images
```

## 🔧 Desarrollo Local

### Backend (sin Docker)

```bash
cd backend

# Instalar UV
curl -LsSf https://astral.sh/uv/install.sh | sh

# Instalar dependencias
uv pip install -r pyproject.toml

# Ejecutar servidor de desarrollo
uvicorn app.main:app --reload --port 8000
```

### Frontend (sin Docker)

```bash
cd frontend

# Instalar Bun
curl -fsSL https://bun.sh/install | bash

# Instalar dependencias
bun install

# Ejecutar servidor de desarrollo
bun run dev
```

## 📁 Estructura del Proyecto

```
aje-chatbot/
├── backend/
│   ├── app/
│   │   ├── api/          # Endpoints de la API
│   │   ├── core/         # Configuración y utilidades
│   │   ├── services/     # Lógica de negocio
│   │   ├── processors/   # Procesadores de documentos
│   │   └── main.py       # Aplicación FastAPI
│   ├── Dockerfile
│   └── pyproject.toml
├── frontend/
│   ├── src/
│   │   ├── components/   # Componentes React
│   │   ├── services/     # Servicios API
│   │   ├── stores/       # Estado global
│   │   └── App.tsx       # Componente principal
│   ├── Dockerfile
│   └── package.json
├── docker-compose.yml     # Configuración desarrollo
├── docker-compose.prod.yml # Configuración producción
├── nginx.conf            # Configuración proxy
└── README.md
```

## 🔐 Variables de Entorno

### Backend (.env)

```env
# OpenAI
OPENAI_API_KEY=sk-...
LLM_MODEL=gpt-4o
LLM_VISION_MODEL=gpt-4o
EMBEDDING_MODEL=text-embedding-3-large

# ChromaDB
CHROMA_PERSIST_DIRECTORY=./chroma_db
CHROMA_COLLECTION_NAME=aje_knowledge_base

# Redis
REDIS_HOST=redis
REDIS_PORT=6379

# Application
DEBUG=True
ENVIRONMENT=development
```

### Frontend

```env
VITE_API_URL=http://localhost:8000/api/v1
```

## 📝 API Endpoints

### Chat
- `POST /api/v1/chat` - Enviar mensaje al chatbot
- `GET /api/v1/conversation/{id}` - Obtener historial de conversación
- `DELETE /api/v1/conversation/{id}` - Limpiar conversación

### Procesamiento
- `POST /api/v1/upload/pdf` - Cargar y procesar PDF
- `POST /api/v1/upload/images` - Cargar y procesar imágenes
- `GET /api/v1/processing/status/{task_id}` - Estado de procesamiento

### Utilidades
- `GET /api/v1/stats` - Estadísticas del sistema
- `GET /api/v1/health` - Estado de salud del servicio

## 🧪 Testing

### Backend

```bash
cd backend
uv pip install -e ".[dev]"
pytest tests/ -v --cov=app
```

### Frontend

```bash
cd frontend
bun test
```

## 🐛 Debugging

### Ver logs de contenedores

```bash
# Todos los servicios
docker-compose logs -f

# Servicio específico
docker-compose logs -f backend
```

### Acceder a contenedor

```bash
docker exec -it aje-backend /bin/bash
```

### Limpiar volúmenes y caché

```bash
docker-compose down -v
docker system prune -a
```

## 📊 Monitoreo

El sistema incluye health checks automáticos:

```bash
# Estado del backend
curl http://localhost:8000/health

# Estadísticas de vectores
curl http://localhost:8000/api/v1/stats
```

## 🚢 Despliegue en Producción

### 1. Configurar SSL

Agregar certificados SSL en `./ssl/`:
- `cert.pem`
- `key.pem`

### 2. Actualizar nginx.conf

Descomentar y configurar la sección HTTPS en `nginx.conf`

### 3. Variables de producción

```bash
# Crear .env.prod con valores de producción
cp .env.example .env.prod
# Editar con valores seguros
```

### 4. Iniciar servicios

```bash
docker-compose -f docker-compose.prod.yml up -d
```

## 🤝 Contribuir

1. Fork el proyecto
2. Crear rama de feature (`git checkout -b feature/AmazingFeature`)
3. Commit cambios (`git commit -m 'Add AmazingFeature'`)
4. Push a la rama (`git push origin feature/AmazingFeature`)
5. Abrir Pull Request

## 📄 Licencia

Este proyecto está bajo licencia MIT. Ver archivo `LICENSE` para más detalles.

## 💡 Troubleshooting

### Error: "OPENAI_API_KEY not set"
- Verificar que el archivo `.env` existe y contiene la API key
- Reiniciar los contenedores después de cambiar variables de entorno

### Error: "Out of memory"
- Aumentar memoria asignada a Docker
- Reducir `image_analysis_batch_size` en configuración

### Frontend no conecta con backend
- Verificar que ambos servicios están corriendo
- Revisar configuración de CORS en backend
- Verificar `VITE_API_URL` en frontend

## 📞 Soporte

Para reportar bugs o solicitar features, abrir un issue en GitHub.

---

Desarrollado con ❤️ para AJE Group
# aje-test
