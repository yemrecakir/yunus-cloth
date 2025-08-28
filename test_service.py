#!/usr/bin/env python3
"""
Service Test Script
Google Cloud Run deployment öncesi test
"""

import requests
import base64
import os
import time

def test_local_service(base_url="http://localhost:8080"):
    """Local servis testi"""
    print(f"🧪 Testing service at: {base_url}")
    print("="*50)
    
    # Health check
    print("1️⃣ Health check...")
    try:
        response = requests.get(f"{base_url}/health", timeout=10)
        if response.status_code == 200:
            print("   ✅ Health check passed")
            print(f"   📊 Response: {response.json()}")
        else:
            print(f"   ❌ Health check failed: {response.status_code}")
            return False
    except Exception as e:
        print(f"   ❌ Health check error: {e}")
        return False
    
    # Root endpoint
    print("\n2️⃣ Root endpoint...")
    try:
        response = requests.get(f"{base_url}/", timeout=10)
        if response.status_code == 200:
            print("   ✅ Root endpoint OK")
            print(f"   📊 Service: {response.json().get('service', 'Unknown')}")
        else:
            print(f"   ❌ Root endpoint failed: {response.status_code}")
    except Exception as e:
        print(f"   ❌ Root endpoint error: {e}")
    
    # Test with file upload (if test image exists)
    test_image_path = "../test_images/kombin.png"
    if os.path.exists(test_image_path):
        print("\n3️⃣ File upload test...")
        try:
            with open(test_image_path, 'rb') as f:
                files = {'file': f}
                data = {'output_format': 'showcase'}
                
                print("   📤 Uploading test image...")
                start_time = time.time()
                response = requests.post(f"{base_url}/extract-clothes", files=files, data=data, timeout=60)
                end_time = time.time()
                
                if response.status_code == 200:
                    result = response.json()
                    print(f"   ✅ Upload test passed ({end_time - start_time:.2f}s)")
                    print(f"   👕 Extracted {result['total_items']} items")
                    print(f"   📁 Files: {len(result['files'])}")
                    if result.get('showcase_url'):
                        print(f"   🎨 Showcase: {result['showcase_url']}")
                else:
                    print(f"   ❌ Upload test failed: {response.status_code}")
                    print(f"   📄 Error: {response.text}")
        except Exception as e:
            print(f"   ❌ Upload test error: {e}")
    else:
        print(f"\n3️⃣ File upload test skipped (no test image at {test_image_path})")
    
    # Test with base64 (small test)
    print("\n4️⃣ Base64 test...")
    try:
        # Create a simple test image (1x1 pixel)
        from PIL import Image
        import io
        
        # Create test image
        test_img = Image.new('RGB', (100, 100), color='white')
        buffer = io.BytesIO()
        test_img.save(buffer, format='JPEG')
        test_base64 = base64.b64encode(buffer.getvalue()).decode('utf-8')
        
        payload = {
            "image": test_base64,
            "output_format": "individual"
        }
        
        start_time = time.time()
        response = requests.post(f"{base_url}/extract-clothes-base64", json=payload, timeout=60)
        end_time = time.time()
        
        if response.status_code == 200:
            result = response.json()
            print(f"   ✅ Base64 test passed ({end_time - start_time:.2f}s)")
            print(f"   📊 Response: {result['message']}")
        elif response.status_code == 422:
            print("   ⚠️ Base64 test: No clothes detected (expected for simple image)")
        else:
            print(f"   ❌ Base64 test failed: {response.status_code}")
            print(f"   📄 Error: {response.text}")
            
    except Exception as e:
        print(f"   ❌ Base64 test error: {e}")
    
    print("\n" + "="*50)
    print("✅ Service testing completed!")
    return True

def test_cloud_service(service_url):
    """Cloud Run servis testi"""
    print(f"☁️ Testing Cloud Run service at: {service_url}")
    return test_local_service(service_url)

if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1:
        # Cloud service test
        service_url = sys.argv[1]
        test_cloud_service(service_url)
    else:
        # Local service test
        print("🏠 Local service test")
        print("💡 To test cloud service: python test_service.py <service_url>")
        print()
        test_local_service()