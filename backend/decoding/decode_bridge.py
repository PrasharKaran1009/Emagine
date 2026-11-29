import os
import uuid
import subprocess
from PIL import Image
from fastapi import HTTPException
from encoding.steg_native import decode_steg

# Path to the compiled C++ engine
STEG_BIN = os.path.join(os.path.dirname(__file__), "..", "encoding", "steg")
if os.name == "nt":
    STEG_BIN += ".exe"


def decode_message(image_path: str) -> str:
    """
    Decodes a message from an image using the C++ steganography engine,
    falling back to the bit-exact Python engine if the binary is unavailable.
    """
    if not os.path.exists(STEG_BIN):
        try:
            img = Image.open(image_path)
            return decode_steg(img)
        except Exception as e:
            raise HTTPException(status_code=400, detail=str(e))

    tmp_dir = os.path.join(os.path.dirname(__file__), "..", "tmp")
    os.makedirs(tmp_dir, exist_ok=True)

    input_bin = os.path.join(tmp_dir, f"input_{uuid.uuid4().hex}.bin")

    try:
        img = Image.open(image_path).convert("RGB")
        width, height = img.size
        with open(input_bin, "wb") as f:
            f.write(img.tobytes())

        result = subprocess.run(
            [STEG_BIN, "decode", input_bin, str(width), str(height)],
            capture_output=True,
            text=True,
            timeout=30,
        )

        if result.returncode != 0:
            raise HTTPException(
                status_code=400,
                detail=result.stderr.strip() or "Unknown error during decoding",
            )

        return result.stdout

    except subprocess.SubprocessError:
        try:
            return decode_steg(img)
        except Exception as e:
            raise HTTPException(status_code=400, detail=str(e))
    finally:
        if os.path.exists(input_bin):
            os.remove(input_bin)
