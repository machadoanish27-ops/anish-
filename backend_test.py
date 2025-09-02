import requests
import sys
import json
from datetime import datetime
import time

class JarvisAPITester:
    def __init__(self, base_url="https://futuristic-jarvis-1.preview.emergentagent.com"):
        self.base_url = base_url
        self.api_url = f"{base_url}/api"
        self.token = None
        self.user_id = None
        self.tests_run = 0
        self.tests_passed = 0
        self.test_email = f"test@jarvis.com"
        self.test_password = "test123"

    def run_test(self, name, method, endpoint, expected_status, data=None, headers=None):
        """Run a single API test"""
        url = f"{self.api_url}/{endpoint}" if endpoint else f"{self.api_url}/"
        
        default_headers = {'Content-Type': 'application/json'}
        if self.token:
            default_headers['Authorization'] = f'Bearer {self.token}'
        if headers:
            default_headers.update(headers)

        self.tests_run += 1
        print(f"\n🔍 Testing {name}...")
        print(f"   URL: {url}")
        
        try:
            if method == 'GET':
                response = requests.get(url, headers=default_headers, timeout=30)
            elif method == 'POST':
                response = requests.post(url, json=data, headers=default_headers, timeout=30)
            elif method == 'PUT':
                response = requests.put(url, json=data, headers=default_headers, timeout=30)
            elif method == 'DELETE':
                response = requests.delete(url, headers=default_headers, timeout=30)

            print(f"   Status Code: {response.status_code}")
            
            success = response.status_code == expected_status
            if success:
                self.tests_passed += 1
                print(f"✅ PASSED - {name}")
                try:
                    response_data = response.json()
                    print(f"   Response: {json.dumps(response_data, indent=2)}")
                    return True, response_data
                except:
                    return True, response.text
            else:
                print(f"❌ FAILED - {name}")
                print(f"   Expected status: {expected_status}, got: {response.status_code}")
                try:
                    error_data = response.json()
                    print(f"   Error response: {json.dumps(error_data, indent=2)}")
                except:
                    print(f"   Error response: {response.text}")
                return False, {}

        except requests.exceptions.Timeout:
            print(f"❌ FAILED - {name} - Request timed out")
            return False, {}
        except requests.exceptions.ConnectionError:
            print(f"❌ FAILED - {name} - Connection error")
            return False, {}
        except Exception as e:
            print(f"❌ FAILED - {name} - Error: {str(e)}")
            return False, {}

    def test_health_check(self):
        """Test health check endpoint"""
        return self.run_test("Health Check", "GET", "", 200)

    def test_register_user(self):
        """Test user registration"""
        success, response = self.run_test(
            "User Registration",
            "POST",
            "register",
            200,
            data={
                "email": self.test_email,
                "password": self.test_password,
                "phone": "+1234567890"
            }
        )
        
        if success and 'token' in response and 'user_id' in response:
            self.token = response['token']
            self.user_id = response['user_id']
            print(f"   Registered user ID: {self.user_id}")
            return True
        return False

    def test_login_user(self):
        """Test user login"""
        success, response = self.run_test(
            "User Login",
            "POST",
            "login",
            200,
            data={
                "email": self.test_email,
                "password": self.test_password
            }
        )
        
        if success and 'token' in response and 'user_id' in response:
            self.token = response['token']
            self.user_id = response['user_id']
            print(f"   Logged in user ID: {self.user_id}")
            return True
        return False

    def test_chat_with_jarvis(self):
        """Test JARVIS chat functionality"""
        if not self.user_id:
            print("❌ Cannot test chat - no user_id available")
            return False
            
        success, response = self.run_test(
            "JARVIS Chat - Introduction",
            "POST",
            "chat",
            200,
            data={
                "message": "Hello JARVIS, introduce yourself",
                "user_id": self.user_id
            }
        )
        
        if success and 'response' in response:
            print(f"   JARVIS Response: {response['response'][:100]}...")
            return True
        return False

    def test_weather_api(self):
        """Test weather API"""
        success, response = self.run_test(
            "Weather API",
            "POST",
            "weather",
            200,
            data={"city": "New York"}
        )
        
        if success and 'city' in response:
            print(f"   Weather data for {response['city']}: {response.get('temperature', 'N/A')}")
            return True
        return False

    def test_chat_history(self):
        """Test chat history retrieval"""
        if not self.user_id:
            print("❌ Cannot test chat history - no user_id available")
            return False
            
        success, response = self.run_test(
            "Chat History",
            "GET",
            f"chat/history/{self.user_id}",
            200
        )
        
        if success:
            if isinstance(response, list):
                print(f"   Found {len(response)} chat messages in history")
                return True
            else:
                print("   Chat history returned but not in expected format")
                return False
        return False

    def test_duplicate_registration(self):
        """Test duplicate user registration (should fail)"""
        success, response = self.run_test(
            "Duplicate Registration (Should Fail)",
            "POST",
            "register",
            400,  # Expecting 400 for duplicate user
            data={
                "email": self.test_email,
                "password": self.test_password
            }
        )
        return success

    def test_invalid_login(self):
        """Test login with invalid credentials"""
        success, response = self.run_test(
            "Invalid Login (Should Fail)",
            "POST",
            "login",
            401,  # Expecting 401 for invalid credentials
            data={
                "email": "invalid@test.com",
                "password": "wrongpassword"
            }
        )
        return success

def main():
    print("🚀 Starting JARVIS Backend API Tests")
    print("=" * 50)
    
    tester = JarvisAPITester()
    
    # Test sequence
    tests = [
        ("Health Check", tester.test_health_check),
        ("User Registration", tester.test_register_user),
        ("JARVIS Chat", tester.test_chat_with_jarvis),
        ("Weather API", tester.test_weather_api),
        ("Chat History", tester.test_chat_history),
        ("User Login", tester.test_login_user),
        ("Duplicate Registration", tester.test_duplicate_registration),
        ("Invalid Login", tester.test_invalid_login),
    ]
    
    failed_tests = []
    
    for test_name, test_func in tests:
        print(f"\n{'='*20} {test_name} {'='*20}")
        try:
            if not test_func():
                failed_tests.append(test_name)
        except Exception as e:
            print(f"❌ EXCEPTION in {test_name}: {str(e)}")
            failed_tests.append(test_name)
        
        # Small delay between tests
        time.sleep(1)
    
    # Print final results
    print(f"\n{'='*50}")
    print(f"📊 FINAL TEST RESULTS")
    print(f"{'='*50}")
    print(f"Tests Run: {tester.tests_run}")
    print(f"Tests Passed: {tester.tests_passed}")
    print(f"Tests Failed: {tester.tests_run - tester.tests_passed}")
    print(f"Success Rate: {(tester.tests_passed/tester.tests_run)*100:.1f}%")
    
    if failed_tests:
        print(f"\n❌ Failed Tests:")
        for test in failed_tests:
            print(f"   - {test}")
    else:
        print(f"\n✅ All tests passed!")
    
    return 0 if len(failed_tests) == 0 else 1

if __name__ == "__main__":
    sys.exit(main())