import importlib.util
import logging
import os
import subprocess
import tempfile
import cv2
from enhancement.utils import config

logger = logging.getLogger("emagine.resize")


def dip_mathematical_superres(image, scale=2):
    """
    Super-light pure DIP mathematical super-resolution.
    Zero neural weights, zero ONNX runtime, zero subprocesses.

    Algorithm:
    1. Anti-aliased Lanczos-4 sinc interpolation.
    2. Gaussian unsharp high-boost edge reconstruction.
    """
    if image is None:
        return None
    height, width = image.shape[:2]
    new_width = int(width * scale)
    new_height = int(height * scale)

    upscaled = cv2.resize(image, (new_width, new_height), interpolation=cv2.INTER_LANCZOS4)
    blur = cv2.GaussianBlur(upscaled, (0, 0), sigmaX=1.2, sigmaY=1.2)
    return cv2.addWeighted(upscaled, 1.30, blur, -0.30, 0)


def resize_image(image, scale=2):
    """Standard bicubic resize fallback."""
    if image is None:
        return None
    height, width = image.shape[:2]
    return cv2.resize(
        image,
        (int(width * scale), int(height * scale)),
        interpolation=cv2.INTER_CUBIC,
    )


def cap_input_size(image, max_side=None):
    """Downscale inputs exceeding max_side while preserving aspect ratio."""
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
    logger.info("Capping input %dx%d -> %dx%d (max_side=%d)", w, h, new_w, new_h, max_side)
    return cv2.resize(image, (new_w, new_h), interpolation=cv2.INTER_AREA)


def _load_better_alternative_onnx():
    """Dynamically load upscale_with_onnx from better_alternative/onnx_superres.py."""
    root_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
    alt_module_path = os.path.join(root_dir, "better_alternative", "onnx_superres.py")
    if os.path.exists(alt_module_path):
        spec = importlib.util.spec_from_file_location("emagine_alt_onnx", alt_module_path)
        if spec and spec.loader:
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            return getattr(mod, "upscale_with_onnx", None)
    return None


def _upscale_better_alternative(image, scale=2):
    """Invoke heavy neural Real-ESRGAN ONNX or Vulkan engines from better_alternative/."""
    # 1. Try ONNX Real-ESRGAN Compact
    try:
        upscale_fn = _load_better_alternative_onnx()
        if upscale_fn is not None:
            upscaled = upscale_fn(image, scale=scale)
            if upscaled is not None:
                return upscaled
    except Exception as exc:
        logger.warning("ONNX super-resolution failed: %s", exc)

    # 2. Try Vulkan NCNN binary in better_alternative/realesrgan/
    root_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
    exe_name = "realesrgan-ncnn-vulkan.exe" if os.name == "nt" else "realesrgan-ncnn-vulkan"
    exe_path = os.path.join(root_dir, "better_alternative", "realesrgan", exe_name)

    if os.path.exists(exe_path):
        try:
            with tempfile.TemporaryDirectory() as tmp_dir:
                in_p = os.path.join(tmp_dir, "in.png")
                out_p = os.path.join(tmp_dir, "out.png")
                cv2.imwrite(in_p, image)
                cmd = [
                    exe_path, "-i", in_p, "-o", out_p,
                    "-s", str(scale), "-n", "realesr-animevideov3",
                    "-t", "256", "-f", "png",
                ]
                subprocess.run(cmd, check=True, capture_output=True, timeout=20)
                if os.path.exists(out_p):
                    return cv2.imread(out_p, cv2.IMREAD_COLOR)
        except Exception as exc:
            logger.warning("Vulkan Real-ESRGAN execution failed: %s", exc)

    return None


def enhance_resolution(image, scale=2):
    """
    Main Resolution Enhancer.
    - super_light (default): Pure DIP mathematical super-resolution.
    - better_alternative: Real-ESRGAN ONNX / Vulkan with DIP fallback.
    """
    if image is None:
        return None

    engine_mode = getattr(config, "ENGINE_MODE", "super_light")

    if engine_mode != "better_alternative":
        return dip_mathematical_superres(image, scale=scale)

    logger.info("Running super-resolution in 'better_alternative' neural mode")
    upscaled = _upscale_better_alternative(image, scale=scale)
    if upscaled is not None:
        return upscaled

    logger.warning("Neural super-resolution unavailable; falling back to DIP math")
    return dip_mathematical_superres(image, scale=scale)
