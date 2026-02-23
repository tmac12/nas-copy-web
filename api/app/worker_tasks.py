import json
import shlex
import subprocess
from pathlib import Path

from app.db import get_conn
from app.safety import ensure_under_root
from app.settings import NAS_ROOT, SOURCE_ROOTS


def _append_log(job_id: str, line: str) -> None:
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO job_logs (job_id, line) VALUES (%s, %s)",
                (job_id, line[:2000]),
            )
            cur.execute(
                "UPDATE jobs SET log_tail = %s, updated_at = NOW() WHERE id = %s",
                (line[:2000], job_id),
            )


def _set_status(job_id: str, status: str, progress: int, error: str | None = None) -> None:
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "UPDATE jobs SET status = %s, progress = %s, error = %s, updated_at = NOW() WHERE id = %s",
                (status, progress, error, job_id),
            )


def run_copy_job(job_id: str) -> None:
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT source_id, selected_paths, year, project_name FROM jobs WHERE id = %s",
                (job_id,),
            )
            row = cur.fetchone()

    if not row:
        return

    source_id, selected_paths, year, project_name = row
    source_root = Path(SOURCE_ROOTS[source_id]).resolve()
    dest_dir = (Path(NAS_ROOT) / year / project_name).resolve()
    dest_dir.mkdir(parents=True, exist_ok=True)

    paths = selected_paths if isinstance(selected_paths, list) else json.loads(selected_paths)
    total = max(len(paths), 1)
    _set_status(job_id, "running", 0)

    for idx, rel_path in enumerate(paths, start=1):
        src = ensure_under_root(source_root, rel_path)
        if not src.exists():
            raise FileNotFoundError(f"source not found: {src}")

        cmd = [
            "rsync",
            "-a",
            "--info=progress2",
            "--no-owner",
            "--no-group",
            str(src),
            str(dest_dir),
        ]
        _append_log(job_id, f"running: {shlex.join(cmd)}")

        process = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1,
        )

        assert process.stdout is not None
        for line in process.stdout:
            if line.strip():
                _append_log(job_id, line.strip())

        rc = process.wait()
        if rc != 0:
            _set_status(job_id, "failed", int((idx - 1) / total * 100), f"rsync exit code {rc}")
            return

        _set_status(job_id, "running", int(idx / total * 100))

    _set_status(job_id, "done", 100)
