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
    falling back seamlessly to the bit-exact Python engine if the binary is unavailable
    or encounters any host execution errors.
    """
    try:
        img = Image.open(image_path).convert("RGB")
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Invalid image format: {e}")

    # 1. Fallback immediately if binary does not exist
    if not os.path.exists(STEG_BIN):
        try:
            return decode_steg(img)
        except Exception as e:
            raise HTTPException(status_code=400, detail=str(e))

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
            timeout=30,
        )

        if result.returncode != 0:
            print(f"[decode_bridge] C++ steg returned code {result.returncode} -> Falling back to bit-exact Python engine")
            return decode_steg(img)

        return result.stdout

    except Exception as e:
        print(f"[decode_bridge] Exception in C++ steg: {e} -> Seamless Python fallback")
        try:
            return decode_steg(img)
        except Exception as inner_e:
            raise HTTPException(status_code=400, detail=str(inner_e))
    finally:
        if os.path.exists(input_bin):
            try: os.remove(input_bin)
            except: pass
