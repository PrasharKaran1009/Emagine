import os


def _env_bool(name: str, default: bool) -> bool:
    val = os.getenv(name)
    if val is None:
        return default
    return val.strip().lower() in ("1", "true", "yes", "on")


def _env_int(name: str, default: int) -> int:
    try:
        return int(os.getenv(name))
    except (TypeError, ValueError):
        return default


def _env_list(name: str, default: str) -> list[str]:
    raw = os.getenv(name, default)
    items = [item.strip() for item in raw.split(",") if item.strip()]
    return items or ["*"]


# Base directory anchored to backend/ regardless of process CWD
BACKEND_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))

# =========================
# Engine Mode Switch
# =========================
# "super_light": Pure DIP mathematical pipeline, zero heavy models, optimized for free-tier cloud hosts.
# "better_alternative": Neural Real-ESRGAN / Vulkan / C++ engine for dedicated servers or VPS.
ENGINE_MODE = os.getenv("EMAGINE_ENGINE_MODE", "super_light").strip().lower()

# =========================
# Logging & API Security
# =========================
LOG_LEVEL = os.getenv("EMAGINE_LOG_LEVEL", "INFO").strip().upper()
CORS_ORIGINS = _env_list("EMAGINE_CORS_ORIGINS", "*")
MAX_UPLOAD_MB = max(1, _env_int("EMAGINE_MAX_UPLOAD_MB", 15))
MAX_UPLOAD_BYTES = MAX_UPLOAD_MB * 1024 * 1024

# =========================
# Ephemeral Storage
# =========================
OUTPUT_DIR = os.path.abspath(
    os.getenv("EMAGINE_OUTPUT_DIR", os.path.join(BACKEND_DIR, "output"))
)
OUTPUT_TTL_SECONDS = max(60, _env_int("EMAGINE_OUTPUT_TTL_SECONDS", 3600))

# =========================
# Input Guard
# =========================
# Longest side of the INPUT image. Larger inputs are downscaled first so no
# pipeline step exceeds the memory/time budget of a small CPU host.
MAX_INPUT_SIDE = _env_int("EMAGINE_MAX_INPUT_SIDE", 1000)

# =========================
# DIP Pipeline Defaults
# =========================
DENOISE_STRENGTH = 5
UPSCALE_FACTOR = _env_int("EMAGINE_UPSCALE_FACTOR", 2)
CLAHE_CLIP_LIMIT = 1.5
CLAHE_TILE_SIZE = (8, 8)
SATURATION_SCALE = 1.1
BRIGHTNESS = 5
CONTRAST = 1.08
SHARPEN_STRENGTH = 1.2

# =========================
# Optional Neural / High-Compute Settings (better_alternative mode)
# =========================
USE_ONNX_SUPERRES = _env_bool("EMAGINE_USE_ONNX_SR", True)
USE_DNN_SUPERRES = _env_bool("EMAGINE_USE_DNN_SR", True)
SR_MODEL = os.getenv("EMAGINE_SR_MODEL", "espcn")
USE_AI_UPSCALE = _env_bool("EMAGINE_USE_REALESRGAN", True)
MAX_AI_PIXELS = _env_int("EMAGINE_MAX_AI_PIXELS", 1_000_000)
FORCE_CPU_RESIZE = _env_bool("EMAGINE_FORCE_CPU_RESIZE", False)
LOW_RESOURCE_MODE = _env_bool("EMAGINE_LOW_RESOURCE_MODE", False)
UPSCALE_TIMEOUT = _env_int("EMAGINE_UPSCALE_TIMEOUT", 10)
