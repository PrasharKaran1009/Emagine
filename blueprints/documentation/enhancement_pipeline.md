# Image Enhancement Pipeline Documentation

## 1. Pipeline Execution Flow
The enhancement pipeline ([backend/enhancement/pipeline.py](file:///c:/Users/karan/Desktop/Knot-verse/Emagine/backend/enhancement/pipeline.py)) processes images in 5 sequential stages:

```
Input Image 
   │
   ▼
[0. Image Analyzer] ──> Extracts Brightness, Noise variance, Laplacian Sharpness
   │
   ▼
[1. Adaptive Denoising] ──> Non-Local Means / Gaussian filter tuned to noise level
   │
   ▼
[2. Super-Resolution] ──> Neural upscaling (2x / 4x factor)
   │
   ▼
[3. Contrast & Tone] ──> Adaptive CLAHE on Luminance (HSV V-channel or LAB L-channel)
   │
   ▼
[4. Color Balance] ──> Saturation boost and dynamic range brightness/contrast
   │
   ▼
[5. Unsharp Masking] ──> High-pass filter tuned inversely to original sharpness
   │
   ▼
Enhanced Output Image
```

## 2. Root Cause Analysis: Why "Mode" Was Failing
When attempting to run the enhancement pipeline or AI mode, the system failed due to two compounding bugs:

### Bug A: Fatal NumPy 2.x ABI Conflict
- **Symptom**: `ImportError: numpy.core.multiarray failed to import` and `AttributeError: _ARRAY_API not found` when importing `cv2`.
- **Root Cause**: `backend/requirements.txt` specifies unpinned `numpy`. Installing dependencies installed NumPy 2.4.6, whereas pre-compiled OpenCV 4.8 binaries were compiled against NumPy 1.x ABI.
- **Fix**: Pin `numpy<2.0.0` (specifically `numpy==1.26.4`) in `requirements.txt`.

### Bug B: Missing `opencv-contrib` Package
- **Symptom**: `hasattr(cv2, 'dnn_superres')` returns `False`.
- **Root Cause**: `cv2.dnn_superres` requires `opencv-contrib-python-headless`. The current environment only has standard `opencv-python-headless`.
- **Fix**: Install `opencv-contrib-python-headless` matching OpenCV version.

### Bug C: Linux ELF Binary on Windows Host
- **Symptom**: Real-ESRGAN GPU mode fails with `OSError: [WinError 193] %1 is not a valid Win32 application`.
- **Root Cause**: The binary at `backend/enhancement/tools/realesrgan/realesrgan-ncnn-vulkan` is a 64-bit Linux ELF binary, which cannot run natively on Windows.
- **Fix**: Replace binary execution with a unified ONNX model running inside Python via `onnxruntime`.

## 3. Adaptive Parameter Formulas
The analyzer computes statistical metrics that dynamically configure filter kernels:
- **Noise Variance**: Computed via difference between image and Gaussian-filtered image:
  $$\sigma^2 = \text{Var}(I - G_\sigma * I)$$
- **Brightness**: Mean luminance across the image ($0 - 255$).
- **Sharpness**: Variance of the Laplacian kernel:
  $$\text{Sharpness} = \text{Var}(\nabla^2 I)$$
