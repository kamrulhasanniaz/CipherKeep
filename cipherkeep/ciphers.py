"""The symmetric ciphers used by CipherKeep.

Three engines are selectable in the GUI:

``aes-256-gcm``
    The industry standard.  Authenticated encryption: the 16-byte tag appended
    by GCM means a wrong key or a modified file is detected immediately.
    *This is the one to use for real data.*

``custom-sha256-ctr``
    A from-scratch, byte-oriented stream cipher built out of SHA-256 running in
    counter mode, followed by a columnar transposition.  It exists to satisfy
    the "even a custom algorithm" part of the assignment and to show how the
    building blocks fit together.  Integrity comes from a separate
    HMAC-SHA256 tag appended to the ciphertext.

``hybrid``
    The custom cipher applied to the plaintext first, then AES-256-GCM over the
    result.  Two independent layers, two independent keys.

Every engine has the same signature, so the container format can treat them
interchangeably::

    ciphertext = encrypt(algorithm, keys, nonce, plaintext, aad)
    plaintext  = decrypt(algorithm, keys, nonce, ciphertext, aad)
"""

from __future__ import annotations

import hashlib
import hmac as _hmac
import struct
from dataclasses import dataclass

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from .errors import UnsupportedAlgorithmError, WrongKeyError

# --------------------------------------------------------------------------
# Constants
# --------------------------------------------------------------------------

ALGORITHMS = ("aes-256-gcm", "custom-sha256-ctr", "hybrid")
DEFAULT_ALGORITHM = "aes-256-gcm"

BLOCK = 16          # columnar transposition width, also the padding block
MAC_LEN = 32        # HMAC-SHA256 tag length
SHA256_LEN = 32


@dataclass(frozen=True)
class KeySet:
    """A derived key pair: one key for confidentiality, one for integrity."""

    enc: bytes
    mac: bytes


# --------------------------------------------------------------------------
# Small helpers shared by the custom engine
# --------------------------------------------------------------------------

def _keystream(key: bytes, nonce: bytes, length: int) -> bytes:
    """SHA-256 in counter mode: our own (educational) stream cipher core.

    ``keystream = SHA256(key || nonce || counter)`` repeated until long enough.
    This is the same idea as a real stream cipher, with a hash standing in for
    the permutation.
    """
    out = bytearray()
    counter = 0
    while len(out) < length:
        out += hashlib.sha256(key + nonce + struct.pack(">Q", counter)).digest()
        counter += 1
    return bytes(out[:length])


def _column_order(key: bytes, columns: int) -> list[int]:
    """A deterministic permutation of column indices, derived from the key.

    The key is turned into a digest which is then expanded until we have at
    least ``columns`` bytes; sorting the indices by those bytes gives a
    permutation that only somebody holding the key can reproduce.
    """
    seed = hashlib.sha256(key + b"|columnar|").digest()
    material = bytearray()
    counter = 0
    while len(material) < columns:
        material += hashlib.sha256(seed + struct.pack(">I", counter)).digest()
        counter += 1
    # The index in the sort key breaks ties, guaranteeing a true permutation.
    return sorted(range(columns), key=lambda i: (material[i], i))


def _pkcs7_pad(data: bytes, block: int = BLOCK) -> bytes:
    pad = block - (len(data) % block)
    return data + bytes([pad]) * pad


def _pkcs7_unpad(data: bytes, block: int = BLOCK) -> bytes:
    if not data or len(data) % block:
        raise ValueError("invalid padded length")
    pad = data[-1]
    if pad < 1 or pad > block:
        raise ValueError("invalid padding byte")
    if data[-pad:] != bytes([pad]) * pad:
        raise ValueError("inconsistent padding")
    return data[:-pad]


def _transpose(data: bytes, columns: int, order: list[int]) -> bytes:
    """Read a row-major grid out column by column, in ``order``."""
    rows = len(data) // columns
    out = bytearray()
    for column in order:
        for row in range(rows):
            out.append(data[row * columns + column])
    return bytes(out)


def _untranspose(data: bytes, columns: int, order: list[int]) -> bytes:
    """Exact inverse of :func:`_transpose`."""
    rows = len(data) // columns
    grid = bytearray(len(data))
    position = 0
    for column in order:
        for row in range(rows):
            grid[row * columns + column] = data[position]
            position += 1
    return bytes(grid)


