"""Web version: HTTP API for handwriting recognition.

Run from the mnist/ folder:  .venv/bin/uvicorn web_version.server:app --reload
Recognition itself lives in the shared ../recognizer.py; this file only handles HTTP.
"""
import io
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, File, Request, UploadFile
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from PIL import Image, UnidentifiedImageError

from recognizer import MODEL_NAME, get_model, recognize

MAX_BYTES = 2 * 1024 * 1024        # 2 MB upload limit
MAX_SIDE = 4000                    # pixels, either side
ALLOWED_FORMATS = {"PNG", "JPEG"}
# Clients that don't set a type send octet-stream; the real check is on the decoded format.
ALLOWED_CONTENT_TYPES = {"image/png", "image/jpeg", "application/octet-stream", None, ""}


@asynccontextmanager
async def lifespan(_app):
    get_model()  # load once at startup so the first request isn't slow
    yield


app = FastAPI(title="Handwriting Recognition API", version="1", lifespan=lifespan)


class ApiError(Exception):
    def __init__(self, status: int, code: str, message: str):
        self.status, self.code, self.message = status, code, message


def error_response(status: int, code: str, message: str) -> JSONResponse:
    return JSONResponse(status_code=status, content={"error": {"code": code, "message": message}})


@app.exception_handler(ApiError)
async def handle_api_error(_request: Request, exc: ApiError):
    return error_response(exc.status, exc.code, exc.message)


@app.exception_handler(RequestValidationError)
async def handle_validation_error(_request: Request, _exc: RequestValidationError):
    return error_response(400, "missing_image", "Send the image as a multipart form field named 'image'.")


STATIC_DIR = Path(__file__).parent / "static"
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.get("/", include_in_schema=False)
def index():
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/health")
def health():
    return {"status": "ok", "model": MODEL_NAME}


def read_image(data: bytes, content_type: str | None) -> Image.Image:
    if content_type not in ALLOWED_CONTENT_TYPES:
        raise ApiError(415, "unsupported_type", "Only PNG and JPEG images are accepted.")
    try:
        img = Image.open(io.BytesIO(data))
    except UnidentifiedImageError:
        raise ApiError(400, "invalid_image", "The file is not a readable image.")
    if img.format not in ALLOWED_FORMATS:
        raise ApiError(415, "unsupported_type", "Only PNG and JPEG images are accepted.")
    # Check dimensions before decoding pixels, so a huge image can't exhaust memory.
    if max(img.size) > MAX_SIDE:
        raise ApiError(413, "image_too_large", f"Image sides must be at most {MAX_SIDE} px.")
    try:
        img.load()
    except (OSError, SyntaxError):
        raise ApiError(400, "invalid_image", "The image file is damaged or incomplete.")
    return img


@app.post("/v1/recognize")
async def recognize_image(image: UploadFile = File(...)):
    data = await image.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise ApiError(413, "file_too_large", f"Files must be at most {MAX_BYTES // (1024 * 1024)} MB.")
    if not data:
        raise ApiError(400, "invalid_image", "The uploaded file is empty.")
    # The image is only held in memory for this request; it is never stored.
    return recognize(read_image(data, image.content_type))
