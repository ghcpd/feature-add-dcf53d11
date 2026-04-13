"""Tests that verify MemcachedBytecodeCache key construction and
round-trip dump/load behaviour with a mock memcache client."""

from jinja2.bccache import Bucket, MemcachedBytecodeCache


class _SimpleMemcache:
    """Minimal in-memory memcache mock."""

    def __init__(self):
        self._store: dict[str, bytes] = {}
        self.last_key: str | None = None

    def get(self, key: str) -> bytes | None:
        return self._store.get(key)

    def set(self, key: str, value: bytes, timeout: int | None = None) -> None:
        self.last_key = key
        self._store[key] = value


class TestMemcachedKeyFormat:
    """The cache key stored in the backend must equal the user-supplied
    prefix concatenated directly with the bucket key — no extra path
    segments, version tokens, or other decorations should be injected."""

    def test_default_prefix_key(self):
        """With the default prefix, the stored key should be
        ``'jinja2/bytecode/<bucket_key>'``."""
        mc = _SimpleMemcache()
        cache = MemcachedBytecodeCache(mc)

        bucket = Bucket(None, "mykey", "")
        bucket.code = "code"
        cache.dump_bytecode(bucket)

        assert mc.last_key == "jinja2/bytecode/mykey"

    def test_custom_prefix_key(self):
        """A user-supplied prefix must be used verbatim."""
        mc = _SimpleMemcache()
        cache = MemcachedBytecodeCache(mc, prefix="app1/cache/")

        bucket = Bucket(None, "abc123", "")
        bucket.code = "code"
        cache.dump_bytecode(bucket)

        assert mc.last_key == "app1/cache/abc123"

    def test_dump_load_round_trip(self):
        """Bytecode written via dump_bytecode must be retrievable via
        load_bytecode using the same prefix and bucket key."""
        mc = _SimpleMemcache()
        cache = MemcachedBytecodeCache(mc)

        # Write
        b_write = Bucket(None, "tpl", "")
        b_write.code = "hello"
        cache.dump_bytecode(b_write)

        # Read back with a fresh bucket
        b_read = Bucket(None, "tpl", "")
        cache.load_bytecode(b_read)

        assert b_read.code == "hello"

    def test_prefix_attribute_reflects_stored_key(self):
        """The ``prefix`` attribute set on the cache should be the sole
        prefix used when building the final memcache key."""
        mc = _SimpleMemcache()
        prefix = "custom/prefix/"
        cache = MemcachedBytecodeCache(mc, prefix=prefix)

        bucket = Bucket(None, "k", "")
        bucket.code = "x"
        cache.dump_bytecode(bucket)

        # The stored key must start with exactly the provided prefix
        assert mc.last_key is not None
        assert mc.last_key.startswith(prefix)
        # And after removing the prefix, only the bucket key should remain
        assert mc.last_key[len(prefix):] == "k"
