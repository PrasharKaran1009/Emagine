# Better Alternative — High-Performance Neural & GPU Engine

This directory contains the **heavy, high-fidelity AI models and native binaries** for Emagine.
It is designed for dedicated servers, GPU hosts, or when you upgrade to a custom domain/VPS with at least 2GB RAM.

---

## 📦 What is inside this directory?

1. **`onnx_models/`**:
   - `realesr-general-x4v3.onnx`: Real-ESRGAN Compact deep residual dense network (~4.8MB) for photorealistic neural super-resolution.
2. **`realesrgan/`**:
   - Hardware-accelerated Vulkan binaries (`realesrgan-ncnn-vulkan`, `realesrgan-ncnn-vulkan.exe`) and pre-trained weights for 2x, 3x, and 4x upscaling.
3. **`dnn_superres/`**:
   - OpenCV ESPCN sub-pixel convolution models (`ESPCN_x2.pb`, `ESPCN_x3.pb`, `ESPCN_x4.pb`).
4. **`cpp_steganography/`**:
   - C++17 dual-layer LSB steganography source (`steganography.cpp`, `Makefile`, `steg.exe`) compiled with `-O3` optimization for SIMD single-cycle execution.

---

## 🚀 How to activate this mode when you buy a domain / upgrade server

To switch Emagine from the default **Super-Light setup** to this **Better Alternative neural setup**:

### Option A: Via Environment Variable (Recommended)
First install the optional neural dependencies alongside the base backend requirements:
```bash
pip install -r backend/requirements.txt -r better_alternative/requirements.txt
```

Then set the following environment variable in your server dashboard (Render, Railway, VPS, Docker, or `.env` file):

```env
EMAGINE_ENGINE_MODE=better_alternative
```

### Option B: Local / VPS Configuration
In `backend/enhancement/utils/config.py`:
```python
ENGINE_MODE = "better_alternative"
```

Once enabled, Emagine will automatically utilize Real-ESRGAN Compact ONNX, Vulkan GPU dispatch, and the C++ SIMD steganography core!
