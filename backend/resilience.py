"""
Resilience and Reliability Module
Provides retry mechanisms, health checks, and error recovery
"""
import asyncio
import logging
import functools
from datetime import datetime, timezone
from typing import Callable, Any, Optional

logger = logging.getLogger(__name__)


class CircuitBreaker:
    """Circuit breaker pattern for external service calls"""
    
    def __init__(self, failure_threshold: int = 5, recovery_timeout: int = 60):
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self.failure_count = 0
        self.last_failure_time = None
        self.state = "closed"  # closed, open, half-open
    
    def can_execute(self) -> bool:
        """Check if we can execute the call"""
        if self.state == "closed":
            return True
        
        if self.state == "open":
            # Check if recovery timeout has passed
            if self.last_failure_time and \
               (datetime.now(timezone.utc) - self.last_failure_time).total_seconds() > self.recovery_timeout:
                self.state = "half-open"
                return True
            return False
        
        # half-open state - allow one call to test
        return True
    
    def record_success(self):
        """Record successful call"""
        self.failure_count = 0
        self.state = "closed"
    
    def record_failure(self):
        """Record failed call"""
        self.failure_count += 1
        self.last_failure_time = datetime.now(timezone.utc)
        
        if self.failure_count >= self.failure_threshold:
            self.state = "open"
            logger.warning(f"Circuit breaker opened after {self.failure_count} failures")


def retry_with_backoff(
    max_retries: int = 3,
    base_delay: float = 1.0,
    max_delay: float = 60.0,
    exponential_base: float = 2.0,
    exceptions: tuple = (Exception,)
):
    """
    Decorator for retry with exponential backoff
    
    Args:
        max_retries: Maximum number of retry attempts
        base_delay: Initial delay between retries (seconds)
        max_delay: Maximum delay between retries (seconds)
        exponential_base: Base for exponential backoff
        exceptions: Tuple of exceptions to catch and retry
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        async def wrapper(*args, **kwargs) -> Any:
            last_exception = None
            
            for attempt in range(max_retries + 1):
                try:
                    result = await func(*args, **kwargs)
                    
                    # Log recovery if this was a retry
                    if attempt > 0:
                        logger.info(f"{func.__name__} succeeded after {attempt} retries")
                    
                    return result
                    
                except exceptions as e:
                    last_exception = e
                    
                    if attempt < max_retries:
                        # Calculate delay with exponential backoff
                        delay = min(base_delay * (exponential_base ** attempt), max_delay)
                        
                        logger.warning(
                            f"{func.__name__} failed (attempt {attempt + 1}/{max_retries + 1}): {str(e)}. "
                            f"Retrying in {delay:.1f}s..."
                        )
                        
                        await asyncio.sleep(delay)
                    else:
                        logger.error(
                            f"{func.__name__} failed after {max_retries + 1} attempts: {str(e)}"
                        )
            
            # All retries exhausted
            raise last_exception
        
        return wrapper
    return decorator


async def with_timeout(coro, timeout: float, default=None):
    """
    Execute coroutine with timeout and default value
    
    Args:
        coro: Coroutine to execute
        timeout: Timeout in seconds
        default: Default value to return on timeout
    """
    try:
        return await asyncio.wait_for(coro, timeout=timeout)
    except asyncio.TimeoutError:
        logger.warning(f"Operation timed out after {timeout}s, returning default value")
        return default


class HealthCheck:
    """Health check system for monitoring service status"""
    
    def __init__(self):
        self.checks = {}
        self.last_check_time = {}
    
    def register(self, name: str, check_func: Callable, interval: int = 60):
        """Register a health check"""
        self.checks[name] = {
            "func": check_func,
            "interval": interval,
            "status": "unknown",
            "last_error": None
        }
    
    async def run_check(self, name: str) -> dict:
        """Run a specific health check"""
        if name not in self.checks:
            return {"status": "error", "message": f"Unknown check: {name}"}
        
        check = self.checks[name]
        
        # Check if we need to run this check
        last_check = self.last_check_time.get(name)
        if last_check:
            elapsed = (datetime.now(timezone.utc) - last_check).total_seconds()
            if elapsed < check["interval"]:
                return {
                    "status": check["status"],
                    "message": "Using cached result",
                    "last_error": check["last_error"]
                }
        
        # Run the check
        try:
            result = await check["func"]()
            check["status"] = "healthy"
            check["last_error"] = None
            self.last_check_time[name] = datetime.now(timezone.utc)
            
            return {
                "status": "healthy",
                "result": result
            }
        except Exception as e:
            check["status"] = "unhealthy"
            check["last_error"] = str(e)
            
            logger.error(f"Health check '{name}' failed: {str(e)}")
            
            return {
                "status": "unhealthy",
                "error": str(e)
            }
    
    async def run_all_checks(self) -> dict:
        """Run all registered health checks"""
        results = {}
        
        for name in self.checks:
            results[name] = await self.run_check(name)
        
        # Determine overall health
        all_healthy = all(r.get("status") == "healthy" for r in results.values())
        
        return {
            "overall": "healthy" if all_healthy else "degraded",
            "checks": results,
            "timestamp": datetime.now(timezone.utc).isoformat()
        }


# Global health check instance
health_check = HealthCheck()


async def safe_db_operation(db_func: Callable, *args, max_retries: int = 3, **kwargs) -> Optional[Any]:
    """
    Safely execute database operation with retries
    
    Args:
        db_func: Database function to execute
        max_retries: Maximum retry attempts
        *args, **kwargs: Arguments to pass to db_func
    """
    for attempt in range(max_retries):
        try:
            return await db_func(*args, **kwargs)
        except Exception as e:
            logger.warning(f"DB operation failed (attempt {attempt + 1}/{max_retries}): {str(e)}")
            
            if attempt < max_retries - 1:
                await asyncio.sleep(2 ** attempt)  # Exponential backoff
            else:
                logger.error(f"DB operation failed after {max_retries} attempts")
                raise
    
    return None


def log_execution_time(func: Callable) -> Callable:
    """Decorator to log execution time of async functions"""
    @functools.wraps(func)
    async def wrapper(*args, **kwargs):
        start_time = datetime.now(timezone.utc)
        
        try:
            result = await func(*args, **kwargs)
            
            elapsed = (datetime.now(timezone.utc) - start_time).total_seconds()
            logger.info(f"{func.__name__} completed in {elapsed:.2f}s")
            
            return result
        except Exception as e:
            elapsed = (datetime.now(timezone.utc) - start_time).total_seconds()
            logger.error(f"{func.__name__} failed after {elapsed:.2f}s: {str(e)}")
            raise
    
    return wrapper
