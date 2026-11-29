"""
Bit-exact Python/NumPy implementation of the Emagine C++ Steganography Protocol.
Ensures zero-dependency cross-platform execution while matching C++ bit-plane layout.
"""
import numpy as np
from PIL import Image

SIGNATURE = b"\x00\x00Emagine"  # 9 bytes


def _string_to_bits(message: str) -> list[int]:
    bits = []
    for c in message.encode("utf-8"):
        for i in range(7, -1, -1):
            bits.append((c >> i) & 1)
    return bits


def _bits_to_string(bits: list[int]) -> str:
    byte_vals = bytearray()
    for i in range(0, len(bits), 8):
        byte = 0
        chunk = bits[i:i + 8]
        for j, b in enumerate(chunk):
            byte |= (b << (7 - j))
        byte_vals.append(byte)
    return byte_vals.decode("utf-8", errors="replace")


def encode_steg(image: Image.Image, message: str) -> Image.Image:
    """
    Embeds message into RGB image using dual-layer LSB bit-plane layout.
    """
    img = image.convert("RGB")
    width, height = img.size
    total_channels = width * height * 3
    safe_channels = total_channels - 9

    if safe_channels <= 16:
        raise ValueError("Image too small to fit header and watermark")

    # Max capacity over Layer 0 (channels 16..safe) and Layer 1 (channels 0..safe)
    max_bits = (safe_channels - 16) + safe_channels
    msg_bits = _string_to_bits(message)

    if len(msg_bits) > max_bits:
        raise ValueError(f"Message exceeds image capacity over 2 layers ({len(msg_bits)} > {max_bits})")
    if len(msg_bits) > 65535:
        raise ValueError("Message exceeds maximum 16-bit header limit (65535 bits)")

    # Flatten image array
    arr = np.array(img, dtype=np.uint8).reshape(-1)

    # 1. Write Watermark to the last 9 channels in reverse order
    for i in range(9):
        arr[total_channels - 1 - i] = SIGNATURE[i]

    # 2. Write 16-bit Header in channels 0..15 (Layer 0, Big-Endian)
    msg_len = len(msg_bits)
    for i in range(16):
        bit = (msg_len >> (15 - i)) & 1
        if bit:
            arr[i] |= 1
        else:
            arr[i] &= ~1

    # 3. Write Message bits starting at channel 16, Layer 0, spilling to Layer 1
    current_channel = 16
    current_layer = 0

    for bit in msg_bits:
        mask = 1 << current_layer
        if bit:
            arr[current_channel] |= mask
        else:
            arr[current_channel] &= ~mask

        current_channel += 1
        if current_channel == safe_channels:
            if current_layer == 0:
                current_layer = 1
                current_channel = 0
            else:
                raise ValueError("Exceeded layer 1 capacity during encoding")

    # Reconstruct Image
    reshaped = arr.reshape((height, width, 3))
    return Image.fromarray(reshaped, mode="RGB")


def decode_steg(image: Image.Image) -> str:
    """
    Decodes secret message from RGB image following Emagine protocol.
    """
    img = image.convert("RGB")
    width, height = img.size
    total_channels = width * height * 3
    safe_channels = total_channels - 9

    if safe_channels <= 16:
        raise ValueError("Image too small to contain valid steganographic data")

    arr = np.array(img, dtype=np.uint8).reshape(-1)

    # 1. Read and verify Watermark
    watermark_bytes = bytearray(9)
    for i in range(9):
        watermark_bytes[i] = arr[total_channels - 1 - i]

    if bytes(watermark_bytes[2:9]) != b"Emagine":
        raise ValueError("No valid Emagine steganographic data found")

    # 2. Read 16-bit Header from channels 0..15 (Layer 0)
    msg_len = 0
    for i in range(16):
        bit = arr[i] & 1
        msg_len = (msg_len << 1) | bit

    max_bits = (safe_channels - 16) + safe_channels
    if msg_len > max_bits:
        raise ValueError("Corrupt header: message length exceeds capacity")

    # 3. Read Message bits
    msg_bits = []
    current_channel = 16
    current_layer = 0

    for _ in range(msg_len):
        bit = (arr[current_channel] >> current_layer) & 1
        msg_bits.append(bit)

        current_channel += 1
        if current_channel == safe_channels:
            if current_layer == 0:
                current_layer = 1
                current_channel = 0
            else:
                raise ValueError("Message length exceeds valid bit storage layout")

    return _bits_to_string(msg_bits)
