# System Design Specification

## 1. High-Level Architecture
Emagine separates presentation, orchestration, and native compute into three distinct layers:

```
[React 19 / Vite Frontend]
         │ (HTTP multipart + NDJSON stream)
         ▼
  [FastAPI Backend Orchestrator]
    ├── /process & /process_stream ──> [Enhancement Pipeline] ──> [Neural Super-Res (ONNX/OpenCV)]
    └── /encode & /decode          ──> [C++ Steg Bridge]      ──> [Native C++ Binary (steg.exe)]
```

## 2. Boundaries & Modularity
- **Web Tier (`frontend/`)**: React 19 SPA rendering interactive sliders (`ImageSlider.jsx`) and Matrix-style binary animation modals (`EncodeAnimation.jsx`).
- **Orchestration Tier (`backend/app.py`)**: Request validation, lifecycle isolation, and NDJSON streaming.
- **DIP & AI Tier (`backend/enhancement/`)**: Modular transformations (denoise -> upscale -> CLAHE -> color balance -> unsharp mask).
- **Steganography Tier (`backend/encoding/`, `backend/decoding/`)**: C++17 native binary operating directly on interleaved raw RGB bit-planes.

## 3. Technology Stack
- **Runtimes**: Python 3.11 + C++17 (MSVC/GCC) + Node 20 (React 19, Vite).
- **Computer Vision**: OpenCV (`cv2`), NumPy (`<2.0.0`), Pillow.
- **Inference Engine**: OpenCV DNN / ONNX Runtime (CPU & DirectML/CUDA).

## 4. Scalability Bottlenecks & Remedies
- **Issue**: Global `clear_output_directory()` and fixed filenames (`result.jpg`) cause concurrency collisions.
- **Remedy**: Session/UUID-scoped ephemeral directories with background TTL eviction.
- **Issue**: Heavy synchronous DNN execution blocks FastAPI async worker thread.
- **Remedy**: Thread pool offloading (`asyncio.to_thread` / `concurrent.futures`) preventing event loop starvation.
