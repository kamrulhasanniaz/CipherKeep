"""Hashing, message authentication and password storage.

This module is deliberately separate from the encryption engine.  Hashing is a
*one-way* operation: there is no key (for a plain digest) and no way back.  The
assignment asks for it as its own feature, and keeping it apart makes that
distinction obvious in the code as well as in the report.

Four things are provided:

``hash_bytes`` / ``hash_file``
    A plain digest of some data -- the "fingerprint" use of hashing.
``hmac_hex``
    A *keyed* digest, which proves both integrity and authenticity.
``pbkdf2_password`` / ``check_password``
    Correct password storage: never keep the password itself, keep a slow
    salted digest of it in a standard ``algo$iterations$salt$hash`` string.
``verify``
    Constant-time comparison, so checking a hash does not leak information
    through timing.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import secrets

# --------------------------------------------------------------------------
# Available algorithms
# --------------------------------------------------------------------------

HASH_ALGORITHMS: dict[str, str] = {
    "MD5": "md5",
    "SHA-1": "sha1",
    "SHA-224": "sha224",
    "SHA-256": "sha256",
    "SHA-384": "sha384",
    "SHA-512": "sha512",
    "SHA3-256": "sha3_256",
    "SHA3-512": "sha3_512",
    "BLAKE2b": "blake2b",
    "BLAKE2s": "blake2s",
}

# Present so a report can show *why* they are obsolete, not for real use.
OBSOLETE = ("MD5", "SHA-1")

NOTEBOOK = {
    "MD5": "Broken - collisions are trivial to produce. Comparison only.",
    "SHA-1": "Broken - practical collisions exist since 2017. Comparison only.",
    "SHA-224": "Truncated SHA-2. Fine, but SHA-256 is standard.",
    "SHA-256": "Recommended default. 128-bit collision resistance.",
    "SHA-384": "Truncated SHA-512. Strong, slightly slower than SHA-256.",
    "SHA-512": "Strong. Faster than SHA-256 on 64-bit hardware.",
    "SHA3-256": "Keccak sponge. Different design from SHA-2, same strength.",
    "SHA3-512": "Keccak sponge, wide output.",
    "BLAKE2b": "Modern and very fast; optimised for 64-bit CPUs.",
    "BLAKE2s": "Modern and fast; optimised for 8- to 32-bit CPUs.",
}

DEFAULT_HASH = "SHA-256"
CHUNK_SIZE = 1 << 20     # 1 MiB, used when streaming a file

PBKDF2_DEFAULT_ITERATIONS = 600_000


# --------------------------------------------------------------------------
# Internals
# --------------------------------------------------------------------------

def algorithms() -> list[str]:
    """Names accepted by the ``algorithm`` arguments below."""
    return list(HASH_ALGORITHMS)


def _resolve(algorithm: str) -> str:
    """Map a friendly name to a :mod:`hashlib` name."""
    if algorithm in HASH_ALGORITHMS:
        return HASH_ALGORITHMS[algorithm]
    lowered = str(algorithm).lower().replace("-", "")
    for name, digest in HASH_ALGORITHMS.items():
        if name.lower().replace("-", "") == lowered or digest == lowered:
            return digest
    raise ValueError(
        f"unknown hash algorithm: {algorithm!r} "
        f"(known: {', '.join(HASH_ALGORITHMS)})"
    )


def _new_digest(digest_name: str):
    try:
        return hashlib.new(digest_name)
    except ValueError:
        raise ValueError(f"this Python build has no {digest_name!r} hash") from None


# --------------------------------------------------------------------------
# Plain digests
# --------------------------------------------------------------------------

def hash_bytes(data: bytes, algorithm: str = DEFAULT_HASH) -> str:
    """Hexadecimal digest of ``data``."""
    digest = _new_digest(_resolve(algorithm))
    digest.update(data)
    return digest.hexdigest()


def hash_text(text: str, algorithm: str = DEFAULT_HASH) -> str:
    """Digest of a string, encoded as UTF-8 first."""
    return hash_bytes(text.encode("utf-8"), algorithm)


def hash_file(
    path,
    algorithm: str = DEFAULT_HASH,
    chunk_size: int = CHUNK_SIZE,
) -> str:
    """Digest of a file, streamed in chunks so huge files stay cheap."""
    digest = _new_digest(_resolve(algorithm))
    with open(path, "rb") as handle:
        while True:
            block = handle.read(chunk_size)
            if not block:
                break
            digest.update(block)
    return digest.hexdigest()


# --------------------------------------------------------------------------
# Keyed digests
# --------------------------------------------------------------------------

def hmac_hex(
    data: bytes,
    key: str | bytes,
    algorithm: str = DEFAULT_HASH,
) -> str:
    """Keyed digest (HMAC) of ``data`` -- integrity *and* authenticity."""
    secret = key.encode("utf-8") if isinstance(key, str) else bytes(key)
    digest_name = _resolve(algorithm)
    return hmac.new(secret, data, digest_name).hexdigest()


def hmac_file(
    path,
    key: str | bytes,
    algorithm: str = DEFAULT_HASH,
    chunk_size: int = CHUNK_SIZE,
) -> str:
    """Keyed digest of a file, streamed so large files stay cheap."""
    secret = key.encode("utf-8") if isinstance(key, str) else bytes(key)
    digest = hmac.new(secret, digestmod=_resolve(algorithm))
    with open(path, "rb") as handle:
        while True:
            block = handle.read(chunk_size)
            if not block:
                break
            digest.update(block)
    return digest.hexdigest()


def verify(expected: str, actual: str) -> bool:
    """Compare two hex digests without leaking timing information."""
    return hmac.compare_digest(
        str(expected).strip().lower(), str(actual).strip().lower()
    )


# --------------------------------------------------------------------------
# Password storage
# --------------------------------------------------------------------------

def pbkdf2_password(
    password: str,
    *,
    salt: bytes | None = None,
    iterations: int = PBKDF2_DEFAULT_ITERATIONS,
    algorithm: str = "SHA-256",
    length: int = 32,
) -> str:
    """Hash a password for storage, returning a self-describing string.

    Format::

        pbkdf2_sha256$600000$<base64 salt>$<base64 hash>

    All the parameters needed to check the password later are included, so the
    scheme can be upgraded without invalidating old records.
    """
    if not password:
        raise ValueError("password must not be empty")
    salt = salt if salt is not None else secrets.token_bytes(16)
    digest_name = _resolve(algorithm)
    derived = hashlib.pbkdf2_hmac(
        digest_name, password.encode("utf-8"), salt, iterations, dklen=length
    )
    return _encode_record(digest_name, iterations, salt, derived)


def _encode_record(digest_name: str, iterations: int, salt: bytes, derived: bytes) -> str:
    return "pbkdf2_{}${}${}${}".format(
        digest_name,
        iterations,
        base64.b64encode(salt).decode("ascii"),
        base64.b64encode(derived).decode("ascii"),
    )


def check_password(password: str, record: str) -> bool:
    """Check ``password`` against a record produced by :func:`pbkdf2_password`."""
    try:
        scheme, iterations_text, salt_text, hash_text = record.split("$")
        if not scheme.startswith("pbkdf2_"):
            return False
        digest_name = scheme[len("pbkdf2_"):]
        iterations = int(iterations_text)
        salt = base64.b64decode(salt_text, validate=True)
        expected = base64.b64decode(hash_text, validate=True)
    except (ValueError, TypeError):
        return False

    derived = hashlib.pbkdf2_hmac(
        digest_name, password.encode("utf-8"), salt, iterations, dklen=len(expected)
    )
    return hmac.compare_digest(derived, expected)


def describe(algorithm: str) -> str:
    """One-line explanation of an algorithm, for the GUI."""
    return NOTEBOOK.get(algorithm, "")
