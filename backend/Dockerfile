# CyberSentinel AI backend — LOCAL DEVELOPMENT image (P1-T11, Docker Development Foundation).
#
# This is not a production image. It installs dev/test tooling, runs with --reload, and is built to
# be used with a source bind mount (see docker-compose.yml). A hardened, minimal production image is
# separate, later work (plan.md Phase 16, P16-T01) and should not reuse this file as-is.

FROM python:3.11-slim-bookworm

# Fail fast and predictably; no compiled .pyc clutter in a container that's rebuilt often;
# no pip cache or version-check network call (keeps builds smaller and avoids a needless request).
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

# Least privilege: a dedicated, unprivileged, non-login user. Created before installing dependencies
# so the final chown below is cheap (only app code, not the Python install, needs re-owning).
RUN groupadd --system app && \
    useradd --system --gid app --home-dir /app --shell /usr/sbin/nologin app

# Dependencies first (own layer) so editing application code doesn't invalidate the pip-install cache.
# requirements-dev.txt pulls in requirements.txt (see its `-r requirements.txt` line), giving this dev
# image pytest/httpx/pytest-cov too, so `docker compose exec backend pytest` works out of the box.
COPY requirements.txt requirements-dev.txt ./
RUN pip install --no-cache-dir -r requirements-dev.txt

# Baseline copy of the source (so the image is runnable standalone, e.g. in CI, without a bind mount).
# docker-compose.yml overlays ./backend/app and ./backend/tests on top of this for live editing.
COPY app ./app
COPY tests ./tests
COPY pyproject.toml ./

RUN chown -R app:app /app
USER app

EXPOSE 8000

# No curl/wget added just for this: Python's stdlib can make the request, keeping the image minimal.
HEALTHCHECK --interval=10s --timeout=3s --start-period=5s --retries=3 \
    CMD python -c "import sys,urllib.request; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=2).status == 200 else 1)"

# --reload is dev-only behavior (re-executes on file change; not meant for production).
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]
