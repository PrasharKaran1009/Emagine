# Project Roadmap & Stage Triggers

## Stage 1: Pipeline Modernization & Stabilization (Current)
**Scale Target**: Single-node MVP (<100 req/min).
**Exit Criteria**:
- All unit and integration tests passing (`pytest backend/`).
- Concurrent requests safely isolated (UUID paths; no shared directory wipes).
- Neural super-resolution functioning reliably on CPU & GPU without OS binary lock-in.

### Tasks
- [ ] **1.1**: Resolve environment & test failures (`numpy<2`, `opencv-contrib-headless`, fix `steg_bridge` imports).
- [ ] **1.2**: Isolate storage per request UUID and implement async thread offloading.
- [ ] **1.3**: Upgrade upscaler from legacy ESPCN to modern cross-platform ONNX super-resolution.
- [ ] **1.4**: Add process timeouts and in-memory streams to C++ bridge.

---

## Stage 2: Asynchronous Distributed Job Queue
**Trigger**: Concurrent users > 10 OR pipeline latency > 20s.
- [ ] **2.1**: Celery/Redis async task queue with WebSocket/SSE status push.
- [ ] **2.2**: Object storage integration (S3 / R2) with presigned URLs.
- [ ] **2.3**: Dockerized GPU workers with TensorRT/ONNX-CUDA.
