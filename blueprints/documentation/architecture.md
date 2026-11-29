# Emagine Architecture & Scalability Guide

## 1. System Overview
Emagine is a hybrid high-performance image processing platform combining Digital Image Processing (DIP), Neural Super-Resolution, and Native C++ Steganography.

```
                    ┌─────────────────────────┐
                    │  React 19 / Vite SPA    │
                    │  (Port 5173 / Web UI)   │
                    └────────────┬────────────┘
                                 │ HTTP Multipart & NDJSON Stream
                                 ▼
                    ┌─────────────────────────┐
                    │     FastAPI Server      │
                    │  (Port 8000 / API Tier) │
                    └──────┬───────────┬──────┘
                           │           │
          ┌────────────────┘           └────────────────┐
          ▼                                             ▼
┌──────────────────────┐                    ┌──────────────────────┐
│ Enhancement Pipeline │                    │ Steganography Bridge │
│  - Noise Analysis    │                    │  - Raw RGB Marshall  │
│  - Adaptive Denoise  │                    │  - Subprocess Spawn  │
│  - Super-Resolution  │                    │  - PNG Assembly      │
│  - Tone/Color/Sharp  │                    └──────────┬───────────┘
└──────────┬───────────┘                               │ Binary Pipe
           │ Native Inference                          ▼
           ▼                                ┌──────────────────────┐
┌──────────────────────┐                    │   C++17 Engine       │
│ OpenCV DNN / ONNX    │                    │ (steg.exe / Bitwise) │
└──────────────────────┘                    └──────────────────────┘
```

## 2. Core Scalability Bottlenecks in Existing Code
1. **Shared Output Directory & Wipes**:
   - `backend/app.py` writes to a single `output/` folder and calls `clear_output_directory()` on every request.
   - Any concurrent request immediately deletes earlier results, breaking user downloads and image slider views.
2. **Synchronous Worker Blocking**:
   - Super-resolution and image filtering are CPU/GPU-bound tasks.
   - Running them synchronously inside async route definitions blocks the Uvicorn event loop.
3. **Platform Binary Fragility**:
   - Shipping a platform-specific binary (`realesrgan-ncnn-vulkan`) requires matching OS architectures, dynamic libraries, and specific Vulkan driver support.

## 3. The Scalable Architecture Blueprint
- **Ephemeral UUID Session Directories**: Every request creates a temporary workspace `output/{request_uuid}/`. Files are isolated and cleaned up via background TTL garbage collection.
- **Thread Pool Offloading**: Heavy compute runs in `asyncio.to_thread` or a worker pool, ensuring the API server remains responsive to health checks and other clients.
- **Cross-Platform Neural Runtime**: Moving to ONNX Runtime allows running optimized quantized or FP16 models across Windows, Linux, and macOS on CPU (AVX2/AVX-512) or GPU (DirectML/CUDA) without external executable binaries.
