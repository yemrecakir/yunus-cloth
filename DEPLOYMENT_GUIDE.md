# 🚀 Deployment Guide - Clothes Extraction Service

## 📋 Pre-Deployment Checklist

### ✅ 1. Google Cloud Setup
```bash
# Install Google Cloud SDK
curl https://sdk.cloud.google.com | bash
exec -l $SHELL

# Authenticate
gcloud auth login

# Create/Select project
gcloud projects create YOUR_PROJECT_ID  # if new
gcloud config set project YOUR_PROJECT_ID

# Enable billing (required for Cloud Run)
# Go to: https://console.cloud.google.com/billing
```

### ✅ 2. Enable Required APIs
```bash
gcloud services enable run.googleapis.com
gcloud services enable cloudbuild.googleapis.com
gcloud services enable containerregistry.googleapis.com
```

### ✅ 3. Configure Deploy Script
```bash
# Edit deploy.sh
nano deploy.sh

# Set your PROJECT_ID:
PROJECT_ID="your-actual-project-id"
```

## 🚀 Deployment Methods

### Method 1: Quick Deploy (Recommended)
```bash
# Make deploy script executable
chmod +x deploy.sh

# Deploy everything
./deploy.sh
```

### Method 2: Manual Deployment
```bash
# Build with Cloud Build
gcloud builds submit --config=cloudbuild.yaml

# Or build locally and push
docker build -t gcr.io/YOUR_PROJECT_ID/clothes-extraction-service .
docker push gcr.io/YOUR_PROJECT_ID/clothes-extraction-service

# Deploy to Cloud Run
gcloud run deploy clothes-extraction-service \
  --image gcr.io/YOUR_PROJECT_ID/clothes-extraction-service \
  --region us-central1 \
  --platform managed \
  --allow-unauthenticated \
  --memory 2Gi \
  --cpu 2 \
  --timeout 900 \
  --max-instances 10 \
  --concurrency 1
```

## 🧪 Post-Deployment Testing

### 1. Get Service URL
```bash
gcloud run services describe clothes-extraction-service \
  --region=us-central1 \
  --format="value(status.url)"
```

### 2. Health Check
```bash
curl https://YOUR_SERVICE_URL/health
```

### 3. Complete API Test
```bash
python test_service.py https://YOUR_SERVICE_URL
```

## 📊 Expected Performance

### ⏱️ Response Times
- **Health check**: < 1 second
- **Model loading (cold start)**: ~15-20 seconds
- **Image processing (warm)**: 3-5 seconds
- **File upload + processing**: 5-10 seconds

### 🔧 Resource Usage
- **Memory**: 1.5-2 GiB
- **CPU**: 1-2 vCPUs
- **Storage**: Temporary (auto-cleanup)
- **Network**: Inbound/Outbound as needed

## 🎯 API Usage Examples

### File Upload
```bash
curl -X POST \
  -F "file=@image.jpg" \
  -F "output_format=showcase" \
  https://YOUR_SERVICE_URL/extract-clothes
```

### Base64 Upload
```bash
curl -X POST \
  -H "Content-Type: application/json" \
  -d '{
    "image": "base64_encoded_image_data",
    "output_format": "individual"
  }' \
  https://YOUR_SERVICE_URL/extract-clothes-base64
```

### Download Results
```bash
# Get individual file
curl https://YOUR_SERVICE_URL/static/REQUEST_ID/filename.png

# Download all as ZIP
curl https://YOUR_SERVICE_URL/download-all/REQUEST_ID
```

## 🔧 Configuration & Optimization

### Memory Optimization
```bash
# For high-volume usage, increase memory:
gcloud run services update clothes-extraction-service \
  --memory 4Gi \
  --region us-central1
```

### Concurrency Settings
```bash
# For better performance, keep concurrency = 1:
gcloud run services update clothes-extraction-service \
  --concurrency 1 \
  --region us-central1
```

