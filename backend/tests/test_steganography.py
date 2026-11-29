import pytest
from PIL import Image
import numpy as np
from encoding.encode_bridge import encode_message
from decoding.decode_bridge import decode_message


def test_steganography_roundtrip(tmp_path):
    img_path = str(tmp_path / "cover.png")
    encoded_path = str(tmp_path / "encoded.png")

    # 150x150 RGB image
    img = Image.new("RGB", (150, 150), color=(128, 64, 200))
    img.save(img_path)

    secret = "Top Secret: Emagine Steganography Works Flawlessly!"
    encoded_img = encode_message(img_path, secret)
    encoded_img.save(encoded_path)

    decoded = decode_message(encoded_path)
    assert decoded == secret


def test_steganography_spillover_capacity(tmp_path):
    # Test message that exceeds Layer 0 and forces Layer 1 spillover
    img_path = str(tmp_path / "cover_small.png")
    encoded_path = str(tmp_path / "encoded_small.png")

    # 30x30 image = 900 pixels = 2700 channels.
    # Safe channels = 2700 - 9 = 2691 channels.
    # Layer 0 max message bits = 2691 - 16 = 2675 bits (~334 chars).
    # We send 450 characters -> forces layer 1 spillover!
    img = Image.new("RGB", (30, 30), color=(100, 150, 200))
    img.save(img_path)

    secret = "Spillover test " * 30  # 450 characters = 3600 bits > 2675 bits
    encoded_img = encode_message(img_path, secret)
    encoded_img.save(encoded_path)

    decoded = decode_message(encoded_path)
    assert decoded == secret


def test_steganography_too_small(tmp_path):
    img_path = str(tmp_path / "tiny.png")
    img = Image.new("RGB", (2, 2), color=(0, 0, 0))
    img.save(img_path)

    with pytest.raises(Exception):
        encode_message(img_path, "a")


def test_steganography_no_watermark(tmp_path):
    img_path = str(tmp_path / "plain.png")
    img = Image.new("RGB", (100, 100), color=(255, 255, 255))
    img.save(img_path)

    with pytest.raises(Exception) as exc_info:
        decode_message(img_path)
    assert "No valid Emagine steganographic data found" in str(exc_info.value)
