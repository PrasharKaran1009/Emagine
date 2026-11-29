import os
import uuid
import subprocess
from PIL import Image
from fastapi import HTTPException
from .steg_native import encode_steg

# Path to the compiled C++ engine
STEG_BIN = os.path.join(os.path.dirname(__file__), "steg")
if os.name == "nt":
    STEG_BIN += ".exe"


def encode_message(image_path: str, message: str) -> Image.Image:
    """
    Encodes a secret message into an image using the C++ steganography engine,
    falling back to the bit-exact Python engine if the binary is unavailable.
    """
    # 1. Fallback to native Python/NumPy engine if binary is missing
    if not os.path.exists(STEG_BIN):
        try:
            img = Image.open(image_path)
            return encode_steg(img, message)
        except Exception as e:
            raise HTTPException(status_code=400, detail=str(e))

    tmp_dir = os.path.join(os.path.dirname(__file__), "..", "tmp")
    os.makedirs(tmp_dir, exist_ok=True)

    input_bin = os.path.join(tmp_dir, f"input_{uuid.uuid4().hex}.bin")
    output_bin = os.path.join(tmp_dir, f"output_{uuid.uuid4().hex}.bin")

    try:
        img = Image.open(image_path).convert("RGB")
        width, height = img.size

        with open(input_bin, "wb") as f:
            f.write(img.tobytes())

        # Call C++ engine with 30s timeout guard
        result = subprocess.run(
            [STEG_BIN, "encode", input_bin, output_bin, str(width), str(height), message],
            capture_output=True,
            text=True,
            timeout=30,
        )

        if result.returncode != 0:
            raise HTTPException(
                status_code=400,
                detail=result.stderr.strip() or "Unknown error during encoding",
            )

        with open(output_bin, "rb") as f:
            out_bytes = f.read()

        out_img = Image.frombytes("RGB", (width, height), out_bytes)
        return out_img

    except subprocess.SubprocessError:
        # If binary fails to run (e.g. system DLL or permission error), fallback to Python
        try:
            return encode_steg(img, message)
        except Exception as e:
            raise HTTPException(status_code=400, detail=str(e))
    finally:
        if os.path.exists(input_bin):
            os.remove(input_bin)
        if os.path.exists(output_bin):
            os.remove(output_bin)
