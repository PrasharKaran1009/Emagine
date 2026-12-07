# Emagine

**Progressive Digital Image Enhancement & Dual-Layer LSB Steganography Platform.**

Emagine combines an adaptive 6-stage Digital Image Processing (DIP) pipeline with dual-layer least-significant-bit (LSB) steganography in a clean FastAPI + React 19 web application. It runs out of the box in a fast, zero-hang `super_light` mode designed for free-tier cloud hosts (e.g., Render 512 MB RAM + Vercel), while retaining an optional `better_alternative` neural/native engine archive for dedicated servers or GPUs.

---

## Problem Statement

Browser-based image enhancement demos often crash or hang on constrained cloud hosts when loading heavy deep-learning weights, while basic steganography tools frequently corrupt payloads during lossy re-encoding or lack visual verification. Emagine solves both by:
- Separating a deterministic, low-memory pure-DIP pipeline (`super_light`) from optional neural super-resolution (`better_alternative`).
- Streaming all 6 intermediate enhancement stages progressively over NDJSON for transparent before/after inspection.
- Enforcing strict lossless PNG persistence and direct Blob downloads so embedded steganography bit-planes remain bit-exact.

---

## Key Features

- **Progressive 6-Stage Image Enhancement (`/process`, `/process_stream`)**:
  1. Adaptive Denoise (Bilateral filter in `super_light`; Non-Local Means in `better_alternative`)
  2. Super-Resolution (Lanczos-4 + Laplacian high-boost in `super_light`; Real-ESRGAN ONNX / Vulkan in `better_alternative`)
  3. Adaptive CLAHE on the HSV Value channel
  4. Adaptive HSV Saturation & Brightness/Contrast grading
  5. Adaptive Gaussian Unsharp Masking
  6. Final Master assembly
- **Dual-Layer LSB Steganography (`/encode`, `/decode`)**:
  - Embeds UTF-8 text up to 65,535 bits (~8,191 ASCII bytes) across Layer 0 (LSB bit 0) with automatic spillover into Layer 1 (LSB bit 1).
  - Appends a trailing 9-byte `\x00\x00Emagine` signature for carrier verification.
  - Pure Python/NumPy in-memory engine by default (`steg_native.py`), bit-exact with the optional C++17 engine (`steganography.cpp`).
- **Interactive Comparison UI**:
  - Split-wipe slider, A/B toggle, side-by-side dual view, wheel zoom (100%–600%) with pan, resolution badge, and stage-selectable lossless download.
  - Dark & Light theme switcher, built-in sample image generator, and visual encode/decode modals.
- **Production Safety**:
  - Request-isolated UUID output directories (`backend/output/{request_id}/`) with 1-hour background TTL cleanup.
  - Bounded upload size guard (`EMAGINE_MAX_UPLOAD_MB`), `commonpath` directory traversal protection, and configurable CORS.

---

## UI Preview

![Emagine Web UI Preview](./docs/preview.png)

---

## Architecture

![Emagine System Architecture](./docs/architecture.svg)

Emagine follows a **Client-Server Modular Monolith** architecture. The React 19 SPA (`frontend/`) communicates through a centralized Fetch API client (`src/api/emagineApi.js`) with a single FastAPI service (`backend/app.py`). Enhancement requests stream stage-by-stage NDJSON events backed by isolated ephemeral directories in `backend/output/`, while steganography requests execute off the event loop via `asyncio.to_thread` and persist strictly lossless PNGs. Switching `EMAGINE_ENGINE_MODE=better_alternative` routes upscaling and steganography to the archived neural/native engines in `better_alternative/`.

- Detailed Architecture: [`docs/ARCHITECTURE.md`](./docs/ARCHITECTURE.md)
- Mermaid Diagram Source: [`docs/architecture.mmd`](./docs/architecture.mmd)
- API Reference: [`docs/API.md`](./docs/API.md)

---

## Technology Stack

| Layer | Technologies (Verified) |
| :--- | :--- |
| **Backend** | Python `3.11`, FastAPI `0.128`, Uvicorn `0.40`, Gunicorn |
| **Image Processing** | OpenCV (`opencv-python-headless`), NumPy (`<2.0.0`), Pillow |
| **Frontend** | React `19.2`, React Router `7.13`, Vite `8.0`, ESLint `9.39`, Plain CSS + React Context |
| **Optional High-Compute (`better_alternative/`)** | ONNX Runtime (`realesr-general-x4v3.onnx`), Real-ESRGAN NCNN Vulkan binaries, OpenCV ESPCN, C++17 (`g++ -O3`) |
| **Testing** | Pytest `9.2` (`FastAPI TestClient`, pipeline & steganography unit tests) |

---

## Repository Structure

