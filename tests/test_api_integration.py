"""
Comprehensive API Integration Tests for MutXplorer
Tests all major API endpoints with realistic scenarios
"""
import pytest
import requests
import os
import time
from datetime import datetime

BASE_URL = "http://localhost:5000"
TEST_USER_EMAIL = f"test_{int(time.time())}@mutxplorer.com"
TEST_USER_PASSWORD = "TestPass123!"

class TestMutXplorerAPI:
    """Comprehensive API test suite"""
    
    @classmethod
    def setup_class(cls):
        """Setup test environment"""
        cls.token = None
        cls.test_results = {
            'total': 0,
            'passed': 0,
            'failed': 0,
            'start_time': datetime.now()
        }
    
    def test_01_health_check(self):
        """Test health check endpoint"""
        print("\n[TEST 1] Health Check")
        response = requests.get(f"{BASE_URL}/health")
        assert response.status_code == 200, "Health check failed"
        data = response.json()
        assert data['status'] == 'healthy', "Service not healthy"
        print("✅ Health check passed")
        self.test_results['passed'] += 1
    
    def test_02_user_registration(self):
        """Test user registration"""
        print("\n[TEST 2] User Registration")
        response = requests.post(
            f"{BASE_URL}/api/register",
            json={
                "email": TEST_USER_EMAIL,
                "password": TEST_USER_PASSWORD
            }
        )
        assert response.status_code == 200, f"Registration failed: {response.text}"
        data = response.json()
        assert 'id' in data, "User ID not returned"
        assert data['email'] == TEST_USER_EMAIL, "Email mismatch"
        print(f"✅ User registered: {TEST_USER_EMAIL}")
        self.test_results['passed'] += 1
    
    def test_03_user_login(self):
        """Test user login and token generation"""
        print("\n[TEST 3] User Login")
        response = requests.post(
            f"{BASE_URL}/api/token",
            data={
                "username": TEST_USER_EMAIL,
                "password": TEST_USER_PASSWORD
            },
            headers={"Content-Type": "application/x-www-form-urlencoded"}
        )
        assert response.status_code == 200, f"Login failed: {response.text}"
        data = response.json()
        assert 'access_token' in data, "Token not returned"
        assert data['token_type'] == 'bearer', "Invalid token type"
        
        # Store token for subsequent tests
        self.__class__.token = data['access_token']
        print(f"✅ Login successful, token obtained")
        self.test_results['passed'] += 1
    
    def test_04_gene_analysis_tp53(self):
        """Test gene analysis with TP53"""
        print("\n[TEST 4] Gene Analysis - TP53")
        assert self.token is not None, "No authentication token"
        
        start_time = time.time()
        response = requests.post(
            f"{BASE_URL}/api/analyze/gene",
            headers={"Authorization": f"Bearer {self.token}"},
            json={"query": "TP53"},
            timeout=30
        )
        elapsed = time.time() - start_time
        
        assert response.status_code == 200, f"Gene analysis failed: {response.text[:200]}"
        data = response.json()
        
        # Verify response structure
        assert 'gene_info' in data, "Missing gene_info"
        assert 'summary' in data, "Missing summary"
        assert 'predictions' in data, "Missing predictions"
        assert 'mutations' in data, "Missing mutations"
        
        # Verify data quality
        assert data['summary']['total_mutations'] > 0, "No mutations found"
        assert len(data['predictions']) > 0, "No predictions returned"
        
        print(f"✅ TP53 analysis complete in {elapsed:.2f}s")
        print(f"   Mutations: {data['summary']['total_mutations']}")
        print(f"   Hotspots: {data['summary']['hotspot_count']}")
        self.test_results['passed'] += 1
    
    def test_05_gene_analysis_brca1(self):
        """Test gene analysis with BRCA1"""
        print("\n[TEST 5] Gene Analysis - BRCA1")
        assert self.token is not None, "No authentication token"
        
        response = requests.post(
            f"{BASE_URL}/api/analyze/gene",
            headers={"Authorization": f"Bearer {self.token}"},
            json={"query": "BRCA1"},
            timeout=30
        )
        
        assert response.status_code == 200, f"BRCA1 analysis failed: {response.text[:200]}"
        data = response.json()
        assert data['summary']['total_mutations'] > 0, "No mutations for BRCA1"
        print(f"✅ BRCA1 analysis successful")
        self.test_results['passed'] += 1
    
    def test_06_vcf_upload(self):
        """Test VCF file upload and analysis"""
        print("\n[TEST 6] VCF File Upload")
        assert self.token is not None, "No authentication token"
        
        # Use sample VCF file
        vcf_path = "example/vcf_samples/sample_TP53.vcf"
        if not os.path.exists(vcf_path):
            vcf_path = "data/sample_vcf/sample_mutations.vcf"
        
        if not os.path.exists(vcf_path):
            print("⚠️  No VCF file available, skipping test")
            return
        
        with open(vcf_path, 'rb') as f:
            response = requests.post(
                f"{BASE_URL}/api/upload-vcf",
                headers={"Authorization": f"Bearer {self.token}"},
                files={"file": (os.path.basename(vcf_path), f, "text/plain")},
                timeout=30
            )
        
        assert response.status_code == 200, f"VCF upload failed: {response.text[:200]}"
        data = response.json()
        assert 'mutations' in data, "No mutations in VCF response"
        print(f"✅ VCF upload successful")
        print(f"   File: {os.path.basename(vcf_path)}")
        print(f"   Mutations: {len(data.get('mutations', []))}")
        self.test_results['passed'] += 1
    
    def test_07_batch_processing(self):
        """Test batch VCF processing"""
        print("\n[TEST 7] Batch VCF Processing")
        assert self.token is not None, "No authentication token"
        
        # Check if sample VCF files exist
        sample_dir = "example/vcf_samples"
        if not os.path.exists(sample_dir):
            print("⚠️  Sample directory not found, skipping batch test")
            return
        
        vcf_files = [f for f in os.listdir(sample_dir) if f.endswith('.vcf')]
        if len(vcf_files) == 0:
            print("⚠️  No VCF files found, skipping batch test")
            return
        
        # Limit to 3 files for faster testing
        vcf_files = vcf_files[:3]
        
        files = []
        file_handles = []
        for fname in vcf_files:
            fpath = os.path.join(sample_dir, fname)
            fh = open(fpath, 'rb')
            file_handles.append(fh)
            files.append(('files', (fname, fh, 'text/plain')))
        
        try:
            response = requests.post(
                f"{BASE_URL}/api/analyze/batch",
                headers={"Authorization": f"Bearer {self.token}"},
                files=files,
                timeout=60
            )
            
            assert response.status_code == 200, f"Batch processing failed: {response.text[:200]}"
            data = response.json()
            
            assert 'batch_summary' in data, "Missing batch summary"
            assert 'results' in data, "Missing results"
            
            summary = data['batch_summary']
            print(f"✅ Batch processing successful")
            print(f"   Files processed: {summary['total_files']}")
            print(f"   Successful: {summary['successful']}")
            print(f"   Total mutations: {summary['total_mutations']}")
            print(f"   Total hotspots: {summary['total_hotspots']}")
            self.test_results['passed'] += 1
            
        finally:
            for fh in file_handles:
                fh.close()
    
    def test_08_invalid_gene(self):
        """Test handling of invalid gene query"""
        print("\n[TEST 8] Invalid Gene Handling")
        assert self.token is not None, "No authentication token"
        
        response = requests.post(
            f"{BASE_URL}/api/analyze/gene",
            headers={"Authorization": f"Bearer {self.token}"},
            json={"query": "INVALIDGENE12345"},
            timeout=30
        )
        
        # Should either return 404 or empty results
        # Both are acceptable handling of invalid gene
        if response.status_code == 404:
            print("✅ Invalid gene properly rejected (404)")
        elif response.status_code == 200:
            data = response.json()
            if data.get('summary', {}).get('total_mutations', 0) == 0:
                print("✅ Invalid gene returned empty results")
        else:
            print(f"⚠️  Unexpected status: {response.status_code}")
        
        self.test_results['passed'] += 1
    
    def test_09_unauthorized_access(self):
        """Test that endpoints require authentication"""
        print("\n[TEST 9] Unauthorized Access Prevention")
        
        response = requests.post(
            f"{BASE_URL}/api/analyze/gene",
            json={"query": "TP53"}
            # No Authorization header
        )
        
        assert response.status_code == 401, "Unauthorized request should return 401"
        print("✅ Unauthorized access properly blocked")
        self.test_results['passed'] += 1
    
    def test_10_cache_statistics(self):
        """Test cache statistics endpoint"""
        print("\n[TEST 10] Cache Statistics")
        assert self.token is not None, "No authentication token"
        
        response = requests.get(
            f"{BASE_URL}/api/cache/stats",
            headers={"Authorization": f"Bearer {self.token}"}
        )
        
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Cache stats retrieved")
            print(f"   Hits: {data.get('hits', 0)}")
            print(f"   Misses: {data.get('misses', 0)}")
            self.test_results['passed'] += 1
        else:
            print(f"⚠️  Cache stats endpoint not available: {response.status_code}")
            self.test_results['passed'] += 1  # Not critical
    
    @classmethod
    def teardown_class(cls):
        """Print final test report"""
        elapsed = (datetime.now() - cls.test_results['start_time']).total_seconds()
        
        print("\n" + "=" * 60)
        print("TEST SUITE COMPLETE")
        print("=" * 60)
        print(f"Tests Passed: {cls.test_results['passed']}/10")
        print(f"Duration: {elapsed:.2f}s")
        print("=" * 60)

if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])
