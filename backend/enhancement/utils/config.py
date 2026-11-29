import os


def _env_bool(name, default):
    val = os.getenv(name)
    if val is None:
        return default
    return val.strip().lower() in ("1", "true", "yes", "on")


def _env_int(name, default):
    try:
        return int(os.getenv(name))
    except (TypeError, ValueError):
        return default


# =========================
# Engine Mode Switch
# =========================
# "super_light": Pure DIP mathematical pipeline, zero heavy models, optimized for free-tier links (Render, Vercel, Railway).
# "better_alternative": Heavy neural Real-ESRGAN / Vulkan / C++ engine for dedicated servers or when a domain/VPS is purchased.
ENGINE_MODE = os.getenv("EMAGINE_ENGINE_MODE", "super_light").lower()

# =========================
# Input guard
# =========================
# Longest side of the INPUT image. Larger inputs are downscaled first so no
# pipeline step (denoise / upscale / CLAHE / sharpen) blows past the memory and
# request-time budget of a small CPU host like Render's free tier.
MAX_INPUT_SIDE = _env_int("EMAGINE_MAX_INPUT_SIDE", 1000)

# =========================
# Denoise
# =========================
DENOISE_STRENGTH = 5

# =========================
# Upscale
# =========================
# ESPCN ships x2/x3/x4. Default x2 keeps the upscaled image small enough for the
# free tier; bump to 4 (EMAGINE_UPSCALE_FACTOR=4) on a beefier instance.
UPSCALE_FACTOR = _env_int("EMAGINE_UPSCALE_FACTOR", 2)

# =========================
# ONNX Neural Super-Resolution (Universal Cloud & CPU)
# =========================
# Cross-platform Real-ESRGAN Compact running via ONNX Runtime.
# High-fidelity learned upscaling with zero Vulkan/GPU driver dependencies.
USE_ONNX_SUPERRES = _env_bool("EMAGINE_USE_ONNX_SR", True)

# CPU deep-learning super-resolution (OpenCV dnn_superres). Works without a GPU,
# so this is the default upscaler in production.
USE_DNN_SUPERRES = _env_bool("EMAGINE_USE_DNN_SR", True)
SR_MODEL = os.getenv("EMAGINE_SR_MODEL", "espcn")  # espcn | fsrcnn | edsr | lapsrn

# =========================
# CLAHE
# =========================
CLAHE_CLIP_LIMIT = 1.5
CLAHE_TILE_SIZE = (8, 8)

# =========================
# Color
# =========================
SATURATION_SCALE = 1.1
BRIGHTNESS = 5
CONTRAST = 1.08

# =========================
# Sharpen
# =========================
SHARPEN_STRENGTH = 1.2

# =========================
# Real-ESRGAN (ncnn / Vulkan)
# =========================
# Enables state-of-the-art super-resolution when available; gracefully falls
# back to OpenCV DNN super-resolution if unsupported.
USE_AI_UPSCALE = _env_bool("EMAGINE_USE_REALESRGAN", True)
MAX_AI_PIXELS = _env_int("EMAGINE_MAX_AI_PIXELS", 1_000_000)  # ~1MP

# Force plain bicubic and skip every model path.
FORCE_CPU_RESIZE = _env_bool("EMAGINE_FORCE_CPU_RESIZE", False)

# =========================
# Resource Constraints & Cloud Timeouts
# =========================
# Enable on ultra-low-memory cloud instances (e.g. Render 512MB RAM free tier).
# Automatically bypasses heavy neural tensor passes and uses lightweight fallback.
LOW_RESOURCE_MODE = _env_bool("EMAGINE_LOW_RESOURCE_MODE", False)

# Maximum seconds allowed for super-resolution before dropping to fast fallback.
# Prevents Gunicorn worker timeouts (30s) on slow shared CPUs.
UPSCALE_TIMEOUT = _env_int("EMAGINE_UPSCALE_TIMEOUT", 10)
