"""Return technique candidates from guitar note spans and separated audio."""
import io
import json
import threading
from pathlib import Path

import numpy as np
import soundfile as sf
from fastapi import FastAPI, UploadFile, File, Form, HTTPException

from guitar_separation import GuitarSeparator, CHECKPOINT
from tab_pitch_inference import MODEL_ID, Predictor, spans_from_notes

app = FastAPI(title="Guitar technique research prototype")
backend_config = Path(__file__).parent / "active-backend.json"
artifact = Path(__file__).parent / "tab-pitch-data/expanded-technique/classifier.pt"
separator = GuitarSeparator()
lock = threading.Lock()
bundle = None
loaded_key = None
DISABLED_DETAIL = "Automatic technique analysis is turned off."


def backend_selection():
    settings = json.loads(backend_config.read_text(encoding="utf-8")) if backend_config.exists() else {}
    kind = settings.get("backend", "tab_pitch")
    if kind == "disabled":
        return kind, None
    if kind != "tab_pitch":
        raise ValueError("Unsupported technique backend")
    root = Path(__file__).resolve().parent
    path = (root / settings.get("artifact", str(artifact.relative_to(root)))).resolve()
    if not path.is_relative_to(root):
        raise ValueError("Technique artifact must stay inside the local model directory")
    return kind, path


@app.get("/health")
def health():
    try:
        kind, path = backend_selection()
    except (ValueError, KeyError, OSError):
        return {"available": False, "detail": "Invalid local technique backend configuration"}
    if kind == "disabled":
        return {"available": False, "backend": kind, "detail": DISABLED_DETAIL}
    return {
        "available": path.exists() and CHECKPOINT.exists(),
        "backend": kind,
        "model": "TAB pitch-span CNN-BiGRU CRNN",
        "requires_muscriptor_notes": True,
        "separation": {"model": "htdemucs_6s", "stem": "guitar", "available": CHECKPOINT.exists()},
    }


@app.post("/analyze")
def analyze(file: UploadFile = File(...), notes: str | None = Form(None)):
    global bundle, loaded_key
    try:
        kind, path = backend_selection()
    except (ValueError, KeyError, OSError):
        raise HTTPException(503, "Invalid local technique backend configuration")
    if kind == "disabled":
        raise HTTPException(503, DISABLED_DETAIL)
    if not path.exists():
        raise HTTPException(503, "Technique classifier has not been trained.")
    if not lock.acquire(blocking=False):
        raise HTTPException(409, "Technique analysis is busy.")
    try:
        content = file.file.read(100 * 1024 * 1024 + 1)
        if len(content) > 100 * 1024 * 1024:
            raise HTTPException(413, "Audio exceeds 100 MB")
        try:
            audio, rate = sf.read(io.BytesIO(content), dtype="float32", always_2d=True)
        except (RuntimeError, ValueError):
            raise HTTPException(400, "Could not decode audio")
        duration = len(audio) / rate
        if duration > 300:
            raise HTTPException(413, "Audio exceeds 5 minutes")
        if not audio.size or not np.isfinite(audio).all():
            raise HTTPException(400, "Empty or invalid audio")
        try:
            spans = spans_from_notes(notes, duration)
        except (ValueError, TypeError, OverflowError) as error:
            raise HTTPException(400, str(error))
        try:
            guitar, rate, separation = separator.separate(audio, rate, content)
        except (ValueError, RuntimeError, ImportError) as error:
            raise HTTPException(503, f"Guitar separation failed; original mix was not analyzed. {error}")
        key = (kind, str(path), path.stat().st_mtime_ns)
        if bundle is None or loaded_key != key:
            candidate = Predictor(path)
            bundle, loaded_key = candidate, key
        return {
            "model": MODEL_ID, "architecture": "crnn", "backend": kind,
            "probability_method": "uncalibrated_sigmoid",
            "candidates": bundle.predict(guitar.mean(axis=1), rate, spans),
            "automatic_note_assignment": True, "input_source": "separated_guitar",
            "separation": separation,
            "warning": "Experimental pitch-span predictions. Mixed-song and ordinary playing accuracy is unverified.",
        }
    finally:
        lock.release()


if __name__ == "__main__":
    import torch
    import uvicorn
    torch.set_num_threads(4)
    uvicorn.run(app, host="127.0.0.1", port=8224)
