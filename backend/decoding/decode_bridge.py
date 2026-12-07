import logging
import os
import subprocess
import uuid
from PIL import Image
from fastapi import HTTPException
from encoding.steg_native import decode_steg
from enhancement.utils import config

logger = logging.getLogger("emagine.decode_bridge")

STEG_BIN = os.path.join(os.path.dirname(__file__), "..", "encoding", "steg")
if os.name == "nt":
    STEG_BIN += ".exe"


def decode_message(image_path: str) -> str:
    """
    Decode a secret message from an RGB image.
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
            return decode_steg(img)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc))

    tmp_dir = os.path.join(os.path.dirname(__file__), "..", "tmp")
    os.makedirs(tmp_dir, exist_ok=True)
    input_bin = os.path.join(tmp_dir, f"input_{uuid.uuid4().hex}.bin")

    try:
        width, height = img.size
        with open(input_bin, "wb") as f:
            f.write(img.tobytes())

        result = subprocess.run(
            [STEG_BIN, "decode", input_bin, str(width), str(height)],
            capture_output=True,
            text=True,
            timeout=20,
        )

        if result.returncode != 0:
            logger.warning("C++ decode binary returned %s; falling back to Python", result.returncode)
            return decode_steg(img)

        return result.stdout
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception as exc:
        logger.warning("C++ decode binary error (%s); falling back to Python", exc)
        try:
            return decode_steg(img)
        except ValueError as inner_exc:
            raise HTTPException(status_code=400, detail=str(inner_exc))
    finally:
        if os.path.exists(input_bin):
            try:
                os.remove(input_bin)
            except OSError:
                pass
