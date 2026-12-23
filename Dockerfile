FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 CAREEROS_DB=/app/data/careeros.db CAREEROS_ENV=production
WORKDIR /app
COPY pyproject.toml README.md ./
COPY src ./src
COPY static ./static
RUN pip install --no-cache-dir '.[docs,streamlit]' && mkdir -p /app/data
VOLUME ["/app/data"]
EXPOSE 8000 8501
CMD ["uvicorn", "careeros.api:app", "--host", "0.0.0.0", "--port", "8000"]
