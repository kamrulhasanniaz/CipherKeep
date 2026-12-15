"""The CipherKeep container format (``.ck``).

On-disk layout::

    +-----------+-----------+------------------+------------------+
    |  magic    | header len|  header (JSON)   |   ciphertext     |
    |  4 bytes  |  4 bytes  |    variable      |     variable     |
    |  "CIPK"   | big endian|   UTF-8 bytes    |                  |
    +-----------+-----------+------------------+------------------+

Why a custom format at all?  Because the assignment requires that *no other
application can decrypt the file, even given the right key*.  A generic tool
(7-Zip, OpenSSL, GPG) has no idea how to read this layout, and, more
importantly, the header is supplied to the cipher as **associated data**.

That last point is the real security win.  The associated data is
authenticated but not encrypted, so:

  * if an attacker flips a byte in the header -- changing the algorithm name,
    the salt, the stored file name, anything -- decryption fails loudly
    instead of silently producing garbage;
  * a tool that guesses our layout still cannot forge a valid file without
    knowing the key.

The header itself stays readable (like a ZIP central directory), which lets the
GUI show metadata -- algorithm, original name, creation time -- without asking
for the password first.  The trade-off is that the *file name* is not secret;
this is documented in the README.
"""

from __future__ import annotations

import base64
import binascii
import datetime as _dt
import json
import struct
from dataclasses import dataclass
from pathlib import Path

from . import ciphers
from .ciphers import KeySet
from .errors import (
    CorruptFileError,
    FormatError,
    UnsupportedAlgorithmError,
)
from .kdf import (
    DEFAULT_KDF,
    KDFS,
    NONCE_LEN,
    derive_key,
    new_nonce,
    new_salt,
    normalise_params,
    split_key,
)

# --------------------------------------------------------------------------
# Format constants
# --------------------------------------------------------------------------

MAGIC = b"CIPK"
VERSION = 1
APP = "CipherKeep 1.0"

ALGORITHMS = ciphers.ALGORITHMS
DEFAULT_ALGORITHM = ciphers.DEFAULT_ALGORITHM

_LEN = struct.Struct(">I")          # 4-byte big-endian header length
_HEADER_OFFSET = len(MAGIC) + _LEN.size   # = 8

IMMUTABLE_HEADER_FIELDS = ("v", "algo", "kdf", "kdf_params", "salt", "nonce")


# --------------------------------------------------------------------------
# Result types
# --------------------------------------------------------------------------

@dataclass
class Decrypted:
    """The outcome of a successful decryption."""

    data: bytes
    header: dict

    @property
    def filename(self) -> str:
        return str(self.header.get("name") or "")


@dataclass
class FileResult:
    """A small summary returned by the file helpers, for use in the GUI."""

    source: str
    target: str
    algorithm: str
    kdf: str
    input_size: int
    output_size: int
    header: dict

    @property
    def ratio(self) -> float:
        if not self.input_size:
            return 0.0
        return self.output_size / self.input_size


# --------------------------------------------------------------------------
# Base64 helpers (JSON cannot carry raw bytes)
# --------------------------------------------------------------------------

def _b64(data: bytes) -> str:
    return base64.b64encode(data).decode("ascii")


def _unb64(text: str) -> bytes:
    try:
        return base64.b64decode(text, validate=True)
    except (binascii.Error, ValueError):
        raise FormatError("header contains malformed base64 data") from None


# --------------------------------------------------------------------------
# Header handling
# --------------------------------------------------------------------------

def _make_header(
    *,
    algorithm: str,
    kdf: str,
    params: dict,
    salt: bytes,
    nonce: bytes,
    filename: str,
    size: int,
) -> dict:
    return {
        "app": APP,
        "v": VERSION,
        "algo": algorithm,
        "kdf": kdf,
        "kdf_params": params,
        "salt": _b64(salt),
        "nonce": _b64(nonce),
        "name": str(filename or ""),
        "size": int(size),
        "created": _dt.datetime.now(_dt.timezone.utc).isoformat(timespec="seconds"),
    }


def _serialise(header: dict) -> bytes:
    """Canonical JSON bytes.

    These exact bytes are what the cipher authenticates, so the encoding must
    be stable: no spaces, sorted keys, UTF-8.
    """
    return json.dumps(
        header, separators=(",", ":"), sort_keys=True, ensure_ascii=False
    ).encode("utf-8")


