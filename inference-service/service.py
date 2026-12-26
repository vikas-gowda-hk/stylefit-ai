"""StyleFit AI inference service: FASHN VTON v1.5 behind one authenticated endpoint.

Runs on a GPU host, separately from the main backend. Images are processed in memory and
never written to disk or logged.
"""

from __future__ import annotations

import hmac
import io
import logging
import os
import threading
import time
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Annotated, Any, Literal

from fastapi import Depends, FastAPI, File, Form, HTTPException, Request, Response, UploadFile
from fastapi.concurrency import run_in_threadpool
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from PIL import Image, ImageOps, UnidentifiedImageError

logging.basicConfig(level=os.environ.get("LOG_LEVEL", "INFO"), format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger("inference")

MODEL_NAME = "fashn-vton-1.5"
CATEGORY = {"upper_body": "tops", "lower_body": "bottoms", "full_body": "one-pieces"}
MAX_BYTES = 12 * 1024 * 1024
Image.MAX_IMAGE_PIXELS = 50_000_000


def load_pipeline() -> Any:
    from fashn_vton import TryOnPipeline  # heavy import: PyTorch and CUDA

    return TryOnPipeline(weights_dir=os.environ.get("WEIGHTS_DIR", "/weights"))


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    if not os.environ.get("INFERENCE_SERVICE_TOKEN"):
        raise RuntimeError("INFERENCE_SERVICE_TOKEN is not set")
    started = time.monotonic()
    app.state.pipeline = await run_in_threadpool(load_pipeline)
    app.state.gpu_lock = threading.Lock()
    logger.info("Model ready in %.0f s", time.monotonic() - started)
    yield


app = FastAPI(title="StyleFit AI inference service", version="1.0.0", lifespan=lifespan)


def authorise(credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(HTTPBearer(auto_error=False))]) -> None:
    supplied = credentials.credentials if credentials else ""
    if not hmac.compare_digest(supplied.encode(), os.environ["INFERENCE_SERVICE_TOKEN"].encode()):
        raise HTTPException(401, "Invalid token")


def read_image(upload: UploadFile) -> Image.Image:
    data = upload.file.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise HTTPException(413, f"{upload.filename} is too large")
    try:
        return ImageOps.exif_transpose(Image.open(io.BytesIO(data), formats=("JPEG", "PNG", "WEBP"))).convert("RGB")
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as exc:
        raise HTTPException(422, f"{upload.filename} is not a readable image") from exc


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "model": MODEL_NAME}


@app.post("/v1/try-on", dependencies=[Depends(authorise)], response_class=Response)
def try_on(
    request: Request,
    person: Annotated[UploadFile, File()],
    garment: Annotated[UploadFile, File()],
    area: Annotated[Literal["upper_body", "lower_body", "full_body"], Form()],
    garment_photo_type: Annotated[Literal["flat-lay", "model"], Form()] = "flat-lay",
    steps: Annotated[int, Form(ge=10, le=50)] = 30,
    seed: Annotated[int, Form(ge=0, le=2**32 - 1)] = 42,
) -> Response:
    """Return one JPEG. Jobs run one at a time, because a single image needs the whole GPU."""
    person_image, garment_image = read_image(person), read_image(garment)
    started = time.monotonic()
    with request.app.state.gpu_lock:
        try:
            output = request.app.state.pipeline(
                person_image=person_image,
                garment_image=garment_image,
                category=CATEGORY[area],
                garment_photo_type=garment_photo_type,
                num_timesteps=steps,
                seed=seed,
            )
        except Exception as exc:
            logger.exception("Inference failed")
            raise HTTPException(500, "Inference failed") from exc
    buffer = io.BytesIO()
    output.images[0].convert("RGB").save(buffer, "JPEG", quality=94)
    logger.info("Generated %s in %.1f s", area, time.monotonic() - started)
    return Response(buffer.getvalue(), media_type="image/jpeg", headers={"X-Model-Name": MODEL_NAME, "Cache-Control": "no-store"})
