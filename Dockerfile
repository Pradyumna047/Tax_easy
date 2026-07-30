# Single image serving both the React UI and the FastAPI backend, so one free-tier
# service covers the whole app and the browser never needs cross-origin requests.

# --- Stage 1: build the frontend -------------------------------------------------
FROM node:20-slim AS frontend-build

WORKDIR /build
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build


# --- Stage 2: runtime ------------------------------------------------------------
FROM python:3.11-slim

# Hugging Face Spaces runs containers as uid 1000; matching it keeps the app's data
# directory writable (needed for the analytics SQLite file).
RUN useradd --create-home --uid 1000 user

WORKDIR /app

COPY backend/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

# Backend code plus the committed Chroma vector store under data/chroma.
COPY backend/ ./
# Built UI, picked up by settings.static_dir and served by FastAPI.
COPY --from=frontend-build /build/dist ./static

RUN chown -R user:user /app
USER user

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

# 7860 is the Hugging Face Spaces default; hosts that inject their own $PORT
# (Render, Cloud Run, Fly) are handled by the fallback below.
ENV PORT=7860
EXPOSE 7860

CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-7860}"]
