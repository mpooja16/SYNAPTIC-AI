FROM node:22 AS frontend
WORKDIR /app/frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

FROM python:3.12-slim
WORKDIR /app
COPY backend/requirements.txt backend/requirements.txt
RUN pip install --no-cache-dir -r backend/requirements.txt
COPY backend/synaptic/ backend/synaptic/
COPY reports/ reports/
COPY --from=frontend /app/frontend/dist/ frontend/dist/
ENV SYNAPTIC_DB=/data/synaptic.sqlite3
WORKDIR /app/backend
CMD ["python", "-m", "uvicorn", "synaptic.main:app", "--host", "0.0.0.0", "--port", "8000"]
