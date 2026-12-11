# 🎬 Media Factory — Generador y Publicador Automático de Videos Técnicos con IA

![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white)
![n8n](https://img.shields.io/badge/n8n-Workflow_Automation-EA4B71?logo=n8n&logoColor=white)
![Python](https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-Renderer_API-009688?logo=fastapi&logoColor=white)
![FFmpeg](https://img.shields.io/badge/FFmpeg-Video_Pipeline-007808?logo=ffmpeg&logoColor=white)
![Gemini](https://img.shields.io/badge/Google-Gemini_AI-4285F4?logo=googlegemini&logoColor=white)

Pipeline automatizado de extremo a extremo para **generar, renderizar y publicar diariamente videos técnicos cortos (Reels y Videos)** usando **n8n**, **Google Gemini**, un microservicio local de renderizado en **Python (FastAPI + Pillow + Edge-TTS + FFmpeg)** y la **Facebook Graph API**.

---

## ✨ Características principales

- 🧠 **Guiones técnicos con IA:** Genera automáticamente cápsulas estructuradas en 6 escenas (incidente real, comparativa *Antes vs Después*, diagrama de arquitectura, bloque de código productivo, caso límite y regla de oro).
- 🔄 **Catálogo rotativo sin repeticiones:** Selecciona temas técnicos de forma inteligente y evita repetirlos hasta agotar todo el catálogo.
- 🎨 **Renderizado editorial automatizado:** Genera diapositivas con resaltado de sintaxis, diagramas de flujo, métricas y logos tecnológicos cacheados localmente con **Pillow**.
- 🎙️ **Narración neuronal en español:** Sintetiza voz natural por escena con **Edge-TTS** y sincroniza la duración exacta de cada clip con **FFmpeg**.
- 📲 **Publicación inteligente en Facebook:** Detecta automáticamente la duración del `.mp4` resultante:
  - `<= 90s` → Publica como **Facebook Reel** (flujo de 3 fases: Iniciar → Subir Binario → Publicar).
  - `> 90s` → Publica como **Video estándar**.
- 🧹 **Autolimpieza:** Elimina el archivo temporal del volumen compartido al finalizar la publicación.
- 🔒 **Diseño seguro por defecto:** Sin credenciales ni dominios hardcodeados en el repositorio, red interna aislada y contenedores endurecidos.

---

## 🏗️ Arquitectura del sistema

```mermaid
flowchart LR
    A[⏰ Disparador Diario] --> B[🎲 Seleccionar Tema]
    B --> C[✨ Gemini API<br/>Generar Guion JSON]
    C --> D[🧩 Parsear Guion]
    D --> E[🎬 video-renderer<br/>Pillow + Edge-TTS + FFmpeg]
    E --> F[💾 Leer MP4 de Disco]
    F --> G{⏱️ Duración <= 90s?}
    G -- Sí --> H[📱 Publicar Facebook Reel<br/>Iniciar → Subir → Publicar]
    G -- No --> I[🎥 Publicar Video Estándar]
    H --> J[🧹 Limpiar Archivo Temporal]
    I --> J
```

### 📂 Estructura del proyecto

```text
media-factory/
├── 🐳 docker-compose.yml                # Orquestación de n8n y video-renderer
├── 🔐 .env.example                      # Plantilla de variables de entorno (copiar a .env)
├── 🙈 .gitignore                        # Exclusiones de secretos, videos y datos locales
├── ⚡ Publicador Diario Videos IA.json  # Flujo de n8n sanitizado y listo para importar
├── 📁 workflow/                         # Carpeta reservada para respaldos/versiones de flujos
└── 🎞️ renderer/
    ├── Dockerfile                       # Imagen Python 3.11 + FFmpeg + fuentes DejaVu
    ├── requirements.txt                 # Dependencias (FastAPI, Uvicorn, Edge-TTS, Pillow, Pydantic)
    └── main.py                          # API de renderizado de escenas, audio y ensamblado MP4
```

---

## 📋 Requisitos previos

- 🐳 **Docker** y **Docker Compose** instalados.
- 🔑 **API Key de Google Gemini**.
- 📘 **Facebook Page Access Token** con permisos para publicar videos/Reels y el **ID de tu página**.
- 🌐 *(Recomendado en producción)* Reverse proxy con HTTPS (**NGINX**, **Caddy** o **Cloudflare Tunnel**) apuntando a `127.0.0.1:5678`.

---

## 🚀 Instalación y puesta en marcha

### 1️⃣ Clonar el repositorio

```bash
git clone <URL_DE_TU_REPOSITORIO_PRIVADO>
cd media-factory
```

### 2️⃣ Configurar variables de entorno

Copia `.env.example` a `.env` y coloca tu subdominio real y zona horaria:

- **Linux / macOS / Git Bash:**
  ```bash
  cp .env.example .env
  ```
- **Windows (PowerShell):**
  ```powershell
  Copy-Item .env.example .env
  ```

| Variable | Ejemplo | Descripción |
| :--- | :--- | :--- |
| `TZ` | `America/Guayaquil` | Zona horaria para n8n y el disparador diario. |
| `N8N_HOST` | `n8n.tu-dominio.com` | Dominio o subdominio donde vive tu instancia de n8n. |
| `N8N_PROTOCOL` | `https` | Protocolo público (`https` recomendado detrás de proxy). |
| `N8N_PORT` | `5678` | Puerto interno de n8n. |
| `N8N_PROXY_HOPS` | `1` | Número de proxies inversos delante de n8n. |
| `N8N_SECURE_COOKIE` | `true` | Fuerza cookies seguras sobre HTTPS. |
| `BRAND_NAME` | `MEDIA FACTORY` | Nombre de marca mostrado en la cabecera de las diapositivas. |

### 3️⃣ Levantar los contenedores

```bash
docker compose up -d --build
```

Verifica que ambos servicios estén activos:

```bash
docker compose ps
```

- 🎞️ `video-renderer` corre únicamente dentro de la red privada `media_net` en el puerto `8000`.
- ⚡ `n8n-media` queda disponible únicamente en `http://127.0.0.1:5678`.

### 4️⃣ Importar y configurar el flujo en n8n

1. Accede a tu panel de **n8n** e importa el archivo `Publicador Diario Videos IA.json`.
2. Reemplaza los placeholders de credenciales en los siguientes nodos:
   - 🤖 **Gemini 3.5 Flash-Lite:** cambia `TU_GEMINI_API_KEY` en el header `x-goog-api-key` por tu clave real de Gemini.
   - 📘 **Reel 1 - Iniciar**, **Reel 2 - Subir Binario**, **Reel 3 - Publicar** y **Publicar Video (>90s):**
     - Reemplaza `TU_FACEBOOK_PAGE_TOKEN` por tu Page Access Token (en *Reel 2* conserva el prefijo `OAuth `).
     - Reemplaza `TU_FACEBOOK_PAGE_ID` por el ID de tu página de Facebook en las URLs de la Graph API.
3. Guarda y **activa** el flujo ✅.

---

## 🔌 API interna de `video-renderer`

Accesible desde n8n en `http://video-renderer:8000` dentro de la red Docker `media_net`:

| Método | Endpoint | Descripción |
| :--- | :--- | :--- |
| `POST` | `/render` | Recibe el guion estructurado, genera diapositivas + voz + `.mp4` y retorna la ruta y metadatos del archivo. |
| `DELETE` | `/videos/{file_name}` | Elimina el archivo `.mp4` temporal de `/data/videos` tras la publicación. |

### Ejemplo de payload (`POST /render`)

```json
{
  "topic": "Índices compuestos y planes EXPLAIN ANALYZE en PostgreSQL",
  "voice": "es-MX-JorgeNeural",
  "scenes": [
    {
      "tag": "01 · INCIDENTE EN PRODUCCIÓN",
      "title": "Consultas lentas bajo carga",
      "subtitle": "Latencia P99 disparada a 3.4s",
      "narration": "Una consulta sin índice compuesto puede provocar un escaneo secuencial completo.",
      "tech_icons": ["postgresql", "python"],
      "bullets": [
        "Evita Seq Scan en tablas con millones de filas.",
        "Ordena las columnas del índice según selectividad."
      ],
      "takeaway": "Valida siempre tus consultas críticas con EXPLAIN ANALYZE."
    }
  ]
}
```

---

## 🛡️ Seguridad y buenas prácticas

- 🔐 **Cero secretos en Git:** El flujo `.json` está libre de API keys/tokens y el archivo `.env` está excluido mediante `.gitignore`.
- 🌐 **Sin exposición de subdominios:** El dominio de n8n se inyecta dinámicamente desde `.env`.
- 🧱 **Aislamiento de red:** `video-renderer` no publica puertos al host y `n8n` enlaza exclusivamente a `127.0.0.1:5678`.
- 🛡️ **Endurecimiento de contenedores:** Ambos servicios corren con `no-new-privileges:true` y n8n limita la lectura de archivos locales a `/data/videos` (`N8N_RESTRICT_FILE_ACCESS_TO`).

---

## 🛠️ Comandos útiles y solución de problemas

```bash
# Ver logs en tiempo real de ambos servicios
docker compose logs -f

# Ver logs solo del renderizador de video
docker compose logs -f video-renderer

# Reconstruir tras cambios en renderer/main.py
docker compose up -d --build video-renderer

# Detener los servicios conservando volúmenes
docker compose down
```

> 💡 **Tip:** Si ejecutas n8n en entorno local sin HTTPS (por ejemplo, directamente en `http://localhost:5678`), cambia `N8N_SECURE_COOKIE=false` y `N8N_PROTOCOL=http` en tu `.env` local.
