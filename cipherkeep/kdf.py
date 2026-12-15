"""Key derivation: turn a human password into raw key material.

A password is never used as a key directly.  We run it through a deliberately
slow key-derivation function (KDF) together with a random, per-file salt, so
that

  * the same password produces a *different* key for every file, and
  * guessing passwords costs the attacker real CPU time (brute force,
    rainbow tables and dictionary attacks all become much more expensive).

The KDF returns 64 bytes which are split into two independent keys: one for
confidentiality and one for integrity.  Reusing a single key for both jobs is
a classic cryptographic mistake, so we avoid it from the start.

Two KDF families are provided:

``scrypt``
    Memory-hard.  The default, and the strongest option here.
``pbkdf2-sha256`` / ``pbkdf2-sha512``
    The classic iterated construction -- useful for comparison in a report.
"""

from __future__ import annotations

import hashlib
import os

from cryptography.hazmat.primitives.kdf.scrypt import Scrypt

from .errors import UnsupportedAlgorithmError

# --------------------------------------------------------------------------
# Constants
# --------------------------------------------------------------------------

SALT_LEN = 32          # bytes of random salt stored with every file
NONCE_LEN = 12         # 96-bit nonce: the recommended size for AES-GCM
KEY_LEN = 64           # 32 bytes encryption key + 32 bytes MAC key
ENC_KEY_LEN = 32
MAC_KEY_LEN = 32

KDFS = ("scrypt", "pbkdf2-sha256", "pbkdf2-sha512")
DEFAULT_KDF = "scrypt"

# Cost parameters.  These are stored in the file header, so raising them later
# does not break files that were encrypted with the old settings.
DEFAULT_PARAMS = {
    "scrypt": {"n": 2 ** 15, "r": 8, "p": 1},
    "pbkdf2-sha256": {"iterations": 600_000},
    "pbkdf2-sha512": {"iterations": 600_000},
}

# Cost note: with n=2**15, r=8 a single derivation takes about 0.08 s and
# touches ~32 MiB of memory on a typical laptop.  That is the trade-off we
# want -- imperceptible for one login, ruinous for a brute-force search.


# --------------------------------------------------------------------------
# Random material
# --------------------------------------------------------------------------

def new_salt() -> bytes:
    """Fresh 32-byte salt from the operating system CSPRNG."""
    return os.urandom(SALT_LEN)


def new_nonce() -> bytes:
    """Fresh 12-byte nonce from the operating system CSPRNG.

    A nonce must never repeat for a given key.  Because every file gets a new
    random salt it also gets a new key, so a 96-bit random nonce is safe here.
    """
    return os.urandom(NONCE_LEN)


# --------------------------------------------------------------------------
# Derivation
# --------------------------------------------------------------------------

def default_params(kdf: str) -> dict:
    """Return a copy of the default cost parameters for ``kdf``."""
    if kdf not in KDFS:
        raise UnsupportedAlgorithmError(
            f"unknown key-derivation function: {kdf!r} (known: {', '.join(KDFS)})"
        )
    return dict(DEFAULT_PARAMS[kdf])


def normalise_params(kdf: str, params: dict | None) -> dict:
    """Merge user supplied parameters over the defaults, validating names."""
    merged = default_params(kdf)
    if params:
        for name in params:
            if name not in merged:
                raise UnsupportedAlgorithmError(
                    f"{kdf} has no parameter {name!r}"
                )
        merged.update(params)
    if kdf == "scrypt":
        n = int(merged["n"])
        if n < 2 or (n & (n - 1)):
            raise ValueError("scrypt parameter 'n' must be a power of two >= 2")
        merged["r"] = int(merged["r"])
        merged["p"] = int(merged["p"])
    else:
        merged["iterations"] = int(merged["iterations"])
    return merged


def derive_key(
    password: str | bytes,
    salt: bytes,
    kdf: str = DEFAULT_KDF,
    params: dict | None = None,
    length: int = KEY_LEN,
) -> bytes:
    """Stretch ``password`` into ``length`` bytes of key material."""
    if kdf not in KDFS:
        raise UnsupportedAlgorithmError(
            f"unknown key-derivation function: {kdf!r} (known: {', '.join(KDFS)})"
        )
    if not salt:
        raise ValueError("salt must not be empty")

    secret = password.encode("utf-8") if isinstance(password, str) else bytes(password)
    if not secret:
        raise ValueError("password must not be empty")

    p = normalise_params(kdf, params)

    if kdf == "scrypt":
        function = Scrypt(
            salt=salt,
            length=length,
            n=p["n"],
            r=p["r"],
            p=p["p"],
        )
        return function.derive(secret)

    digest = "sha256" if kdf == "pbkdf2-sha256" else "sha512"
    return hashlib.pbkdf2_hmac(
        digest, secret, salt, p["iterations"], dklen=length
    )


def split_key(master: bytes) -> tuple[bytes, bytes]:
    """Split derived material into ``(encryption_key, mac_key)``."""
    if len(master) < ENC_KEY_LEN + MAC_KEY_LEN:
        raise ValueError("key material is too short to split")
    return master[:ENC_KEY_LEN], master[ENC_KEY_LEN:ENC_KEY_LEN + MAC_KEY_LEN]
