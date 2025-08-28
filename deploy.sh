#!/bin/bash

# Clothes Extraction Service Deployment Script for Google Cloud Run

set -e

# Configuration
SERVICE_NAME="clothes-extraction-service"
REGION="us-central1"
PROJECT_ID=""  # Bu kısmı kendi project ID'niz ile değiştirin

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo -e "${GREEN}🚀 Clothes Extraction Service Deployment${NC}"
echo "================================================"

# Check if PROJECT_ID is set
if [ -z "$PROJECT_ID" ]; then
    echo -e "${RED}❌ Please set PROJECT_ID in this script${NC}"
    exit 1
fi

echo -e "${YELLOW}📋 Deployment Configuration:${NC}"
echo "  Project ID: $PROJECT_ID"
echo "  Service Name: $SERVICE_NAME"
echo "  Region: $REGION"
echo ""

# Check if gcloud is installed and authenticated
if ! command -v gcloud &> /dev/null; then
    echo -e "${RED}❌ gcloud CLI not found. Please install Google Cloud SDK${NC}"
    exit 1
fi

# Check authentication
if ! gcloud auth list --filter=status:ACTIVE --format="value(account)" | head -n1 &> /dev/null; then
    echo -e "${RED}❌ Please authenticate with gcloud: gcloud auth login${NC}"
    exit 1
fi

# Set project
echo -e "${YELLOW}🔧 Setting project...${NC}"
gcloud config set project $PROJECT_ID

# Enable required APIs
echo -e "${YELLOW}🔧 Enabling required APIs...${NC}"
gcloud services enable run.googleapis.com
gcloud services enable cloudbuild.googleapis.com
gcloud services enable containerregistry.googleapis.com

# Build and deploy using Cloud Build
echo -e "${YELLOW}🏗️ Building and deploying with Cloud Build...${NC}"
gcloud builds submit --config=cloudbuild.yaml

# Get service URL
echo -e "${YELLOW}📡 Getting service URL...${NC}"
SERVICE_URL=$(gcloud run services describe $SERVICE_NAME --region=$REGION --format="value(status.url)")

echo ""
echo -e "${GREEN}✅ Deployment completed successfully!${NC}"
echo "================================================"
echo -e "${GREEN}🌐 Service URL: $SERVICE_URL${NC}"
echo ""
echo -e "${YELLOW}📖 API Endpoints:${NC}"
echo "  GET  $SERVICE_URL/ - Service info"
echo "  GET  $SERVICE_URL/health - Health check"
echo "  POST $SERVICE_URL/extract-clothes - Extract clothes from upload"
echo "  POST $SERVICE_URL/extract-clothes-base64 - Extract from base64"
echo ""
echo -e "${YELLOW}🧪 Test the service:${NC}"
echo "  curl $SERVICE_URL/health"
echo ""
echo -e "${GREEN}🎉 Ready to extract clothes!${NC}"