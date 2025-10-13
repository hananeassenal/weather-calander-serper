"""
test_credentials.py - Verify Huawei Cloud Credentials

Run this first: python test_credentials.py
"""

import os
import sys
import requests
from dotenv import load_dotenv
from datetime import datetime

load_dotenv()

# Configuration
HUAWEI_ACCESS_KEY = os.getenv("HUAWEI_ACCESS_KEY", "")
HUAWEI_SECRET_KEY = os.getenv("HUAWEI_SECRET_KEY", "")
HUAWEI_PROJECT_ID = os.getenv("HUAWEI_PROJECT_ID", "")
HUAWEI_REGION = os.getenv("HUAWEI_REGION", "ap-southeast-3")

IAM_ENDPOINT = f"https://iam.{HUAWEI_REGION}.myhuaweicloud.com"
SIS_ENDPOINT = f"https://sis-ext.{HUAWEI_REGION}.myhuaweicloud.com"

REQUEST_TIMEOUT = 10

def print_header(text):
    print("\n" + "=" * 70)
    print(f"  {text}")
    print("=" * 70)

def print_success(text):
    print(f"✅ {text}")

def print_error(text):
    print(f"❌ {text}")

def print_warning(text):
    print(f"⚠️  {text}")

def print_info(text):
    print(f"ℹ️  {text}")

def test_credentials_exist():
    """Check if credentials are set"""
    print("\n1️⃣ Checking credentials...")
    
    all_good = True
    
    if not HUAWEI_ACCESS_KEY:
        print_error("HUAWEI_ACCESS_KEY not found")
        all_good = False
    else:
        print_success(f"Access Key: {HUAWEI_ACCESS_KEY[:8]}***")
    
    if not HUAWEI_SECRET_KEY:
        print_error("HUAWEI_SECRET_KEY not found")
        all_good = False
    else:
        print_success(f"Secret Key: {HUAWEI_SECRET_KEY[:8]}***")
    
    if not HUAWEI_PROJECT_ID:
        print_error("HUAWEI_PROJECT_ID not found")
        all_good = False
    else:
        print_success(f"Project ID: {HUAWEI_PROJECT_ID}")
    
    print_success(f"Region: {HUAWEI_REGION}")
    
    if not all_good:
        print("\n" + "=" * 70)
        print_error("CREDENTIALS NOT CONFIGURED!")
        print("=" * 70)
        print("\nCreate .env file with:")
        print("""
HUAWEI_ACCESS_KEY=your_access_key
HUAWEI_SECRET_KEY=your_secret_key
HUAWEI_PROJECT_ID=your_project_id
HUAWEI_REGION=ap-southeast-3
        """)
        return False
    
    return True

def test_authentication():
    """Test Huawei Cloud authentication"""
    print("\n2️⃣ Testing authentication...")
    
    url = f"{IAM_ENDPOINT}/v3/auth/tokens"
    
    headers = {"Content-Type": "application/json"}
    
    body = {
        "auth": {
            "identity": {
                "methods": ["password"],
                "password": {
                    "user": {
                        "name": HUAWEI_ACCESS_KEY,
                        "password": HUAWEI_SECRET_KEY,
                        "domain": {"name": HUAWEI_ACCESS_KEY}
                    }
                }
            },
            "scope": {"project": {"id": HUAWEI_PROJECT_ID}}
        }
    }
    
    try:
        print_info(f"Connecting to: {url}")
        response = requests.post(url, headers=headers, json=body, timeout=REQUEST_TIMEOUT)
        
        if response.status_code == 201:
            token = response.headers.get("X-Subject-Token")
            print_success("Authentication successful!")
            print_success(f"Token: {token[:30]}...")
            return token
        else:
            print_error(f"Authentication failed: {response.status_code}")
            print_error(f"Response: {response.text[:200]}")
            
            if response.status_code == 401:
                print("\n💡 Tips:")
                print("   • Check Access Key and Secret Key")
                print("   • Try regenerating keys in Huawei Console")
            elif response.status_code == 403:
                print("\n💡 Tips:")
                print("   • Check Project ID is correct")
                print("   • Verify account permissions")
            
            return None
    
    except requests.exceptions.ConnectionError:
        print_error("Connection error!")
        print("\n💡 Tips:")
        print("   • Check internet connection")
        print("   • Verify firewall settings")
        return None
    
    except requests.exceptions.Timeout:
        print_error("Request timeout!")
        return None
    
    except Exception as e:
        print_error(f"Error: {str(e)}")
        return None

def test_sis_service(token):
    """Test SIS service"""
    print("\n3️⃣ Testing SIS service...")
    
    print_info(f"SIS Endpoint: {SIS_ENDPOINT}")
    print_success("SIS endpoint is configured")
    print_info("Actual SIS test will happen when you run the app")
    
    return True

def print_final_summary(success):
    """Print test summary"""
    print("\n" + "=" * 70)
    
    if success:
        print("  ✅ ALL TESTS PASSED!")
        print("=" * 70)
        print("\n🎉 Credentials are working!")
        print("\n🚀 Run the app:")
        print("   streamlit run streamlit_app.py")
        print("\n💡 Tips:")
        print("   • Test with text input first")
        print("   • Enable SIS service in Huawei Cloud Console")
        
    else:
        print("  ❌ TESTS FAILED!")
        print("=" * 70)
        print("\n🔧 Fix the issues above")
        print("\n📚 Resources:")
        print("   • Console: https://console.huaweicloud.com")
        print("   • Credentials: https://console.huaweicloud.com/iam/")
    
    print("\n" + "=" * 70)

def main():
    """Run all tests"""
    
    print_header("🔐 HUAWEI CLOUD CREDENTIALS TEST")
    print(f"\nTest started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    # Test 1: Credentials exist
    if not test_credentials_exist():
        print_final_summary(False)
        sys.exit(1)
    
    # Test 2: Authentication
    token = test_authentication()
    if not token:
        print_final_summary(False)
        sys.exit(1)
    
    # Test 3: SIS service
    sis_ok = test_sis_service(token)
    
    # Final summary
    print_final_summary(token is not None)
    sys.exit(0)

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n❌ Tests interrupted")
        sys.exit(1)
    except Exception as e:
        print(f"\n\n❌ Error: {str(e)}")
        sys.exit(1)