"""Minimal FastAPI runtime for the CodeBug Agents Bot service.

This module intentionally exposes only health/status endpoints for the first
Render deployment. Telegram, agents, Codex CLI, and memory integration are
deferred to later milestones.
"""

from fastapi import FastAPI


app = FastAPI(
    title="CodeBug Agents Bot",
    version="0.1.0",
    description="Minimal health server for the future Telegram AI agents bot.",
)


@app.get("/")
def root() -> dict[str, str]:
    """Return basic service availability information."""
    return {"service": "CodeBug Agents Bot", "status": "running"}


@app.get("/health")
def health() -> dict[str, str]:
    """Return a lightweight health check for Render and external pingers."""
    return {"status": "ok"}


@app.get("/status")
def status() -> dict[str, str]:
    """Return basic service metadata."""
    return {"service": "codebug-agents-bot", "status": "ok", "version": "0.1.0"}
