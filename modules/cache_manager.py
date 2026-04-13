"""
Caching Module
Implements query caching for frequently requested genes and analysis results
"""

import logging
import json
import hashlib
from typing import Optional, Dict, Any
from datetime import datetime, timedelta
from functools import wraps
import os

logger = logging.getLogger(__name__)


class CacheManager:
    """
    Simple file-based cache for analysis results
    For production, consider Redis or Memcached
    """
    
    def __init__(self, cache_dir: str = "data/cache", ttl_hours: int = 24):
        self.cache_dir = cache_dir
        self.ttl = timedelta(hours=ttl_hours)
        os.makedirs(cache_dir, exist_ok=True)
        logger.info(f"Cache initialized: {cache_dir}, TTL: {ttl_hours}h")
    
    def _get_cache_key(self, key: str) -> str:
        """Generate cache filename from key"""
        hash_key = hashlib.md5(key.encode()).hexdigest()
        return os.path.join(self.cache_dir, f"{hash_key}.json")
    
    def get(self, key: str) -> Optional[Dict[str, Any]]:
        """Retrieve cached data"""
        cache_file = self._get_cache_key(key)
        
        if not os.path.exists(cache_file):
            logger.debug(f"Cache miss: {key}")
            return None
        
        try:
            with open(cache_file, 'r') as f:
                cached_data = json.load(f)
            
            # Check expiration
            cached_time = datetime.fromisoformat(cached_data['timestamp'])
            if datetime.now() - cached_time > self.ttl:
                logger.debug(f"Cache expired: {key}")
                os.remove(cache_file)
                return None
            
            logger.info(f"Cache hit: {key}")
            return cached_data['data']
            
        except Exception as e:
            logger.error(f"Cache read error: {str(e)}")
            return None
    
    def set(self, key: str, data: Dict[str, Any]) -> bool:
        """Store data in cache"""
        cache_file = self._get_cache_key(key)
        
        try:
            cached_data = {
                'timestamp': datetime.now().isoformat(),
                'key': key,
                'data': data
            }
            
            with open(cache_file, 'w') as f:
                json.dump(cached_data, f)
            
            logger.info(f"Cached: {key}")
            return True
            
        except Exception as e:
            logger.error(f"Cache write error: {str(e)}")
            return False
    
    def delete(self, key: str) -> bool:
        """Delete cached data"""
        cache_file = self._get_cache_key(key)
        
        try:
            if os.path.exists(cache_file):
                os.remove(cache_file)
                logger.info(f"Cache deleted: {key}")
                return True
            return False
        except Exception as e:
            logger.error(f"Cache delete error: {str(e)}")
            return False
    
    def clear_all(self) -> int:
        """Clear all cached data"""
        count = 0
        try:
            for filename in os.listdir(self.cache_dir):
                if filename.endswith('.json'):
                    os.remove(os.path.join(self.cache_dir, filename))
                    count += 1
            logger.info(f"Cleared {count} cache entries")
            return count
        except Exception as e:
            logger.error(f"Cache clear error: {str(e)}")
            return count
    
    def get_stats(self) -> Dict[str, Any]:
        """Get cache statistics"""
        try:
            files = [f for f in os.listdir(self.cache_dir) if f.endswith('.json')]
            total_size = sum(os.path.getsize(os.path.join(self.cache_dir, f)) for f in files)
            
            return {
                'total_entries': len(files),
                'total_size_bytes': total_size,
                'total_size_mb': round(total_size / (1024 * 1024), 2),
                'cache_dir': self.cache_dir,
                'ttl_hours': self.ttl.total_seconds() / 3600
            }
        except Exception as e:
            logger.error(f"Cache stats error: {str(e)}")
            return {}


def cache_result(cache_key_func=None, ttl_hours: int = 24):
    """
    Decorator for caching function results
    
    Args:
        cache_key_func: Function to generate cache key from args
        ttl_hours: Time to live in hours
    
    Example:
        @cache_result(lambda gene: f"gene_analysis_{gene}")
        def analyze_gene(gene_name):
            # expensive operation
            return results
    """
    cache = CacheManager(ttl_hours=ttl_hours)
    
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            # Generate cache key
            if cache_key_func:
                cache_key = cache_key_func(*args, **kwargs)
            else:
                # Default: use function name and args
                cache_key = f"{func.__name__}_{str(args)}_{str(kwargs)}"
            
            # Try to get from cache
            cached_result = cache.get(cache_key)
            if cached_result is not None:
                return cached_result
            
            # Execute function
            result = func(*args, **kwargs)
            
            # Cache result
            cache.set(cache_key, result)
            
            return result
        
        return wrapper
    return decorator


# Global cache instance
_global_cache = None

def get_cache() -> CacheManager:
    """Get global cache instance"""
    global _global_cache
    if _global_cache is None:
        _global_cache = CacheManager()
    return _global_cache
