"""Human-readable names for the algorithm identifiers used in the engine.

The tabs only ever show the display strings; the engine only ever sees the
short identifiers.  These maps are the single place the two meet.
"""

from __future__ import annotations

# -- ciphers ---------------------------------------------------------------

ALGO_LABELS: dict[str, str] = {
    "aes-256-gcm": "AES-256-GCM  (recommended)",
    "custom-sha256-ctr": "Custom: SHA-256 stream + transposition",
    "hybrid": "Hybrid: custom layer + AES-256-GCM",
}

ALGO_NOTES: dict[str, str] = {
    "aes-256-gcm": (
        "Industry standard authenticated encryption. Use this for real data."
    ),
    "custom-sha256-ctr": (
        "A from-scratch stream cipher: SHA-256 in counter mode, then a "
        "columnar transposition. Integrity comes from an HMAC-SHA256 tag."
    ),
    "hybrid": (
        "The custom cipher is applied first, then AES-256-GCM over the "
        "result. Two layers, two independent keys."
    ),
}

# -- key derivation --------------------------------------------------------

# Kept short on purpose: these have to fit inside a combo box that shares its
# row with another one, and a truncated label ("scrypt (memory-hard, recommen")
# looks like a bug.
KDF_LABELS: dict[str, str] = {
    "scrypt": "scrypt (memory-hard)",
    "pbkdf2-sha256": "PBKDF2-HMAC-SHA256",
    "pbkdf2-sha512": "PBKDF2-HMAC-SHA512",
}


def _invert(mapping: dict[str, str]) -> dict[str, str]:
    return {display: key for key, display in mapping.items()}


ALGO_FROM_LABEL = _invert(ALGO_LABELS)
KDF_FROM_LABEL = _invert(KDF_LABELS)


def algo_values() -> list[str]:
    return list(ALGO_LABELS.values())


def kdf_values() -> list[str]:
    return list(KDF_LABELS.values())


def algo_id(display: str, fallback: str = "aes-256-gcm") -> str:
    return ALGO_FROM_LABEL.get(display, fallback)


def kdf_id(display: str, fallback: str = "scrypt") -> str:
    return KDF_FROM_LABEL.get(display, fallback)
