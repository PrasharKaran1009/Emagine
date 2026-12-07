import asyncio
import json
import logging
import os
import shutil
import time
import uuid

import cv2
import numpy as np
from fastapi import BackgroundTasks, FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles

from decoding.decode_bridge import decode_message
from encoding.encode_bridge import encode_message
from enhancement.pipeline import process_pipeline, process_pipeline_stream
from enhancement.utils import config

logging.basicConfig(
    level=getattr(logging, config.LOG_LEVEL, logging.INFO),
    format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
)
logger = logging.getLogger("emagine.api")

app = FastAPI(title="Emagine API", version="2.0.0")

# CORS — do not enable credentials when wildcard origin is configured
_allow_credentials = "*" not in config.CORS_ORIGINS
app.add_middleware(
    CORSMiddleware,
    allow_origins=config.CORS_ORIGINS,
    allow_credentials=_allow_credentials,
    allow_methods=["*"],
    allow_headers=["*"],
)

OUTPUT_DIR = config.OUTPUT_DIR
os.makedirs(OUTPUT_DIR, exist_ok=True)

FRONTEND_DIST = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "frontend", "dist")
)
if os.path.exists(os.path.join(FRONTEND_DIST, "assets")):
    app.mount(
        "/assets",
        StaticFiles(directory=os.path.join(FRONTEND_DIST, "assets")),
        name="frontend_assets",
    )


def _is_within_directory(base_dir: str, target_path: str) -> bool:
    """Safely verify that target_path resolves strictly inside base_dir."""
    try:
        base_real = os.path.realpath(base_dir)
        target_real = os.path.realpath(target_path)
        return os.path.commonpath([base_real, target_real]) == base_real
    except ValueError:
        return False


async def _read_upload_bounded(file: UploadFile) -> bytes:
    """
    Read uploaded file contents while enforcing MAX_UPLOAD_BYTES to prevent OOM
    on memory-constrained cloud hosts.
    """
    chunks = []
    total = 0
    chunk_size = 256 * 1024  # 256 KB
    while True:
        chunk = await file.read(chunk_size)
        if not chunk:
            break
        total += len(chunk)
        if total > config.MAX_UPLOAD_BYTES:
            raise HTTPException(
                status_code=413,
                detail=f"Uploaded file exceeds maximum allowed size of {config.MAX_UPLOAD_MB} MB.",
            )
        chunks.append(chunk)

    data = b"".join(chunks)
    if not data:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")
    return data


def prune_expired_outputs(max_age_seconds: int = config.OUTPUT_TTL_SECONDS):
    """
    Background task that removes ephemeral session directories and files
    older than max_age_seconds (default 1 hour).
    """
    now = time.time()
    try:
        for entry in os.scandir(OUTPUT_DIR):
            if entry.name == ".gitkeep":
                continue
            try:
                if (now - entry.stat().st_mtime) <= max_age_seconds:
                    continue
                if entry.is_dir():
                    shutil.rmtree(entry.path, ignore_errors=True)
                elif entry.is_file():
                    os.remove(entry.path)
            except OSError:
                continue
    except OSError as exc:
        logger.warning("Cache pruning failed: %s", exc)


@app.get("/health")
@app.get("/api/health")
async def health_check():
    mode = getattr(config, "ENGINE_MODE", "super_light")
    return {
        "service": "Emagine API",
        "version": "2.0.0",
        "status": "healthy",
        "engine_mode": mode,
        "is_super_light": mode == "super_light",
        "description": (
            "Super-Light Setup (Link-Ready DIP)"
            if mode == "super_light"
            else "Better Alternative (Neural / GPU Engine)"
        ),
        "timestamp": time.time(),
    }


@app.post("/process")
async def process_image(
    request: Request,
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
):
    background_tasks.add_task(prune_expired_outputs)
    try:
        contents = await _read_upload_bounded(file)
        nparr = np.frombuffer(contents, np.uint8)
        image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

        if image is None:
            return JSONResponse(status_code=400, content={"message": "Invalid image payload"})

        request_id = uuid.uuid4().hex[:12]
        session_dir = os.path.join(OUTPUT_DIR, request_id)
        os.makedirs(session_dir, exist_ok=True)

        final_image, steps = await asyncio.to_thread(process_pipeline, image)

        base_url = str(request.base_url).rstrip("/")
        step_urls = {}
        for name, img in steps.items():
            path = os.path.join(session_dir, f"{name}.jpg")
            cv2.imwrite(path, img)
            step_urls[name] = f"{base_url}/output/{request_id}/{name}.jpg"

        final_path = os.path.join(session_dir, "result.jpg")
        cv2.imwrite(final_path, final_image)

        return {
            "final": f"{base_url}/output/{request_id}/result.jpg",
            "steps": step_urls,
        }

    except HTTPException:
        raise
    except Exception:
        logger.exception("Unhandled error in /process")
        return JSONResponse(
            status_code=500,
            content={"message": "Internal server error while processing image."},
        )


