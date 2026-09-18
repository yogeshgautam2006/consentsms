import time
from collections import defaultdict
from typing import Dict, List
from fastapi import Request, HTTPException, status


class RateLimiter:
    """In-memory sliding window rate limiter for security-sensitive endpoints."""

    def __init__(self, times: int = 10, seconds: int = 60, key_prefix: str = "global"):
        self.times = times
        self.seconds = seconds
        self.key_prefix = key_prefix
        self._requests: Dict[str, List[float]] = defaultdict(list)

    def _clean_old_requests(self, key: str, now: float):
        cutoff = now - self.seconds
        self._requests[key] = [t for t in self._requests[key] if t > cutoff]

    def reset(self):
        self._requests.clear()

    async def __call__(self, request: Request):
        # Extract client IP, taking into account standard reverse proxy headers
        client_ip = (
            request.headers.get("x-forwarded-for", "").split(",")[0].strip()
            or request.headers.get("x-real-ip")
            or (request.client.host if request.client else "unknown")
        )
        key = f"{self.key_prefix}:{client_ip}"
        now = time.time()

        self._clean_old_requests(key, now)

        if len(self._requests[key]) >= self.times:
            retry_after = int(self.seconds - (now - self._requests[key][0]))
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=f"Rate limit exceeded. Try again in {max(1, retry_after)} seconds.",
                headers={"Retry-After": str(max(1, retry_after))}
            )

        self._requests[key].append(now)


# Preconfigured rate limiters for critical security routes
auth_rate_limiter = RateLimiter(times=15, seconds=60, key_prefix="auth")
pairing_create_rate_limiter = RateLimiter(times=10, seconds=60, key_prefix="pair_create")
pairing_complete_rate_limiter = RateLimiter(times=10, seconds=60, key_prefix="pair_complete")
