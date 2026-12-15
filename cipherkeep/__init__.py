"""CipherKeep -- text and file encryption with a separate hashing toolkit.

Public API::

    from cipherkeep import encrypt_bytes, decrypt_bytes

    blob = encrypt_bytes(b"secret", "correct horse battery staple")
    result = decrypt_bytes(blob, "correct horse battery staple")
    print(result.data)          # b'secret'

Everything else (``ciphers``, ``kdf``, ``container``, ``hashing``) is an
implementation detail that the GUI and the tests reach into directly.
"""

from __future__ import annotations

from .container import (
    ALGORITHMS,
    DEFAULT_ALGORITHM,
    Decrypted,
    FileResult,
    decrypt_bytes,
    decrypt_file,
    encrypt_bytes,
    encrypt_file,
    is_container,
    peek_header,
    suggested_output,
    summarise_header,
)
from .errors import (
    CorruptFileError,
    CipherKeepError,
    FormatError,
    UnsupportedAlgorithmError,
    WrongKeyError,
)
from .hashing import (
    HASH_ALGORITHMS,
    OBSOLETE,
    algorithms as hash_algorithms,
    check_password,
    hash_bytes,
    hash_file,
    hash_text,
    hmac_file,
    hmac_hex,
    pbkdf2_password,
    verify,
)
from .kdf import DEFAULT_KDF, KDFS

__version__ = "1.0.0"

__all__ = [
    # container
    "ALGORITHMS",
    "DEFAULT_ALGORITHM",
    "Decrypted",
    "FileResult",
    "decrypt_bytes",
    "decrypt_file",
    "encrypt_bytes",
    "encrypt_file",
    "is_container",
    "peek_header",
    "suggested_output",
    "summarise_header",
    # kdf
    "DEFAULT_KDF",
    "KDFS",
    # hashing
    "HASH_ALGORITHMS",
    "OBSOLETE",
    "hash_algorithms",
    "check_password",
    "hash_bytes",
    "hash_file",
    "hash_text",
    "hmac_file",
    "hmac_hex",
    "pbkdf2_password",
    "verify",
    # errors
    "CorruptFileError",
    "CipherKeepError",
    "FormatError",
    "UnsupportedAlgorithmError",
    "WrongKeyError",
    "__version__",
]