def _xor(left: bytes, right: bytes) -> bytes:
    return bytes(a ^ b for a, b in zip(left, right))


# --------------------------------------------------------------------------
# The custom engine
# --------------------------------------------------------------------------

def custom_encrypt(key: bytes, nonce: bytes, plaintext: bytes) -> bytes:
    """Pad, XOR with the SHA-256 keystream, then shuffle columns.

    The returned length is always a multiple of ``BLOCK``.
    """
    padded = _pkcs7_pad(plaintext)
    stream = _keystream(key, nonce, len(padded))
    shuffled = _transpose(_xor(padded, stream), BLOCK, _column_order(key, BLOCK))
    return shuffled


def custom_decrypt(key: bytes, nonce: bytes, data: bytes) -> bytes:
    """Reverse :func:`custom_encrypt`.

    Raises :class:`WrongKeyError` if the padding does not survive, which
    normally means the key was wrong.
    """
    if not data or len(data) % BLOCK:
        raise WrongKeyError("ciphertext is not a valid length")
    shuffled = _untranspose(data, BLOCK, _column_order(key, BLOCK))
    padded = _xor(shuffled, _keystream(key, nonce, len(shuffled)))
    try:
        return _pkcs7_unpad(padded)
    except ValueError:
        raise WrongKeyError("wrong key or damaged data") from None


def _hmac_tag(mac_key: bytes, aad: bytes, nonce: bytes, ciphertext: bytes) -> bytes:
    """Authenticate the header, the nonce and the ciphertext together."""
    return _hmac.new(mac_key, aad + nonce + ciphertext, hashlib.sha256).digest()


# --------------------------------------------------------------------------
# Public interface
# --------------------------------------------------------------------------

def encrypt(
    algorithm: str,
    keys: KeySet,
    nonce: bytes,
    plaintext: bytes,
    aad: bytes = b"",
) -> bytes:
    """Encrypt ``plaintext``.  ``aad`` is authenticated but not encrypted."""
    if algorithm == "aes-256-gcm":
        return AESGCM(keys.enc).encrypt(nonce, plaintext, aad)

    if algorithm == "custom-sha256-ctr":
        ciphertext = custom_encrypt(keys.enc, nonce, plaintext)
        return ciphertext + _hmac_tag(keys.mac, aad, nonce, ciphertext)

    if algorithm == "hybrid":
        inner = custom_encrypt(keys.mac, nonce, plaintext)
        return AESGCM(keys.enc).encrypt(nonce, inner, aad)

    raise UnsupportedAlgorithmError(
        f"unknown algorithm: {algorithm!r} (known: {', '.join(ALGORITHMS)})"
    )


def decrypt(
    algorithm: str,
    keys: KeySet,
    nonce: bytes,
    blob: bytes,
    aad: bytes = b"",
) -> bytes:
    """Reverse :func:`encrypt`, raising :class:`WrongKeyError` on any mismatch."""
    if algorithm == "aes-256-gcm":
        try:
            return AESGCM(keys.enc).decrypt(nonce, blob, aad)
        except Exception:
            raise WrongKeyError("wrong key or damaged data") from None

    if algorithm == "custom-sha256-ctr":
        if len(blob) < MAC_LEN + BLOCK:
            raise WrongKeyError("wrong key or damaged data")
        ciphertext, tag = blob[:-MAC_LEN], blob[-MAC_LEN:]
        expected = _hmac_tag(keys.mac, aad, nonce, ciphertext)
        # compare_digest avoids leaking timing information about the tag.
        if not _hmac.compare_digest(tag, expected):
            raise WrongKeyError("wrong key or damaged data")
        return custom_decrypt(keys.enc, nonce, ciphertext)

    if algorithm == "hybrid":
        try:
            inner = AESGCM(keys.enc).decrypt(nonce, blob, aad)
        except Exception:
            raise WrongKeyError("wrong key or damaged data") from None
        return custom_decrypt(keys.mac, nonce, inner)

    raise UnsupportedAlgorithmError(
        f"unknown algorithm: {algorithm!r} (known: {', '.join(ALGORITHMS)})"
    )
