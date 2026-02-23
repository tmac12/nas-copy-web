import json
import uuid
from datetime import datetime, timezone
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from app.db import get_conn, init_db
from app.queueing import get_queue
from app.safety import ensure_under_root, validate_project_name, validate_year
from app.settings import SOURCE_LABELS, SOURCE_ROOTS
from app.worker_tasks import run_copy_job

app = FastAPI(title="NAS Copy Tool", version="0.1.0")

STATIC_DIR = Path(__file__).resolve().parent / "static"
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


class CopyRequest(BaseModel):
    source_id: str
    selected_paths: list[str] = Field(min_length=1)
    year: str
    project_name: str


@app.on_event("startup")
def startup() -> None:
    init_db()


@app.get("/")
def index() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/sources")
def get_sources() -> list[dict[str, str]]:
    out = []
    for source_id in SOURCE_ROOTS:
        out.append(
            {
                "id": source_id,
                "label": SOURCE_LABELS.get(source_id, source_id),
            }
        )
    return out


@app.get("/files")
def list_files(
    source_id: str,
    path: str = "/",
    q: str | None = None,
    ext: str | None = None,
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
) -> dict:
    if source_id not in SOURCE_ROOTS:
        raise HTTPException(status_code=400, detail="unknown source_id")

    root = Path(SOURCE_ROOTS[source_id])
    try:
        target = ensure_under_root(root, path)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    if not target.exists() or not target.is_dir():
        raise HTTPException(status_code=404, detail="folder not found")

    exts = None
    if ext:
        exts = {part.strip().lower() for part in ext.split(",") if part.strip()}

    items: list[dict] = []
    for entry in target.iterdir():
        rel = "/" + str(entry.relative_to(root.resolve())).replace("\\", "/")
        item = {
            "name": entry.name,
            "type": "dir" if entry.is_dir() else "file",
            "path": rel,
        }
        if entry.is_file():
            stat = entry.stat()
            item["size"] = stat.st_size
            item["mtime"] = datetime.fromtimestamp(stat.st_mtime, tz=timezone.utc).isoformat()

        if q and q.lower() not in entry.name.lower():
            continue
        if exts and entry.is_file() and Path(entry.name).suffix.lower() not in exts:
            continue
        items.append(item)

    items.sort(key=lambda x: (x["type"] != "dir", x["name"].lower()))
    sliced = items[offset : offset + limit]
    return {"items": sliced, "total": len(items)}


@app.post("/jobs/copy")
def create_copy_job(payload: CopyRequest) -> dict[str, str]:
    if payload.source_id not in SOURCE_ROOTS:
        raise HTTPException(status_code=400, detail="unknown source_id")

    try:
        validate_year(payload.year)
        validate_project_name(payload.project_name)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    root = Path(SOURCE_ROOTS[payload.source_id])
    checked_paths = []
    for rel in payload.selected_paths:
        try:
            resolved = ensure_under_root(root, rel)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=f"bad path {rel}: {exc}") from exc
        if not resolved.exists():
            raise HTTPException(status_code=400, detail=f"not found: {rel}")
        checked_paths.append(rel)

    job_id = str(uuid.uuid4())
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO jobs (id, status, source_id, selected_paths, year, project_name, progress)
                VALUES (%s, 'queued', %s, %s::jsonb, %s, %s, 0)
                """,
                (
                    job_id,
                    payload.source_id,
                    json.dumps(checked_paths),
                    payload.year,
                    payload.project_name,
                ),
            )

    queue = get_queue()
    queue.enqueue(run_copy_job, job_id, job_timeout=60 * 60 * 24)
    return {"job_id": job_id, "status": "queued"}


@app.get("/jobs/{job_id}")
def get_job(job_id: str) -> dict:
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT id, status, source_id, selected_paths, year, project_name, progress, log_tail, error,
                       created_at, updated_at
                FROM jobs WHERE id = %s
                """,
                (job_id,),
            )
            row = cur.fetchone()

    if not row:
        raise HTTPException(status_code=404, detail="job not found")

    return {
        "job_id": str(row[0]),
        "status": row[1],
        "source_id": row[2],
        "selected_paths": row[3],
        "year": row[4],
        "project_name": row[5],
        "progress": row[6],
        "log_tail": row[7],
        "error": row[8],
        "created_at": row[9].isoformat(),
        "updated_at": row[10].isoformat(),
    }
