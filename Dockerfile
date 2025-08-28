# Google Cloud Run için optimize edilmiş Dockerfile
FROM python:3.9-slim

# Set environment variables
ENV PYTHONUNBUFFERED=1
ENV PYTHONDONTWRITEBYTECODE=1
ENV PORT=8080

# Install system dependencies
RUN apt-get update && apt-get install -y \
    wget \
    curl \
    libgl1 \
    libglib2.0-0 \
    libgomp1 \
    && rm -rf /var/lib/apt/lists/*

# Set working directory
WORKDIR /app

# Copy requirements first for better layer caching
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY app/ ./app/
COPY utils/ ./utils/
COPY models/ ./models/

# Create necessary directories
RUN mkdir -p uploads static

# Download U2-Net model weights
RUN mkdir -p models/saved_models && \
    python -c "import gdown; import os; print('Downloading U2-Net model...'); gdown.download('https://drive.google.com/uc?id=1ao1ovG1Qtx4b7EoskHXmi2E9rp5CHLcZ', 'models/saved_models/u2net.pth', quiet=False); print('U2-Net model downloaded!')"

# Download YOLOv8 model (cache it in the image)  
RUN python -c "from ultralytics import YOLO; YOLO('yolov8s.pt')"

# Set Python path
ENV PYTHONPATH=/app

# Expose port
EXPOSE $PORT

# Health check
HEALTHCHECK --interval=30s --timeout=30s --start-period=60s --retries=3 \
    CMD curl -f http://localhost:$PORT/health || exit 1

# Start command
CMD ["python", "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8080", "--workers", "1"]