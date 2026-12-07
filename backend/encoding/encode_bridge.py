import logging
import os
import subprocess
import uuid
from PIL import Image
from fastapi import HTTPException
from enhancement.utils import config
from .steg_native import encode_steg

logger = logging.getLogger("emagine.encode_bridge")

STEG_BIN = os.path.join(os.path.dirname(__file__), "steg")
if os.name == "nt":
    STEG_BIN += ".exe"


def encode_message(image_path: str, message: str) -> Image.Image:
    """
    Encode a secret message into an RGB image.
    - super_light (default): Runs pure in-memory Python/NumPy steganography.
    - better_alternative: Dispatches to the compiled C++17 binary if available,
      falling back cleanly to Python on subprocess failure.
    """
    try:
        with Image.open(image_path) as opened:
            img = opened.convert("RGB")
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Invalid image format: {exc}")

    engine_mode = getattr(config, "ENGINE_MODE", "super_light")

    if engine_mode != "better_alternative" or not os.path.exists(STEG_BIN):
        try:
            return encode_steg(img, message)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc))

    tmp_dir = os.path.join(os.path.dirname(__file__), "..", "tmp")
    os.makedirs(tmp_dir, exist_ok=True)
    input_bin = os.path.join(tmp_dir, f"input_{uuid.uuid4().hex}.bin")
    output_bin = os.path.join(tmp_dir, f"output_{uuid.uuid4().hex}.bin")

    try:
        width, height = img.size
        with open(input_bin, "wb") as f:
            f.write(img.tobytes())

        result = subprocess.run(
            [STEG_BIN, "encode", input_bin, output_bin, str(width), str(height), message],
            capture_output=True,
            text=True,
            timeout=20,
        )

        if result.returncode != 0 or not os.path.exists(output_bin):
            logger.warning("C++ encode binary returned %s; falling back to Python", result.returncode)
            return encode_steg(img, message)

        with open(output_bin, "rb") as f:
            out_bytes = f.read()

        return Image.frombytes("RGB", (width, height), out_bytes)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception as exc:
        logger.warning("C++ encode binary error (%s); falling back to Python", exc)
        try:
            return encode_steg(img, message)
        except ValueError as inner_exc:
            raise HTTPException(status_code=400, detail=str(inner_exc))
    finally:
        for tmp_path in (input_bin, output_bin):
            if os.path.exists(tmp_path):
                try:
                    os.remove(tmp_path)
                except OSError:
                    pass
