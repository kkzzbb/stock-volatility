FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY src/ ./src/
COPY model.bin sample_request.json ./

# run as a non-root user
RUN useradd --create-home appuser
USER appuser

ENV PORT=9696
EXPOSE 9696

CMD ["sh", "-c", "uvicorn src.predict:app --host 0.0.0.0 --port ${PORT}"]