```text
Emagine/
├── backend/
│   ├── app.py                     # FastAPI routes, security guards, TTL pruner, SPA mount
│   ├── build.sh                   # Cloud build script (pip install + Vite build + optional g++)
│   ├── gunicorn.conf.py           # Gunicorn worker & timeout config (WEB_CONCURRENCY)
│   ├── Procfile                   # Render process entrypoint
│   ├── requirements.txt           # Python dependencies
│   ├── runtime.txt                # Python 3.11.9 runtime pin
│   ├── decoding/decode_bridge.py  # Stego decode dispatcher
│   ├── encoding/                  # encode_bridge.py, steg_native.py, steganography.cpp, Makefile
│   ├── enhancement/
│   │   ├── pipeline.py            # Authoritative 6-stage streaming & sync pipeline
│   │   ├── modules/               # smoothing, resize, conversion, color_enhance, sharpening
│   │   └── utils/                 # analyzer.py, config.py
│   └── tests/                     # test_api.py, test_pipeline.py, test_steganography.py
├── better_alternative/            # Archived ONNX, Vulkan Real-ESRGAN, ESPCN, C++ stego & resource helper
├── docs/                          # Audit, Architecture (+ SVG/MMD), API, Design Decisions, Dev Log, Roadmap, Final Report
├── frontend/
│   ├── index.html
│   ├── package.json
│   └── src/
│       ├── api/                   # apiConfig.js, emagineApi.js
│       ├── components/            # Header, Sidebar, UploadBox, ImageSlider, ProcessingHistory, Loader, Animations
│       ├── pages/                 # Enhancement.jsx, Encode.jsx, Decode.jsx
│       └── theme/                 # ThemeContext.jsx, themeContextValue.js
├── .env.example                   # Backend environment variable reference
└── pytest.ini                     # Pytest root & pythonpath configuration
```

---

## Getting Started

### Prerequisites
- **Python 3.11+** (with `pip`)
- **Node.js 20+** (with `npm`)
- *(Optional)* `g++` (C++17) only if compiling the optional `better_alternative` native steganography binary.

### Environment Configuration

Copy the example environment files as needed:
- **Backend**: See [`.env.example`](./.env.example) for all `EMAGINE_*` options (`EMAGINE_ENGINE_MODE`, `EMAGINE_MAX_UPLOAD_MB`, `EMAGINE_CORS_ORIGINS`, `EMAGINE_OUTPUT_TTL_SECONDS`, `WEB_CONCURRENCY`).
- **Frontend**: See [`frontend/.env.example`](./frontend/.env.example) (`VITE_API_URL=http://localhost:8000` for local development).

### Local Development

**1. Start the Backend API**
```bash
cd backend
python -m venv venv
# Windows: .\venv\Scripts\activate  |  Linux/macOS: source venv/bin/activate
pip install -r requirements.txt
uvicorn app:app --reload --port 8000
```

**2. Start the Frontend Dev Server**
```bash
cd frontend
npm install
npm run dev
```

- Web UI: `http://localhost:5173`
- Backend Swagger Docs: `http://localhost:8000/docs`
- Health Check: `http://localhost:8000/health`

---

## Build & Testing

### Backend Test Suite
From the repository root:
```bash
python -m pytest backend/tests -v
```

### Frontend Lint & Production Build
```bash
npm run lint --prefix frontend
npm run build --prefix frontend
```

---

## Deployment

### Split Deployment (Vercel Frontend + Render Backend)
- **Backend (Render)**:
  - Root Directory: `backend`
  - Build Command: `pip install -r requirements.txt`
  - Start Command: `gunicorn app:app --config gunicorn.conf.py --bind 0.0.0.0:$PORT`
  - Environment Variables: `EMAGINE_ENGINE_MODE=super_light`, `WEB_CONCURRENCY=1`
- **Frontend (Vercel)**:
  - Root Directory: `frontend`
  - Build Command: `npm run build`, Output Directory: `dist`
  - Environment Variable: `VITE_API_URL=https://<your-render-service>.onrender.com`

### Single-Service Deployment
Run `backend/build.sh` to install Python dependencies and build `frontend/dist`. When `frontend/dist/index.html` exists, FastAPI serves both the API and the React SPA from a single origin.

### Upgrading to Dedicated Infrastructure (`better_alternative`)
On a VPS or GPU server with ≥ 2 GB RAM, install the optional neural dependencies and flip the mode switch:
```bash
pip install -r backend/requirements.txt -r better_alternative/requirements.txt
```
Then set `EMAGINE_ENGINE_MODE=better_alternative` (and optionally `WEB_CONCURRENCY=2`). See [`better_alternative/README.md`](./better_alternative/README.md) for details.

---

## Known Limitations

- **Ephemeral Local Storage**: Generated artifacts live on local disk (`backend/output/`) and expire after 1 hour or on container restart; multi-replica deployments require external object storage (S3/R2).
- **No Authentication or Rate Limiting**: Intended as a public single-node utility; add reverse-proxy or middleware rate limiting before exposing high-traffic endpoints.
- **Steganography Is Obscurity, Not Encryption**: Payloads are embedded as raw UTF-8 bits without cryptographic encryption. Lossy re-compression (e.g., re-saving an encoded PNG as JPEG) destroys hidden data.

---

## Engineering Documentation

- [Initial Codebase Audit](./docs/PROJECT_AUDIT.md)
- [System Architecture](./docs/ARCHITECTURE.md)
- [API Reference](./docs/API.md)
- [Design Decisions](./docs/DESIGN_DECISIONS.md)
- [Development Log](./docs/DEVELOPMENT_LOG.md)
- [Roadmap](./docs/ROADMAP.md)
- [Final Engineering Report](./docs/FINAL_ENGINEERING_REPORT.md)

---

## License

Licensed under the [MIT License](./LICENSE).
