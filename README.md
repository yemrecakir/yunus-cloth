# 🎽 Clothes Extraction Service

AI-powered clothes detection and background removal service for Google Cloud Run.

## 🚀 Features

- **Person Detection**: YOLO v8 model for accurate person detection
- **Clothes Segmentation**: Smart extraction of clothing items (shirt, pants, shoes, jacket)  
- **Background Removal**: U2-Net model for professional background removal
- **Multiple Output Formats**: Individual items, showcase, or complete package
- **RESTful API**: FastAPI-based service with automatic documentation
- **Cloud Ready**: Optimized for Google Cloud Run deployment

## 📋 API Endpoints

### Health Check
```bash
GET /health
```

### Extract Clothes (File Upload)
```bash
POST /extract-clothes
Content-Type: multipart/form-data

Parameters:
- file: Image file (JPG, PNG)
- output_format: "individual", "showcase", "all" (optional)
```

### Extract Clothes (Base64)
```bash
POST /extract-clothes-base64
Content-Type: application/json

{
  "image": "base64_encoded_image",
  "output_format": "individual"
}
```

### Download Results
```bash
GET /download-all/{request_id}  # Download all results as ZIP
GET /static/{request_id}/{filename}  # Get individual file
DELETE /cleanup/{request_id}  # Clean up results
```

## 🏗️ Deployment to Google Cloud Run

### Prerequisites

1. **Google Cloud SDK**: Install and authenticate
   ```bash
   # Install gcloud CLI
   curl https://sdk.cloud.google.com | bash
   exec -l $SHELL
   
   # Authenticate
   gcloud auth login
   gcloud config set project YOUR_PROJECT_ID
   ```

2. **Enable Required APIs**:
   - Cloud Run API
   - Cloud Build API  
   - Container Registry API

### Quick Deployment

1. **Clone and setup**:
   ```bash
   cd clothes-extraction-service
   ```

2. **Configure deployment**:
   ```bash
   # Edit deploy.sh and set your PROJECT_ID
   nano deploy.sh
   ```

3. **Deploy**:
   ```bash
   ./deploy.sh
   ```

### Manual Deployment

1. **Build container**:
   ```bash
   docker build -t gcr.io/YOUR_PROJECT_ID/clothes-extraction-service .
   ```

2. **Push to registry**:
   ```bash
   docker push gcr.io/YOUR_PROJECT_ID/clothes-extraction-service
   ```

3. **Deploy to Cloud Run**:
   ```bash
   gcloud run deploy clothes-extraction-service \
     --image gcr.io/YOUR_PROJECT_ID/clothes-extraction-service \
     --region us-central1 \
     --platform managed \
     --allow-unauthenticated \
     --memory 2Gi \
     --cpu 2 \
     --timeout 900 \
     --max-instances 10
   ```

## 🧪 Testing

### Local Testing

1. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

2. **Run locally**:
   ```bash
   cd app
   python main.py
   ```

3. **Test API**:
   ```bash
   curl http://localhost:8080/health
   ```

### Production Testing

```bash
# Health check
curl https://YOUR_SERVICE_URL/health

# Test with file upload
curl -X POST \
  -F "file=@test_image.jpg" \
  -F "output_format=showcase" \
  https://YOUR_SERVICE_URL/extract-clothes
```

## 📊 Response Format

```json
{
  "success": true,
  "total_items": 4,
  "clothes_by_type": {
    "upper_clothing": ["shirt_person_0_shirt_no_bg.png"],
    "lower_clothing": ["pants_person_0_pants_no_bg.png"],
    "footwear": ["shoes_person_0_shoes_no_bg.png"],
    "outerwear": ["jacket_person_0_jacket_no_bg.png"]
  },
  "files": [
    "/static/abc123/shirt_person_0_shirt_no_bg.png",
    "/static/abc123/pants_person_0_pants_no_bg.png"
  ],
  "showcase_url": "/static/abc123/showcase.png",
  "message": "Successfully extracted 4 clothing items"
}
```

## 🔧 Configuration

### Cloud Run Settings
- **Memory**: 2 GiB (recommended)
- **CPU**: 2 vCPUs
- **Timeout**: 900 seconds
- **Concurrency**: 1 (for optimal performance)
- **Max Instances**: 10

### Environment Variables
- `PORT`: Service port (default: 8080)
- `PYTHONUNBUFFERED`: Python buffering (default: 1)

## 📈 Performance

- **Average processing time**: 3-5 seconds per image
- **Model loading time**: ~10 seconds (cached after first request)
- **Supported image formats**: JPG, PNG, JPEG
- **Max file size**: Configurable (default: Cloud Run limits)

## 🛠️ Architecture

```
├── app/
│   ├── main.py              # FastAPI application
│   └── __init__.py
├── utils/
│   ├── clothes_processor.py # Main processing logic
│   └── __init__.py
├── models/
│   ├── U-2-Net/            # U2-Net model files
│   └── saved_models/       # Model weights
├── Dockerfile              # Container configuration
├── requirements.txt        # Python dependencies
├── cloudbuild.yaml         # Cloud Build configuration
├── service.yaml           # Cloud Run service config
└── deploy.sh              # Deployment script
```

## 🔐 Security

- **No authentication** by default (configure as needed)
- **File upload validation** (content type checking)
- **Temporary file cleanup** (automatic)
- **Resource limits** (memory, timeout)

## 🐛 Troubleshooting

### Common Issues

1. **Model loading timeout**:
   - Increase Cloud Run timeout to 900s
   - Use health check with sufficient startup time

2. **Memory issues**:
   - Increase memory to 2Gi or 4Gi
   - Set concurrency to 1

3. **Cold start delays**:
   - Consider keeping minimum instances > 0
   - Implement warming requests

### Logs

```bash
# View service logs
gcloud logging read "resource.type=cloud_run_revision AND resource.labels.service_name=clothes-extraction-service" --limit=50 --format=json
```

## 📝 License

This project is ready for production deployment.

## 🤝 Support

For issues and questions, check the service logs and health endpoint.

---

**Ready to deploy!** 🚀