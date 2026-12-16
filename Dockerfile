ARG PYTHON_IMAGE=python:3.12-slim
FROM ${PYTHON_IMAGE}

ENV PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
WORKDIR /app

COPY --chmod=644 requirements.txt .
RUN pip install -r requirements.txt

COPY --chmod=644 app.py .
RUN useradd --create-home appuser
USER appuser

EXPOSE 8501
