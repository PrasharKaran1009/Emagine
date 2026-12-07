import io
from PIL import Image
from fastapi.testclient import TestClient

from app import app
from enhancement.utils import config

client = TestClient(app)


def _create_test_image_bytes(w=120, h=120, color=(100, 150, 200), fmt="PNG"):
    img = Image.new("RGB", (w, h), color=color)
    buf = io.BytesIO()
    img.save(buf, format=fmt)
    buf.seek(0)
    return buf.getvalue()


def test_root_and_health():
    for path in ("/health", "/api/health"):
        res = client.get(path)
        assert res.status_code == 200
        body = res.json()
        assert body["status"] == "healthy"
        assert body["service"] == "Emagine API"
        assert "engine_mode" in body
        assert "is_super_light" in body

    root_res = client.get("/")
    assert root_res.status_code == 200


def test_api_process_image():
    img_bytes = _create_test_image_bytes()
    response = client.post(
        "/process",
        files={"file": ("test.png", img_bytes, "image/png")},
    )
    assert response.status_code == 200
    data = response.json()
    assert "final" in data
    assert "steps" in data
    assert "1_denoise" in data["steps"]
    assert "6_final" in data["steps"]

    final_url = data["final"]
    path_suffix = final_url.split("/output/")[1]
    get_res = client.get(f"/output/{path_suffix}")
    assert get_res.status_code == 200


def test_api_process_stream():
    img_bytes = _create_test_image_bytes()
    response = client.post(
        "/process_stream",
        files={"file": ("test.png", img_bytes, "image/png")},
    )
    assert response.status_code == 200
    lines = [line for line in response.text.split("\n") if line.strip()]
    assert len(lines) >= 8  # analyzing + 6 steps + done


def test_api_encode_and_decode():
    img_bytes = _create_test_image_bytes(w=100, h=100)
    secret_text = "End-to-End API Steganography Test!"

    encode_res = client.post(
        "/encode",
        files={"file": ("test.png", img_bytes, "image/png")},
        data={"message": secret_text},
    )
    assert encode_res.status_code == 200
    encode_data = encode_res.json()
    assert "image_url" in encode_data

    encoded_url = encode_data["image_url"]
    path_suffix = encoded_url.split("/output/")[1]
    get_res = client.get(f"/output/{path_suffix}")
    assert get_res.status_code == 200
    encoded_bytes = get_res.content

    decode_res = client.post(
        "/decode",
        files={"file": ("encoded.png", encoded_bytes, "image/png")},
    )
    assert decode_res.status_code == 200
    assert decode_res.json()["secret_message"] == secret_text


def test_invalid_image_payload_rejected():
    res = client.post(
        "/process",
        files={"file": ("bad.png", b"not-a-valid-image", "image/png")},
    )
    assert res.status_code == 400


def test_empty_upload_rejected():
    res = client.post(
        "/process",
        files={"file": ("empty.png", b"", "image/png")},
    )
    assert res.status_code == 400


def test_oversized_upload_rejected(monkeypatch):
    monkeypatch.setattr(config, "MAX_UPLOAD_BYTES", 1024)
    monkeypatch.setattr(config, "MAX_UPLOAD_MB", 1)
    res = client.post(
        "/process",
        files={"file": ("big.png", b"x" * 2048, "image/png")},
    )
    assert res.status_code == 413


def test_output_path_traversal_rejected():
    res = client.get("/output/..%2F..%2Fapp.py")
    assert res.status_code in (403, 404)