def _validate_header(header: dict) -> None:
    for field in IMMUTABLE_HEADER_FIELDS:
        if field not in header:
            raise FormatError(f"header is missing the {field!r} field")

    try:
        version = int(header["v"])
    except (TypeError, ValueError):
        raise FormatError("header version is not a number") from None

    if version < 1:
        raise FormatError(f"invalid header version: {version}")
    if version > VERSION:
        raise FormatError(
            f"this file was written by a newer CipherKeep (format v{version}); "
            f"this build understands up to v{VERSION}"
        )
    if header["algo"] not in ALGORITHMS:
        raise FormatError(f"unsupported algorithm in header: {header['algo']!r}")
    if header["kdf"] not in KDFS:
        raise FormatError(f"unsupported KDF in header: {header['kdf']!r}")
    if not isinstance(header["kdf_params"], dict):
        raise FormatError("header field 'kdf_params' is not an object")


# --------------------------------------------------------------------------
# Framing
# --------------------------------------------------------------------------

def pack(header: dict, ciphertext: bytes) -> bytes:
    """Frame a header and ciphertext into a complete container."""
    raw = _serialise(header)
    if len(raw) > 0xFFFFFFFF:
        raise FormatError("header is unreasonably large")
    return MAGIC + _LEN.pack(len(raw)) + raw + ciphertext


def unpack(blob: bytes) -> tuple[dict, bytes, bytes]:
    """Split a container into ``(header, header_bytes, ciphertext)``.

    ``header_bytes`` is returned separately because the caller must feed the
    *original* bytes to the cipher as associated data.
    """
    if len(blob) <= _HEADER_OFFSET:
        raise FormatError("file is too small to be a CipherKeep container")
    if blob[: len(MAGIC)] != MAGIC:
        raise FormatError(
            "this is not a CipherKeep container (magic bytes do not match)"
        )

    (length,) = _LEN.unpack_from(blob, len(MAGIC))
    end = _HEADER_OFFSET + length
    if end > len(blob):
        raise FormatError("declared header length runs past the end of the file")

    raw = blob[_HEADER_OFFSET:end]
    try:
        header = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise FormatError("container header is not valid JSON") from None

    if not isinstance(header, dict):
        raise FormatError("container header is not a JSON object")

    return header, raw, blob[end:]


# --------------------------------------------------------------------------
# Encrypt / decrypt bytes
# --------------------------------------------------------------------------

def encrypt_bytes(
    plaintext: bytes,
    password: str | bytes,
    *,
    algorithm: str = DEFAULT_ALGORITHM,
    kdf: str = DEFAULT_KDF,
    kdf_params: dict | None = None,
    filename: str = "",
) -> bytes:
    """Encrypt ``plaintext`` and return a complete ``.ck`` container."""
    if algorithm not in ALGORITHMS:
        raise UnsupportedAlgorithmError(
            f"unknown algorithm: {algorithm!r} (known: {', '.join(ALGORITHMS)})"
        )

    params = normalise_params(kdf, kdf_params)
    salt = new_salt()
    nonce = new_nonce()

    encryption_key, mac_key = split_key(derive_key(password, salt, kdf, params))

    header = _make_header(
        algorithm=algorithm,
        kdf=kdf,
        params=params,
        salt=salt,
        nonce=nonce,
        filename=filename,
        size=len(plaintext),
    )
    raw_header = _serialise(header)

    ciphertext = ciphers.encrypt(
        algorithm,
        KeySet(encryption_key, mac_key),
        nonce,
        plaintext,
        aad=raw_header,
    )
    return MAGIC + _LEN.pack(len(raw_header)) + raw_header + ciphertext


def decrypt_bytes(blob: bytes, password: str | bytes) -> Decrypted:
    """Decrypt a container, returning the plaintext together with its header.

    Raises :class:`~cipherkeep.errors.WrongKeyError` when the password is
    wrong *or* the file has been tampered with -- the two cases are
    deliberately indistinguishable to the caller.
    """
    header, raw_header, ciphertext = unpack(blob)
    _validate_header(header)

    salt = _unb64(header["salt"])
    nonce = _unb64(header["nonce"])
    if len(nonce) != NONCE_LEN:
        raise CorruptFileError(
            f"header declares a {len(nonce)}-byte nonce; expected {NONCE_LEN}"
        )

    try:
        params = normalise_params(header["kdf"], header["kdf_params"])
        encryption_key, mac_key = split_key(
            derive_key(password, salt, header["kdf"], params)
        )
    except UnsupportedAlgorithmError as exc:
        raise CorruptFileError(str(exc)) from None

    plaintext = ciphers.decrypt(
        header["algo"],
        KeySet(encryption_key, mac_key),
        nonce,
        ciphertext,
        aad=raw_header,
    )
    return Decrypted(data=plaintext, header=header)


