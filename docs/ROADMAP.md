# Emagine — Engineering Roadmap

This roadmap tracks remaining technical debt, prioritized improvements, and future scaling milestones.

---

## Priority 1 — Repository Hygiene (Optional Future Optimization)

1. **Migrate Optional `better_alternative/` Binaries to Git LFS or Release Downloads**:
   - Duplicate model assets in `backend/enhancement/tools/` have been removed and optional dependencies split into `better_alternative/requirements.txt`. Moving the remaining ~65 MB archive in `better_alternative/` to Git LFS or release assets would further reduce repository clone size.

---

## Priority 2 — Quality, Observability & Developer Experience

3. **Add Automated CI Workflow (`.github/workflows/ci.yml`)**:
   - Run `pytest backend/tests`, `npm run lint --prefix frontend`, and `npm run build --prefix frontend` automatically on pull requests and pushes to `main`.
4. **Add Frontend Unit / Component Tests**:
   - Introduce Vitest + React Testing Library for `emagineApi.js` (NDJSON line-buffering edge cases), `ImageSlider.jsx`, and `Enhancement.jsx` step comparisons.
5. **Rate Limiting & Abuse Protection**:
   - Add per-IP rate limiting (e.g., `slowapi` or reverse-proxy rules) on compute-heavy `POST /process`, `/process_stream`, `/encode`, and `/decode` endpoints.
6. **Optional Steganography Payload Encryption**:
   - Currently steganography provides obscurity (dual-layer LSB) without cryptographic encryption. Adding optional passphrase-based AES-GCM / Fernet encryption prior to bit-plane embedding would provide confidentiality if carrier inspection occurs.

---

## Priority 3 — Scale-Out & Dedicated Infrastructure (When Traffic Grows)

7. **Dedicated Container / VPS Deployment (`EMAGINE_ENGINE_MODE=better_alternative`)**:
   - Add a verified `Dockerfile` and `docker-compose.yml` for deploying the neural Real-ESRGAN + compiled C++17 engine on a host with ≥ 2 GB RAM (or GPU).
8. **Object Storage & Distributed Workers** *(Trigger: > 10 concurrent users or multi-instance horizontal scaling)*:
   - Move ephemeral session artifacts from local `backend/output/` to S3 / Cloudflare R2 with lifecycle expiration rules and presigned URLs.
   - Offload heavy neural inference jobs to a background job queue (Redis + Celery / ARQ) with SSE or WebSocket progress updates.
