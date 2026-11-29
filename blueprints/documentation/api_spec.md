# API Specification & Protocol Reference

## 1. REST Endpoints

### `POST /process`
Executes complete sequential image enhancement and returns static URLs.
- **Request**: Multipart Form Data
  - `file`: Image binary (`image/jpeg`, `image/png`, etc.)
- **Response**: JSON `200 OK`
```json
{
  "final": "http://localhost:8000/output/{request_id}/result.jpg",
  "steps": {
    "1_denoise": "http://localhost:8000/output/{request_id}/1_denoise.jpg",
    "2_upscale": "http://localhost:8000/output/{request_id}/2_upscale.jpg",
    "3_clahe": "http://localhost:8000/output/{request_id}/3_clahe.jpg",
    "4_color": "http://localhost:8000/output/{request_id}/4_color.jpg",
    "5_sharpen": "http://localhost:8000/output/{request_id}/5_sharpen.jpg"
  }
}
```

### `POST /process_stream`
Streams progressive pipeline execution using Newline-Delimited JSON (NDJSON).
- **Request**: Multipart Form Data
  - `file`: Image binary
- **Response**: `application/x-ndjson` stream
```json
{"status": "analyzing"}
{"step": "1_denoise", "url": "http://localhost:8000/output/{id}/1_denoise.jpg", "status": "processing"}
{"step": "2_upscale", "url": "http://localhost:8000/output/{id}/2_upscale.jpg", "status": "processing"}
{"step": "3_clahe", "url": "http://localhost:8000/output/{id}/3_clahe.jpg", "status": "processing"}
{"step": "4_color", "url": "http://localhost:8000/output/{id}/4_color.jpg", "status": "processing"}
{"step": "5_sharpen", "url": "http://localhost:8000/output/{id}/5_sharpen.jpg", "status": "processing"}
{"status": "done"}
```

### `POST /encode`
Embeds secret text into an uploaded cover image.
- **Request**: Multipart Form Data
  - `file`: Image binary
  - `message`: String text payload
- **Response**: JSON `200 OK`
```json
{
  "image_url": "http://localhost:8000/output/{id}/encoded_{uuid}.png",
  "message": "Encoded successfully"
}
```

### `POST /decode`
Extracts secret text from an encoded cover image.
- **Request**: Multipart Form Data
  - `file`: Image binary (lossless PNG)
- **Response**: JSON `200 OK`
```json
{
  "secret_message": "Decoded plain text payload"
}
```
- **Error**: `400 Bad Request` if watermark or signature check fails.
