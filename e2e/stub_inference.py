"""A stand-in for the GPU service, used only by the end-to-end test.

It speaks the same HTTP contract as `inference-service`, but instead of running a model it
returns the uploaded photo with "TEST STUB, NOT AN AI RESULT" printed across it.
"""

import io
import time
from typing import Annotated

from fastapi import FastAPI, File, Header, HTTPException, Response, UploadFile
from PIL import Image, ImageDraw, ImageFont, ImageOps

app = FastAPI()


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/v1/try-on")
def try_on(person: Annotated[UploadFile, File()], garment: Annotated[UploadFile, File()], authorization: Annotated[str, Header()]) -> Response:
    if authorization != "Bearer e2e-token":
        raise HTTPException(401)
    time.sleep(3)  # long enough to see the waiting state
    photo = ImageOps.grayscale(Image.open(person.file)).convert("RGB")
    piece = Image.open(garment.file).convert("RGB").resize((photo.width // 4, photo.width // 3))
    photo.paste(piece, (16, photo.height - piece.height - 16))
    draw = ImageDraw.Draw(photo)
    font = ImageFont.load_default(photo.width // 19)
    for y in range(photo.height // 6, photo.height, photo.height // 3):
        draw.rectangle((0, y, photo.width, y + photo.width // 12), fill="#a81f36")
        draw.text((photo.width // 2, y + photo.width // 24), "TEST STUB, NOT AN AI RESULT", fill="white", font=font, anchor="mm")
    buffer = io.BytesIO()
    photo.save(buffer, "JPEG")
    return Response(buffer.getvalue(), media_type="image/jpeg", headers={"X-Model-Name": "test-stub"})
