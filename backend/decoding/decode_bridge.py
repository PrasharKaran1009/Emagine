import os
from PIL import Image
from fastapi import HTTPException
from encoding.steg_native import decode_steg
from enhancement.utils import config

# Path to the compiled C++ engine (used in better_alternative mode)
STEG_BIN = os.path.join(os.path.dirname(__file__), "..", "encoding", "steg")
if os.name == "nt":
    STEG_BIN += ".exe"


def decode_message(image_path: str) -> str:
    """
    Decodes secret message from an image.
    - By default (super_light): Uses in-memory pure Python engine (zero disk I/O, works everywhere).
    - In better_alternative mode: Dispatches to C++ binary if available.
    """
    try:
        img = Image.open(image_path).convert("RGB")
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Invalid image format: {e}")

    engine_mode = getattr(config, "ENGINE_MODE", "super_light")

    # In super-light setup, always run pure in-memory Python steganography
    if engine_mode != "better_alternative" or not os.path.exists(STEG_BIN):
        try:
            return decode_steg(img)
        except Exception as e:
            raise HTTPException(status_code=400, detail=str(e))

    # Better Alternative (C++ SIMD Subprocess)
    import uuid
    import subprocess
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
            return decode_steg(img)

        return result.stdout
    except Exception:
        return decode_steg(img)
    finally:
        if os.path.exists(input_bin):
            try: os.remove(input_bin)
            except: pass