@app.post("/process_stream")
async def process_image_stream(
    request: Request,
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
):
    background_tasks.add_task(prune_expired_outputs)
    try:
        contents = await _read_upload_bounded(file)
        nparr = np.frombuffer(contents, np.uint8)
        image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

        if image is None:
            return JSONResponse(status_code=400, content={"message": "Invalid image payload"})

        request_id = uuid.uuid4().hex[:12]
        session_dir = os.path.join(OUTPUT_DIR, request_id)
        os.makedirs(session_dir, exist_ok=True)

        base_url = str(request.base_url).rstrip("/")

        def stream_generator():
            try:
                yield json.dumps({"status": "analyzing", "session_id": request_id}) + "\n"

                for step_name, step_image in process_pipeline_stream(image):
                    path = os.path.join(session_dir, f"{step_name}.jpg")
                    cv2.imwrite(path, step_image)
                    url = f"{base_url}/output/{request_id}/{step_name}.jpg"

                    yield json.dumps({
                        "step": step_name,
                        "url": url,
                        "status": "processing",
                    }) + "\n"

                yield json.dumps({"status": "done", "session_id": request_id}) + "\n"

            except Exception:
                logger.exception("Unhandled error while streaming session %s", request_id)
                yield json.dumps({"error": "Failed to complete image enhancement stream."}) + "\n"

        return StreamingResponse(stream_generator(), media_type="application/x-ndjson")

    except HTTPException:
        raise
    except Exception:
        logger.exception("Unhandled error in /process_stream")
        return JSONResponse(
            status_code=500,
            content={"message": "Internal server error while starting image stream."},
        )


@app.post("/encode")
async def process_encode(
    request: Request,
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    message: str = Form(...),
):
    background_tasks.add_task(prune_expired_outputs)
    if not message:
        raise HTTPException(status_code=400, detail="Secret message cannot be empty.")

    temp_input_path = None
    try:
        contents = await _read_upload_bounded(file)
        temp_id = uuid.uuid4().hex
        temp_input_path = os.path.join(OUTPUT_DIR, f"temp_in_{temp_id}.img")

        with open(temp_input_path, "wb") as f:
            f.write(contents)

        out_img = await asyncio.to_thread(encode_message, temp_input_path, message)

        out_filename = f"encoded_{temp_id}.png"
        out_path = os.path.join(OUTPUT_DIR, out_filename)
        out_img.save(out_path, format="PNG")

        base_url = str(request.base_url).rstrip("/")
        return {
            "image_url": f"{base_url}/output/{out_filename}",
            "message": "Encoded successfully",
        }
    except HTTPException:
        raise
    except Exception:
        logger.exception("Unhandled error in /encode")
        return JSONResponse(
            status_code=500,
            content={"message": "Internal server error while encoding message."},
        )
    finally:
        if temp_input_path and os.path.exists(temp_input_path):
            try:
                os.remove(temp_input_path)
            except OSError:
                pass


@app.post("/decode")
async def process_decode(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
):
    background_tasks.add_task(prune_expired_outputs)
    temp_input_path = None
    try:
        contents = await _read_upload_bounded(file)
        temp_id = uuid.uuid4().hex
        temp_input_path = os.path.join(OUTPUT_DIR, f"temp_in_{temp_id}.img")

        with open(temp_input_path, "wb") as f:
            f.write(contents)

        secret_message = await asyncio.to_thread(decode_message, temp_input_path)

        return {"secret_message": secret_message}
    except HTTPException:
        raise
    except Exception:
        logger.exception("Unhandled error in /decode")
        return JSONResponse(
            status_code=500,
            content={"message": "Internal server error while decoding image."},
        )
    finally:
        if temp_input_path and os.path.exists(temp_input_path):
            try:
                os.remove(temp_input_path)
            except OSError:
                pass


@app.get("/output/{filename:path}")
def get_output(filename: str):
    candidate = os.path.join(OUTPUT_DIR, filename)
    if not _is_within_directory(OUTPUT_DIR, candidate):
        raise HTTPException(status_code=403, detail="Access denied")
    if not os.path.exists(candidate) or os.path.isdir(candidate):
        raise HTTPException(status_code=404, detail="File not found")
    return FileResponse(candidate)


@app.get("/")
def root():
    index_html = os.path.join(FRONTEND_DIST, "index.html")
    if os.path.exists(index_html):
        return FileResponse(index_html)
    return {
        "service": "Emagine API",
        "status": "healthy",
        "version": "2.0.0",
    }


@app.get("/{full_path:path}")
def serve_spa(full_path: str):
    if full_path.startswith((
        "output", "process", "encode", "decode", "api", "health", "docs", "openapi.json", "redoc"
    )):
        raise HTTPException(status_code=404, detail="Endpoint not found")

    candidate = os.path.join(FRONTEND_DIST, full_path)
    if (
        _is_within_directory(FRONTEND_DIST, candidate)
        and os.path.exists(candidate)
        and os.path.isfile(candidate)
    ):
        return FileResponse(candidate)

    index_html = os.path.join(FRONTEND_DIST, "index.html")
    if os.path.exists(index_html):
        return FileResponse(index_html)

    raise HTTPException(status_code=404, detail="Page not found")