# --------------------------------------------------------------------------
# Encrypt / decrypt files
# --------------------------------------------------------------------------

def encrypt_file(
    source: str | Path,
    target: str | Path,
    password: str | bytes,
    *,
    algorithm: str = DEFAULT_ALGORITHM,
    kdf: str = DEFAULT_KDF,
    kdf_params: dict | None = None,
) -> FileResult:
    """Encrypt a file of any type into a ``.ck`` container."""
    src = Path(source)
    if not src.is_file():
        raise FileNotFoundError(f"no such file: {src}")

    plaintext = src.read_bytes()
    blob = encrypt_bytes(
        plaintext,
        password,
        algorithm=algorithm,
        kdf=kdf,
        kdf_params=kdf_params,
        filename=src.name,
    )

    dst = Path(target)
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_bytes(blob)

    return FileResult(
        source=str(src),
        target=str(dst),
        algorithm=algorithm,
        kdf=kdf,
        input_size=len(plaintext),
        output_size=len(blob),
        header={
            "name": src.name,
            "size": len(plaintext),
            "algo": algorithm,
            "kdf": kdf,
        },
    )


def decrypt_file(
    source: str | Path,
    target: str | Path,
    password: str | bytes,
) -> FileResult:
    """Decrypt a ``.ck`` container back into a file.

    If ``target`` is an existing directory the original file name stored in the
    header is used inside it.
    """
    src = Path(source)
    if not src.is_file():
        raise FileNotFoundError(f"no such file: {src}")

    blob = src.read_bytes()
    result = decrypt_bytes(blob, password)

    dst = Path(target)
    if dst.is_dir():
        dst = dst / (result.filename or "decrypted.bin")

    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_bytes(result.data)

    return FileResult(
        source=str(src),
        target=str(dst),
        algorithm=str(result.header.get("algo", "")),
        kdf=str(result.header.get("kdf", "")),
        input_size=len(blob),
        output_size=len(result.data),
        header=result.header,
    )


# --------------------------------------------------------------------------
# Inspection (no password required)
# --------------------------------------------------------------------------

def is_container(value: bytes | str | Path) -> bool:
    """Cheap check for the ``CIPK`` magic bytes."""
    try:
        blob = Path(value).read_bytes()[:len(MAGIC)] if not isinstance(value, bytes) else value[:len(MAGIC)]
    except OSError:
        return False
    return blob == MAGIC


def peek_header(value: bytes | str | Path) -> dict:
    """Read a container's header without decrypting anything.

    The header is authenticated, not encrypted, so it can be read freely --
    but any modification to it will be caught during decryption.
    """
    blob = Path(value).read_bytes() if not isinstance(value, bytes) else value
    header, _raw, _ciphertext = unpack(blob)
    _validate_header(header)
    return header


def suggested_output(path: str | Path, *, encrypting: bool) -> str:
    """Propose an output path for the GUI's file pickers."""
    p = Path(path)
    if encrypting:
        return str(p) + ".ck"
    if p.suffix.lower() == ".ck":
        return str(p.with_suffix(""))
    return str(p.with_name(p.name + ".decrypted"))


def summarise_header(header: dict) -> str:
    """Human-readable one-block description of a container header."""
    size = header.get("size")
    size_text = f"{size:,} bytes" if isinstance(size, int) else "unknown"
    lines = [
        f"Application      : {header.get('app', '?')}",
        f"Format version   : {header.get('v', '?')}",
        f"Cipher           : {header.get('algo', '?')}",
        f"Key derivation   : {header.get('kdf', '?')}",
        f"KDF parameters   : {header.get('kdf_params', {})}",
        f"Original name    : {header.get('name') or '(not recorded)'}",
        f"Original size    : {size_text}",
        f"Created (UTC)    : {header.get('created', '?')}",
        f"Header MAC       : authenticated as associated data",
    ]
    return "\n".join(lines)
