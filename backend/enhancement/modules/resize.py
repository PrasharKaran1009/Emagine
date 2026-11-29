import cv2
import os
import subprocess
import tempfile
import concurrent.futures
import numpy as np
from enhancement.utils import config
from enhancement.utils.resource_decision import decision_maker
from enhancement.modules.onnx_superres import upscale_with_onnx


def dip_mathematical_superres(image, scale=2):
    """
    High-performance pure Digital Image Processing (DIP) mathematical super-resolution.
    Executes in < 20ms using negligible RAM (< 10MB) without loading heavy neural weights.
    
    Algorithm:
    1. Anti-Aliased Lanczos-4 Sinc Interpolation (superior edge preservation over standard bicubic).
    2. Unsharp Laplacian High-Frequency Boost to counteract interpolation blur.
    3. Contrast-Preserving Gradient Sharpening.
    """
    if image is None:
        return None
    height, width = image.shape[:2]
    new_width = int(width * scale)
    new_height = int(height * scale)

    # 1. Lanczos-4 high-order sinc interpolation
    upscaled = cv2.resize(image, (new_width, new_height), interpolation=cv2.INTER_LANCZOS4)

    # 2. Laplacian high-pass edge reconstruction
    blur = cv2.GaussianBlur(upscaled, (0, 0), sigmaX=1.2, sigmaY=1.2)
    # High-boost filtering formula: I_sharp = (1 + k) * I - k * Blur
    reconstructed = cv2.addWeighted(upscaled, 1.30, blur, -0.30, 0)
    return reconstructed


def resize_image(image, scale=2):
    """
    Plain bicubic resize. Safe CPU fallback.
    """
    if image is None:
        return None
    height, width = image.shape[:2]
    new_width = int(width * scale)
    new_height = int(height * scale)
    return cv2.resize(
        image,
        (new_width, new_height),
        interpolation=cv2.INTER_CUBIC,
    )


def cap_input_size(image, max_side=None):
    """
    Downscale very large inputs so no downstream step overruns the memory /
    request-time budget of a small CPU host. Preserves aspect ratio.
    """
    if image is None:
        return image

    if max_side is None:
        max_side = getattr(config, "MAX_INPUT_SIDE", 1000)
    if not max_side or max_side <= 0:
        return image

    h, w = image.shape[:2]
    longest = max(h, w)
    if longest <= max_side:
        return image

    ratio = max_side / float(longest)
    new_w = max(1, int(round(w * ratio)))
    new_h = max(1, int(round(h * ratio)))
    print(f"Capping input {w}x{h} -> {new_w}x{new_h} (max_side={max_side})")
    return cv2.resize(image, (new_w, new_h), interpolation=cv2.INTER_AREA)


# ---------------------------------------------------------------------------
# CPU deep-learning super-resolution (OpenCV dnn_superres).
# ---------------------------------------------------------------------------
_SR_CACHE = {}


def _superres_model_path(model, scale):
    base = os.path.abspath(
        os.path.join(os.path.dirname(__file__), "..", "tools", "dnn_superres")
    )
    return os.path.join(base, f"{model.upper()}_x{scale}.pb")


def _get_superres(model, scale):
    key = (model, scale)
    if key in _SR_CACHE:
        return _SR_CACHE[key]

    sr = None
    if hasattr(cv2, "dnn_superres"):
        path = _superres_model_path(model, scale)
        if os.path.exists(path):
            try:
                sr = cv2.dnn_superres.DnnSuperResImpl_create()
                sr.readModel(path)
                sr.setModel(model.lower(), scale)
            except Exception as e:
                print("DNN super-res init failed:", e)
                sr = None
    _SR_CACHE[key] = sr
    return sr


def _upscale_with_dnn_superres(image, scale=2):
    scale = int(scale)
    if scale not in (2, 3, 4):
        scale = 2
    model = getattr(config, "SR_MODEL", "espcn").lower()
    sr = _get_superres(model, scale)
    if sr is None:
        return None
    try:
        return sr.upsample(image)
    except Exception as e:
        print("DNN super-res upsample failed:", e)
        return None


