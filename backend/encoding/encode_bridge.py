import os
from PIL import Image
from fastapi import HTTPException
from .steg_native import encode_steg
from enhancement.utils import config

# Path to the compiled C++ engine (used in better_alternative mode)
STEG_BIN = os.path.join(os.path.dirname(__file__), "steg")
if os.name == "nt":
    STEG_BIN += ".exe"


def encode_message(image_path: str, message: str) -> Image.Image:
    """
    Encodes secret message into an image.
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
            return encode_steg(img, message)
        except Exception as e:
            raise HTTPException(status_code=400, detail=str(e))

    # Better Alternative (C++ SIMD Subprocess)
    import uuid
    import subprocess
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
            return encode_steg(img, message)

        with open(output_bin, "rb") as f:
            out_bytes = f.read()

        return Image.frombytes("RGB", (width, height), out_bytes)
    except Exception:
        return encode_steg(img, message)
    finally:
        if os.path.exists(input_bin):
            try: os.remove(input_bin)
            except: pass
        if os.path.exists(output_bin):
            try: os.remove(output_bin)
            except: pass
