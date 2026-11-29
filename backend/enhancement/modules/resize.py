import cv2
import os
import subprocess
import tempfile
import concurrent.futures
from enhancement.utils import config
from enhancement.modules.onnx_superres import upscale_with_onnx


def resize_image(image, scale=2):
    """
    Plain bicubic resize. Safe CPU fallback and final guarantee that the
    pipeline always returns an upscaled image.
    """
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
    request-time budget of a small CPU host. Preserves aspect ratio and returns
    the image untouched when it is already within bounds.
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
# Real learned upscaling with no GPU/Vulkan required -> runs fine on Render.
# ---------------------------------------------------------------------------
_SR_CACHE = {}


def _superres_model_path(model, scale):
    base = os.path.abspath(
        os.path.join(os.path.dirname(__file__), "..", "tools", "dnn_superres")
    )
    return os.path.join(base, f"{model.upper()}_x{scale}.pb")


def _get_superres(model, scale):
    """Build (and cache) a DnnSuperResImpl for the given model/scale, or None."""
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
        else:
            print(f"DNN super-res model missing: {path}")
    else:
        print("cv2.dnn_superres unavailable (need opencv-contrib-python-headless)")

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

    # Smart model selection: realesrgan-x4plus only supports x4,
    # whereas realesr-animevideov3 supports x2, x3, and x4.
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
            # timeout guards against the Vulkan binary hanging on a host with no
            # GPU/driver instead of exiting cleanly.
            subprocess.run(
                cmd,
                check=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                timeout=120,
            )
        except Exception as e:
            print("RealESRGAN failed:", str(e))
            return None

        if not os.path.exists(output_path):
            return None

        return cv2.imread(output_path, cv2.IMREAD_COLOR)


def enhance_resolution(image, scale=2):
    if image is None:
        return None

    # Hard override: plain CPU bicubic, skip every model path.
    if config.FORCE_CPU_RESIZE:
        print("Forced OpenCV bicubic resize")
        return resize_image(image, scale=scale)

    # Low-Resource Cloud Mode: skip heavy tensor compute to guarantee zero OOM
    if getattr(config, "LOW_RESOURCE_MODE", False):
        print("Low-resource cloud mode active: using lightweight super-resolution fallback")
        if getattr(config, "USE_DNN_SUPERRES", True):
            upscaled = _upscale_with_dnn_superres(image, scale=scale)
            if upscaled is not None:
                return upscaled
        return resize_image(image, scale=scale)

    # Helper for neural upscaling pass
    def _run_neural_upscale():
        # 1. Universal Cloud ONNX Real-ESRGAN Compact
        if getattr(config, "USE_ONNX_SUPERRES", True):
            try:
                upscaled = upscale_with_onnx(image, scale=scale)
                if upscaled is not None:
                    return upscaled
            except Exception as e:
                print("ONNX super-res attempt failed:", e)

        # 2. Native Vulkan GPU Real-ESRGAN
        if getattr(config, "USE_AI_UPSCALE", True):
            height, width = image.shape[:2]
            if height * width <= config.MAX_AI_PIXELS:
                upscaled = _upscale_with_realesrgan_ncnn_vulkan(image, scale=scale)
                if upscaled is not None:
                    return upscaled
        return None

    # Execute neural upscale with timeout guard to prevent worker hangs
    timeout_sec = getattr(config, "UPSCALE_TIMEOUT", 10)
    try:
        with concurrent.futures.ThreadPoolExecutor(max_workers=1) as executor:
            future = executor.submit(_run_neural_upscale)
            upscaled = future.result(timeout=timeout_sec)
            if upscaled is not None:
                print(f"Neural super-resolution completed successfully (x{scale})")
                return upscaled
    except concurrent.futures.TimeoutError:
        print(f"Neural upscaling exceeded timeout guard ({timeout_sec}s) -> dropping to fast fallback")
    except Exception as e:
        print(f"Neural upscaling encountered error: {e} -> dropping to fast fallback")

    # 3. CPU deep-learning super-resolution (Render-safe OpenCV DNN).
    if getattr(config, "USE_DNN_SUPERRES", True):
        upscaled = _upscale_with_dnn_superres(image, scale=scale)
        if upscaled is not None:
            print(f"Using DNN super-res ({getattr(config, 'SR_MODEL', 'espcn')} x{scale})")
            return upscaled

    # 4. Final guarantee fallback
    print("Using OpenCV bicubic resize fallback")
    return resize_image(image, scale=scale)