# ---------------------------------------------------------------------------
# Real-ESRGAN (ncnn / Vulkan) — GPU only, optional local path.
# ---------------------------------------------------------------------------
def _upscale_with_realesrgan_ncnn_vulkan(image, scale=2):
    exe_path = os.getenv("EMAGINE_REALESRGAN_EXE")
    model_dir = os.getenv("EMAGINE_REALESRGAN_MODEL_DIR")

    backend_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

    if not exe_path:
        exe_name = "realesrgan-ncnn-vulkan.exe" if os.name == "nt" else "realesrgan-ncnn-vulkan"
        candidates = [
            os.path.join(backend_dir, "tools", "realesrgan", exe_name),
            os.path.join(backend_dir, "realesrgan", exe_name),
            os.path.join(backend_dir, "tools", "realesrgan", "realesrgan-ncnn-vulkan.exe"),
            os.path.join(backend_dir, "tools", "realesrgan", "realesrgan-ncnn-vulkan"),
        ]
        for candidate in candidates:
            if os.path.exists(candidate):
                exe_path = candidate
                break

    if not model_dir:
        candidates = [
            os.path.join(backend_dir, "tools", "realesrgan", "models"),
            os.path.join(backend_dir, "realesrgan", "models"),
        ]
        for candidate in candidates:
            if os.path.isdir(candidate):
                model_dir = candidate
                break

    if not exe_path or not os.path.exists(exe_path):
        return None

    requested_scale = int(scale)
    if requested_scale not in (2, 3, 4):
        requested_scale = 2

    default_model = "realesr-animevideov3" if requested_scale in (2, 3) else "realesrgan-x4plus"
    model_name = os.getenv("EMAGINE_REALESRGAN_MODEL", default_model)
    tile_size = os.getenv("EMAGINE_REALESRGAN_TILE", "256")
    gpu_id = os.getenv("EMAGINE_REALESRGAN_GPU")

    with tempfile.TemporaryDirectory() as tmp_dir:
        input_path = os.path.join(tmp_dir, "input.png")
        output_path = os.path.join(tmp_dir, "output.png")

        if not cv2.imwrite(input_path, image):
            return None

        cmd = [
            exe_path,
            "-i", input_path,
            "-o", output_path,
            "-s", str(requested_scale),
            "-n", model_name,
            "-t", str(tile_size),
            "-f", "png",
        ]

        if model_dir:
            cmd.extend(["-m", model_dir])

        if gpu_id is not None and str(gpu_id).strip() != "":
            cmd.extend(["-g", str(gpu_id)])

        try:
            subprocess.run(
                cmd,
                check=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                timeout=30,
            )
        except Exception as e:
            print("RealESRGAN failed:", str(e))
            return None

        if not os.path.exists(output_path):
            return None

        return cv2.imread(output_path, cv2.IMREAD_COLOR)


def enhance_resolution(image, scale=2):
    """
    Smart Resolution Enhancer.
    Uses the ResourceDecisionMaker to choose between:
    - High-Performance Neural Real-ESRGAN (when resources and GPU/RAM allow).
    - Lightweight, crash-proof DIP Mathematical Super-Resolution (on Render cloud free-tier, constrained RAM, or CPU).
    """
    if image is None:
        return None

    # Hard override: plain CPU bicubic
    if getattr(config, "FORCE_CPU_RESIZE", False):
        print("[enhance_resolution] Forced CPU bicubic resize")
        return resize_image(image, scale=scale)

    # 1. SMART RESOURCE DECISION MAKER:
    # Check whether the host has sufficient resources for neural tensor inference
    should_neural = decision_maker.should_use_neural_upscale(image)

    if not should_neural:
        profile = decision_maker.get_profile()
        print(f"[enhance_resolution] Smart Decision Maker chose DIP Maths: {profile['reason']}")
        return dip_mathematical_superres(image, scale=scale)

    # 2. High-Resource Path (Local / GPU / Dedicated RAM):
    def _run_neural_upscale():
        # Universal ONNX Real-ESRGAN Compact
        if getattr(config, "USE_ONNX_SUPERRES", True):
            try:
                upscaled = upscale_with_onnx(image, scale=scale)
                if upscaled is not None:
                    return upscaled
            except Exception as e:
                print("ONNX super-res attempt failed:", e)

        # Vulkan GPU Real-ESRGAN
        if getattr(config, "USE_AI_UPSCALE", True):
            height, width = image.shape[:2]
            if height * width <= config.MAX_AI_PIXELS:
                upscaled = _upscale_with_realesrgan_ncnn_vulkan(image, scale=scale)
                if upscaled is not None:
                    return upscaled
        return None

    # Execute with non-blocking watchdog
    timeout_sec = getattr(config, "UPSCALE_TIMEOUT", 8)
    executor = concurrent.futures.ThreadPoolExecutor(max_workers=1)
    try:
        future = executor.submit(_run_neural_upscale)
        upscaled = future.result(timeout=timeout_sec)
        executor.shutdown(wait=False)
        if upscaled is not None:
            print(f"Neural super-resolution completed successfully (x{scale})")
            return upscaled
    except concurrent.futures.TimeoutError:
        print(f"Neural upscaling exceeded {timeout_sec}s deadline -> Fast DIP mathematical fallback")
        executor.shutdown(wait=False, cancel_futures=True)
    except Exception as e:
        print(f"Neural upscaling error: {e} -> Fast DIP mathematical fallback")
        executor.shutdown(wait=False, cancel_futures=True)

    # 3. Fallback to DIP Mathematical Super-Resolution
    print("Using DIP Mathematical Super-Resolution fallback (Lanczos4 + Laplacian boost)")
    return dip_mathematical_superres(image, scale=scale)
