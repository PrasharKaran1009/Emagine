import cv2
import numpy as np
import os
import time
import shutil
import json
import uuid
import asyncio
from fastapi import FastAPI, UploadFile, File, Form, HTTPException, Request, BackgroundTasks
from fastapi.responses import JSONResponse, FileResponse, StreamingResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from enhancement.utils import config
from enhancement.pipeline import process_pipeline, process_pipeline_stream
from enhancement.utils.resource_decision import decision_maker
from encoding.encode_bridge import encode_message
from decoding.decode_bridge import decode_message

app = FastAPI(title="Emagine API", version="2.0.0")

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

OUTPUT_DIR = os.path.abspath("output")
os.makedirs(OUTPUT_DIR, exist_ok=True)

# Mount StaticFiles for direct high-speed HTTP static asset delivery
app.mount("/static_output", StaticFiles(directory=OUTPUT_DIR), name="static_output")

FRONTEND_DIST = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "frontend", "dist"))
if os.path.exists(os.path.join(FRONTEND_DIST, "assets")):
    app.mount("/assets", StaticFiles(directory=os.path.join(FRONTEND_DIST, "assets")), name="frontend_assets")


def prune_expired_outputs(max_age_seconds: int = 3600):
    """
    Background worker that prunes temporary session directories and files
    older than max_age_seconds (default 1 hour), guaranteeing non-blocking disk hygiene.
    """
    now = time.time()
    try:
        for entry in os.scandir(OUTPUT_DIR):
            try:
                if entry.is_dir():
                    if (now - entry.stat().st_mtime) > max_age_seconds:
                        shutil.rmtree(entry.path, ignore_errors=True)
                elif entry.is_file():
                    if (now - entry.stat().st_mtime) > max_age_seconds:
                        os.remove(entry.path)
            except Exception:
                pass
    except Exception as e:
        print(f"Error during cache pruning: {e}")


@app.get("/health")
@app.get("/api/health")
async def health_check():
    mode = getattr(config, "ENGINE_MODE", "super_light")
    return {
        "status": "healthy",
        "engine_mode": mode,
        "is_super_light": (mode == "super_light"),
        "description": "Super-Light Setup (Link-Ready DIP)" if mode == "super_light" else "Better Alternative (Neural / GPU Engine)",
        "timestamp": time.time(),
    }


@app.post("/process")
async def process_image(request: Request, background_tasks: BackgroundTasks, file: UploadFile = File(...)):
    background_tasks.add_task(prune_expired_outputs)
    try:
        contents = await file.read()
        nparr = np.frombuffer(contents, np.uint8)
        image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

        if image is None:
            return JSONResponse(status_code=400, content={"message": "Invalid image payload"})

        # Session-isolated directory for multi-user concurrency
        request_id = uuid.uuid4().hex[:12]
        session_dir = os.path.join(OUTPUT_DIR, request_id)
        os.makedirs(session_dir, exist_ok=True)

        # Offload heavy CV pipeline to threadpool to avoid event loop starvation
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
            "steps": step_urls
        }

    except Exception as e:
        return JSONResponse(status_code=500, content={"message": str(e)})


@app.post("/process_stream")
async def process_image_stream(request: Request, background_tasks: BackgroundTasks, file: UploadFile = File(...)):
    background_tasks.add_task(prune_expired_outputs)
    try:
        contents = await file.read()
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
                        "status": "processing"
                    }) + "\n"
                    
                yield json.dumps({"status": "done", "session_id": request_id}) + "\n"
                
            except Exception as e:
                yield json.dumps({"error": str(e)}) + "\n"

        return StreamingResponse(stream_generator(), media_type="application/x-ndjson")

    except Exception as e:
        return JSONResponse(status_code=500, content={"message": str(e)})


@app.post("/encode")
async def process_encode(request: Request, background_tasks: BackgroundTasks, file: UploadFile = File(...), message: str = Form(...)):
    background_tasks.add_task(prune_expired_outputs)
    temp_input_path = None
    try:
        temp_id = uuid.uuid4().hex
        ext = os.path.splitext(file.filename or "")[1] or ".png"
        temp_input_path = os.path.join(OUTPUT_DIR, f"temp_in_{temp_id}{ext}")
        
        contents = await file.read()
        with open(temp_input_path, "wb") as f:
            f.write(contents)
            
        out_img = await asyncio.to_thread(encode_message, temp_input_path, message)
            
        out_filename = f"encoded_{temp_id}.png"
        out_path = os.path.join(OUTPUT_DIR, out_filename)
        out_img.save(out_path)
        
        base_url = str(request.base_url).rstrip("/")
        return {
            "image_url": f"{base_url}/output/{out_filename}",
            "message": "Encoded successfully"
        }
    except HTTPException as he:
        raise he
    except Exception as e:
        return JSONResponse(status_code=500, content={"message": str(e)})
    finally:
        if temp_input_path and os.path.exists(temp_input_path):
            try: os.remove(temp_input_path)
            except: pass


@app.post("/decode")
async def process_decode(background_tasks: BackgroundTasks, file: UploadFile = File(...)):
    background_tasks.add_task(prune_expired_outputs)
    temp_input_path = None
    try:
        temp_id = uuid.uuid4().hex
        ext = os.path.splitext(file.filename or "")[1] or ".png"
        temp_input_path = os.path.join(OUTPUT_DIR, f"temp_in_{temp_id}{ext}")
        
        contents = await file.read()
        with open(temp_input_path, "wb") as f:
            f.write(contents)
            
        secret_message = await asyncio.to_thread(decode_message, temp_input_path)
        
        return {
            "secret_message": secret_message
        }
    except HTTPException as he:
        raise he
    except Exception as e:
        return JSONResponse(status_code=500, content={"message": str(e)})
    finally:
        if temp_input_path and os.path.exists(temp_input_path):
            try: os.remove(temp_input_path)
            except: pass


@app.get("/output/{filename:path}")
def get_output(filename: str):
    safe_path = os.path.normpath(os.path.join(OUTPUT_DIR, filename))
    # Directory traversal prevention
    if not safe_path.startswith(OUTPUT_DIR):
        raise HTTPException(status_code=403, detail="Access denied")
    if not os.path.exists(safe_path) or os.path.isdir(safe_path):
        raise HTTPException(status_code=404, detail="File not found")
    return FileResponse(safe_path)


@app.get("/api/health")
def health():
    return {
        "service": "Emagine API",
        "status": "healthy",
        "version": "2.0.0"
    }


@app.get("/")
def root():
    if os.path.exists(os.path.join(FRONTEND_DIST, "index.html")):
        return FileResponse(os.path.join(FRONTEND_DIST, "index.html"))
    return {
        "service": "Emagine API",
        "status": "healthy",
        "version": "2.0.0"
    }


@app.get("/{full_path:path}")
def serve_spa(full_path: str):
    # Don't intercept API or output paths
    if full_path.startswith(("output", "static_output", "process", "encode", "decode", "api", "docs", "openapi.json")):
        raise HTTPException(status_code=404, detail="Endpoint not found")

    file_path = os.path.normpath(os.path.join(FRONTEND_DIST, full_path))
    if os.path.exists(file_path) and os.path.isfile(file_path) and file_path.startswith(FRONTEND_DIST):
        return FileResponse(file_path)

    index_html = os.path.join(FRONTEND_DIST, "index.html")
    if os.path.exists(index_html):
        return FileResponse(index_html)

    raise HTTPException(status_code=404, detail="Page not found")
