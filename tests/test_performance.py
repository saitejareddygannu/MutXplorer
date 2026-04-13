"""
Performance and Load Testing for MutXplorer
Tests system performance under various loads
"""
import requests
import time
import statistics
from concurrent.futures import ThreadPoolExecutor, as_completed

BASE_URL = "http://localhost:5000"

def test_response_time(endpoint, method='GET', headers=None, data=None):
    """Measure response time for an endpoint"""
    start = time.time()
    
    if method == 'GET':
        response = requests.get(endpoint, headers=headers)
    elif method == 'POST':
        response = requests.post(endpoint, headers=headers, json=data)
    
    elapsed = (time.time() - start) * 1000  # Convert to ms
    
    return {
        'status': response.status_code,
        'time_ms': elapsed,
        'success': response.status_code == 200
    }

def test_concurrent_requests(endpoint, num_requests=10, max_workers=5):
    """Test concurrent requests to an endpoint"""
    results = []
    
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = [
            executor.submit(test_response_time, endpoint)
            for _ in range(num_requests)
        ]
        
        for future in as_completed(futures):
            results.append(future.result())
    
    return results

def analyze_performance(results):
    """Analyze performance test results"""
    times = [r['time_ms'] for r in results]
    successes = sum(1 for r in results if r['success'])
    
    return {
        'total_requests': len(results),
        'successful': successes,
        'failed': len(results) - successes,
        'min_time_ms': min(times),
        'max_time_ms': max(times),
        'avg_time_ms': statistics.mean(times),
        'median_time_ms': statistics.median(times),
        'std_dev_ms': statistics.stdev(times) if len(times) > 1 else 0
    }

def main():
    """Run performance tests"""
    print("=" * 60)
    print("PERFORMANCE TESTING")
    print("=" * 60)
    
    # Test 1: Health Check Performance
    print("\n[TEST 1] Health Check Performance")
    print("Testing 20 concurrent requests...")
    
    results = test_concurrent_requests(
        f"{BASE_URL}/health",
        num_requests=20,
        max_workers=5
    )
    
    stats = analyze_performance(results)
    print(f"✅ Completed")
    print(f"   Successful: {stats['successful']}/{stats['total_requests']}")
    print(f"   Avg Response: {stats['avg_time_ms']:.2f}ms")
    print(f"   Min: {stats['min_time_ms']:.2f}ms | Max: {stats['max_time_ms']:.2f}ms")
    
    # Performance Criteria Check
    if stats['avg_time_ms'] < 100:
        print("   ✅ Performance: Excellent (<100ms)")
    elif stats['avg_time_ms'] < 500:
        print("   ✅ Performance: Good (<500ms)")
    else:
        print("   ⚠️  Performance: Needs improvement (>500ms)")
    
    # Test 2: Login Performance
    print("\n[TEST 2] Login Endpoint Performance")
    print("Testing sequential login requests...")
    
    login_times = []
    for i in range(5):
        result = test_response_time(
            f"{BASE_URL}/api/token",
            method='POST',
            data={
                "username": "test@mutxplorer.com",
                "password": "TestPass123!"
            }
        )
        login_times.append(result['time_ms'])
    
    avg_login = statistics.mean(login_times)
    print(f"✅ Login Average: {avg_login:.2f}ms")
    
    if avg_login < 1000:
        print("   ✅ Login Performance: Good (<1s)")
    else:
        print("   ⚠️  Login Performance: Slow (>1s)")
    
    # Test 3: Memory and Resource Usage
    print("\n[TEST 3] Resource Usage")
    print("Monitoring system resources...")
    
    try:
        import psutil
        process = psutil.Process()
        
        memory_mb = process.memory_info().rss / 1024 / 1024
        cpu_percent = process.cpu_percent(interval=1)
        
        print(f"   Memory Usage: {memory_mb:.2f} MB")
        print(f"   CPU Usage: {cpu_percent:.1f}%")
        
        if memory_mb < 500:
            print("   ✅ Memory: Efficient (<500MB)")
        else:
            print("   ⚠️  Memory: High (>500MB)")
            
    except ImportError:
        print("   ⚠️  psutil not installed, skipping resource monitoring")
    
    # Final Summary
    print("\n" + "=" * 60)
    print("PERFORMANCE TEST SUMMARY")
    print("=" * 60)
    print("✅ All performance tests completed")
    print("\nKey Metrics:")
    print(f"  - Health Check: {stats['avg_time_ms']:.2f}ms avg")
    print(f"  - Login: {avg_login:.2f}ms avg")
    print("\nRecommendations:")
    if stats['avg_time_ms'] > 100:
        print("  - Consider caching for health checks")
    if avg_login > 1000:
        print("  - Optimize database queries for authentication")
    print("=" * 60)

if __name__ == "__main__":
    main()