### Auto-scaling
```bash
# Set minimum instances to reduce cold starts:
gcloud run services update clothes-extraction-service \
  --min-instances 1 \
  --max-instances 20 \
  --region us-central1
```

## 🔍 Monitoring & Logs

### View Logs
```bash
# Recent logs
gcloud logging read "resource.type=cloud_run_revision" \
  --filter="resource.labels.service_name=clothes-extraction-service" \
  --limit=50

# Real-time logs
gcloud logging tail "resource.type=cloud_run_revision" \
  --filter="resource.labels.service_name=clothes-extraction-service"
```

### Metrics Dashboard
- Go to: https://console.cloud.google.com/run
- Select your service
- Click "LOGS" and "METRICS" tabs

## 🛠️ Troubleshooting

### Common Issues

#### 1. Cold Start Timeouts
```bash
# Increase startup timeout
gcloud run services update clothes-extraction-service \
  --timeout 900 \
  --region us-central1
```

#### 2. Memory Issues
```bash
# Check memory usage in logs, then increase:
gcloud run services update clothes-extraction-service \
  --memory 4Gi \
  --region us-central1
```

#### 3. Model Loading Errors
- Check logs for U2-Net model file issues
- Verify models/ directory contains all files
- Ensure model weights are properly copied

#### 4. Permission Errors
```bash
# Grant Cloud Build service account access
gcloud projects add-iam-policy-binding YOUR_PROJECT_ID \
  --member="serviceAccount:YOUR_PROJECT_NUMBER@cloudbuild.gserviceaccount.com" \
  --role="roles/run.admin"
```

### Debug Commands
```bash
# Get service details
gcloud run services describe clothes-extraction-service --region us-central1

# List revisions
gcloud run revisions list --service clothes-extraction-service --region us-central1

# Get current configuration
gcloud run services describe clothes-extraction-service \
  --region us-central1 \
  --format export > current-config.yaml
```

## 💰 Cost Optimization

### Pricing Factors
- **CPU/Memory allocation**: Use minimum required
- **Request volume**: Pay per request + compute time
- **Cold start frequency**: Consider min-instances for high traffic

### Cost-Saving Tips
```bash
# Reduce memory if sufficient
gcloud run services update clothes-extraction-service \
  --memory 1.5Gi \
  --region us-central1

# Set max instances to control costs
gcloud run services update clothes-extraction-service \
  --max-instances 5 \
  --region us-central1
```

## 🔐 Security Considerations

### Authentication (Optional)
```bash
# Remove public access and require authentication:
gcloud run services remove-iam-policy-binding clothes-extraction-service \
  --member="allUsers" \
  --role="roles/run.invoker" \
  --region us-central1
```

### VPC Configuration (Advanced)
```bash
# Deploy to VPC connector for internal access:
gcloud run services update clothes-extraction-service \
  --vpc-connector YOUR_VPC_CONNECTOR \
  --region us-central1
```

## 📈 Scaling Guidelines

### Traffic Patterns
- **Low traffic** (< 100 req/day): Default settings
- **Medium traffic** (< 1000 req/day): min-instances=1
- **High traffic** (> 1000 req/day): min-instances=2-3, max-instances=20

### Performance Tuning
```bash
# High-performance setup
gcloud run services update clothes-extraction-service \
  --memory 4Gi \
  --cpu 2 \
  --concurrency 1 \
  --min-instances 2 \
  --max-instances 20 \
  --region us-central1
```

---

## 🎉 Success Checklist

- [ ] Service deploys without errors
- [ ] Health check returns 200 OK
- [ ] File upload test works
- [ ] Base64 test works
- [ ] Response times acceptable
- [ ] Logs show no errors
- [ ] Cost monitoring set up

**Your Clothes Extraction Service is ready for production!** 🚀👕

Service URL: `https://clothes-extraction-service-HASH-uc.a.run.app`