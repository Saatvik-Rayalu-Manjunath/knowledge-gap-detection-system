#!/usr/bin/env python3
"""
Production readiness test for Knowledge Gap Detection System
Tests Docker setup and API endpoints
"""

import requests
import time
import sys

def test_production_setup():
    """Test that the production setup works correctly."""
    
    print("🚀 Testing Production Setup...")
    
    # Test 1: API Health Check
    try:
        response = requests.get("http://localhost:8000/healthz", timeout=10)
        if response.status_code == 200:
            print("✅ API Health Check: PASSED")
        else:
            print(f"❌ API Health Check: FAILED (Status: {response.status_code})")
            return False
    except Exception as e:
        print(f"❌ API Health Check: FAILED (Error: {e})")
        return False
    
    # Test 2: Frontend Access
    try:
        response = requests.get("http://localhost:8088", timeout=10)
        if response.status_code == 200:
            print("✅ Frontend Access: PASSED")
        else:
            print(f"❌ Frontend Access: FAILED (Status: {response.status_code})")
            return False
    except Exception as e:
        print(f"❌ Frontend Access: FAILED (Error: {e})")
        return False
    
    # Test 3: Qdrant Database
    try:
        response = requests.get("http://localhost:6333/collections", timeout=10)
        if response.status_code == 200:
            print("✅ Qdrant Database: PASSED")
        else:
            print(f"❌ Qdrant Database: FAILED (Status: {response.status_code})")
            return False
    except Exception as e:
        print(f"❌ Qdrant Database: FAILED (Error: {e})")
        return False
    
    # Test 4: Essential API Endpoints
    endpoints = [
        "/api/gap-analysis/articles",
        "/api/analytics/top-uncovered-topics"
    ]
    
    for endpoint in endpoints:
        try:
            response = requests.get(f"http://localhost:8000{endpoint}", timeout=10)
            if response.status_code == 200:
                print(f"✅ Endpoint {endpoint}: PASSED")
            else:
                print(f"❌ Endpoint {endpoint}: FAILED (Status: {response.status_code})")
                return False
        except Exception as e:
            print(f"❌ Endpoint {endpoint}: FAILED (Error: {e})")
            return False
    
    print("\n🎉 All production tests PASSED!")
    print("📊 System Status: PRODUCTION READY")
    return True

if __name__ == "__main__":
    success = test_production_setup()
    sys.exit(0 if success else 1)
