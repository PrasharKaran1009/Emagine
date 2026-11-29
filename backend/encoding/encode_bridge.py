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
    with an automatic and seamless fallback to the bit-exact Python engine
    if the C++ binary is missing, unsupported on the host OS, or encounters any error.
    """
    try:
        img = Image.open(image_path).convert("RGB")
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Invalid image format: {e}")

    # 1. Fallback immediately if binary does not exist
    if not os.path.exists(STEG_BIN):
        try:
            return encode_steg(img, message)
        except Exception as e:
            raise HTTPException(status_code=400, detail=str(e))

    tmp_dir = os.path.join(os.path.dirname(__file__), "..", "tmp")
    os.makedirs(tmp_dir, exist_ok=True)

    input_bin = os.path.join(tmp_dir, f"input_{uuid.uuid4().hex}.bin")
    output_bin = os.path.join(tmp_dir, f"output_{uuid.uuid4().hex}.bin")

    try:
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
            print(f"[encode_bridge] C++ steg returned code {result.returncode} -> Falling back to bit-exact Python engine")
            return encode_steg(img, message)

        if not os.path.exists(output_bin):
            return encode_steg(img, message)

        with open(output_bin, "rb") as f:
            out_bytes = f.read()

        out_img = Image.frombytes("RGB", (width, height), out_bytes)
        return out_img

    except Exception as e:
        print(f"[encode_bridge] Exception in C++ steg: {e} -> Seamless Python fallback")
        try:
            return encode_steg(img, message)
        except Exception as inner_e:
            raise HTTPException(status_code=400, detail=str(inner_e))
    finally:
        if os.path.exists(input_bin):
            try: os.remove(input_bin)
            except: pass
        if os.path.exists(output_bin):
            try: os.remove(output_bin)
            except: pass
