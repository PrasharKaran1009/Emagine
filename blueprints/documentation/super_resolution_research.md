# Super-Resolution Research & Modernization Strategy

## 1. Problem Statement
The current implementation relies on **ESPCN** (Efficient Sub-Pixel Convolutional Network, Shi et al. 2016) exported as `.pb` graphs for OpenCV DNN. 
- **Limitations**:
  - Outdated 2016 3-layer architecture.
  - Lacks adversarial or perceptual loss; outputs appear overly smooth and blur high-frequency textures (hair, fabric, text).
  - ESPCN was designed for lightweight mobile compute a decade ago, not modern high-fidelity restoration.

## 2. Model Architecture Comparison

| Model | Architecture | Params | Latency (CPU 512x512) | Perceptual Quality | Best Deployment Mode |
|---|---|---|---|---|---|
| **ESPCN (Current)** | 3-layer CNN (Sub-pixel convolution) | ~20K | ~80ms | Low (Soft blur) | Legacy OpenCV `.pb` |
| **FSRCNN** | Fast Super-Resolution CNN | ~12K | ~50ms | Low-Medium | Legacy OpenCV `.pb` |
| **EDSR (Enhanced Deep Residual)** | Deep ResNet blocks | ~1.5M (baseline) | ~800ms | High (Accurate PSNR) | OpenCV DNN / ONNX |
| **Real-ESRGAN Compact (realesr-general-x4v3)** | Compact RRDB + U-Net Discriminator | ~1.8M | ~300ms | Very High (Realistic textures) | **ONNX Runtime (Recommended)** |
| **Real-ESRGAN Plus (realesrgan-x4plus)** | Full RRDB Net (23 blocks) | ~16.7M | ~2.5s (CPU) / ~40ms (GPU) | State-of-the-art | ONNX Runtime / CUDA / DirectML |
| **Swin2SR** | Swin Transformer v2 | ~11.5M | ~4s (CPU) / ~60ms (GPU) | Ultra-High | PyTorch / ONNX FP16 |

## 3. Recommended Modernization Path: ONNX Runtime

### Why ONNX Runtime?
1. **Cross-Platform**: Runs natively on Windows, Linux, and macOS without compiling or bundling external binaries (`.exe` or ELF).
2. **Hardware Acceleration**:
   - Uses **CPU** AVX2 / AVX-512 optimizations out of the box.
   - Automatically utilizes **GPU** via `DirectML` on Windows (works across NVIDIA, AMD, and Intel GPUs) and `CUDA` on Linux.
3. **Memory & Tiling Support**:
   - Supports seamless tile-based inference to prevent Out-Of-Memory (OOM) errors on large images:
     - Input image is split into overlapping tiles (e.g. $256 \times 256$ with $16\text{px}$ padding).
     - Each tile is upscaled independently.
     - Blended back together with linear fade to eliminate boundary seams.

## 4. Implementation Blueprint
```python
import onnxruntime as ort
import numpy as np

class NeuralSuperResEngine:
    def __init__(self, model_path: str, use_gpu: bool = False):
        providers = ['DirectMLProvider', 'CPUExecutionProvider'] if use_gpu else ['CPUExecutionProvider']
        self.session = ort.InferenceSession(model_path, providers=providers)
        
    def upscale(self, img_rgb: np.ndarray, tile_size: int = 256) -> np.ndarray:
        # Preprocess: HWC -> NCHW, normalized to [0, 1]
        tensor = img_rgb.astype(np.float32) / 255.0
        tensor = np.transpose(tensor, (2, 0, 1))[np.newaxis, ...]
        
        # Inference
        output = self.session.run(None, {self.session.get_inputs()[0].name: tensor})[0]
        
        # Postprocess: NCHW -> HWC, clamped to [0, 255]
        out_img = np.clip(np.squeeze(output) * 255.0, 0, 255).astype(np.uint8)
        return np.transpose(out_img, (1, 2, 0))
```
