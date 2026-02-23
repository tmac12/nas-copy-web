# Changelog

All notable changes to this project will be documented in this file.

## [v0.1.0] - 2026-02-23

### Added
- FastAPI backend with endpoints for sources, file listing, copy job creation, and job status.
- Worker process using RQ + Redis to execute asynchronous `rsync` copy jobs.
- PostgreSQL persistence for jobs and job log tail.
- Web UI with folder navigation, file selection, destination preview, and live job progress.
- Auto-default `project_name` from selected file/folder name in the UI.
- Dockerized stack (`api`, `worker`, `db`, `redis`) with environment-driven configuration.
- GitHub CI workflow for Python compile checks and Docker Compose config validation.
- License, `.env.example`, and `.dockerignore` for open-source readiness.

### Security
- Source roots whitelist and canonical path validation to prevent path traversal.
- Input validation for `year` and `project_name`.
