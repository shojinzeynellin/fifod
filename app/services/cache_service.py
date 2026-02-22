"""
Simple in-memory key-value cache with per-entry TTL.
Thread-safe for asyncio single-process usage via asyncio.Lock.
"""
import asyncio
import time
from typing import Any, Optional


class _CacheEntry:
    __slots__ = ("value", "expires_at")

    def __init__(self, value: Any, ttl: float) -> None:
        self.value = value
        self.expires_at = time.monotonic() + ttl


class TTLCache:
    """
    An asynchronous TTL (Time-To-Live) cache implementation.

    This cache stores key-value pairs with individual expiration times per entry.
    It is designed for single-process asyncio applications and uses asyncio.Lock
    for thread-safe operations within the event loop.

    The cache automatically removes entries when they expire during get operations.
    All cache operations are async and should be awaited.

    Attributes:
        _store (dict[str, _CacheEntry]): Internal dictionary storing cache entries.
        _lock (asyncio.Lock): Lock for thread-safe operations.
    """

    def __init__(self) -> None:
        """Initialize an empty cache with an asyncio lock."""
        self._store: dict[str, _CacheEntry] = {}
        self._lock = asyncio.Lock()

    async def get(self, key: str) -> Optional[Any]:
        """
        Retrieve a value from the cache by key.

        If the key exists and hasn't expired, returns the associated value.
        If the key doesn't exist or has expired, returns None.
        Expired entries are automatically removed from the cache.

        Args:
            key (str): The cache key to look up.

        Returns:
            Optional[Any]: The cached value if found and not expired, None otherwise.
        """
        async with self._lock:
            entry = self._store.get(key)
            if entry is None:
                return None
            if time.monotonic() > entry.expires_at:
                del self._store[key]
                return None
            return entry.value

    async def set(self, key: str, value: Any, ttl: float) -> None:
        """
        Store a value in the cache with a specified TTL.

        Args:
            key (str): The cache key to store under.
            value (Any): The value to cache (can be any Python object).
            ttl (float): Time-to-live in seconds. After this duration,
                the entry will expire and be removed on next access.

        Raises:
            ValueError: If ttl is negative.
        """
        if ttl < 0:
            raise ValueError("TTL cannot be negative")
        async with self._lock:
            self._store[key] = _CacheEntry(value, ttl)

    async def invalidate(self, key: str) -> None:
        """
        Manually remove a specific key from the cache.

        If the key doesn't exist, this operation does nothing (no error raised).

        Args:
            key (str): The cache key to remove.
        """
        async with self._lock:
            self._store.pop(key, None)

    async def clear(self) -> None:
        """
        Remove all entries from the cache.

        This completely empties the cache, removing all stored keys and values.
        """
        async with self._lock:
            self._store.clear()


cache = TTLCache()
