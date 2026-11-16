FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY src ./src
COPY scripts ./scripts
# Los secretos se inyectan por variables de entorno (nunca dentro de la imagen)
# Carpeta de evidencias (volumen) con permisos para el usuario sin privilegios
RUN useradd -m app && mkdir -p /data/RESULTADOS && chown -R app /app /data/RESULTADOS
USER app
EXPOSE 8000
CMD ["uvicorn", "src.main:app", "--host", "0.0.0.0", "--port", "8000"]
