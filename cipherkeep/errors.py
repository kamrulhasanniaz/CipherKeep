"""Exception types used across CipherKeep.

Keeping every failure in one small hierarchy means the GUI can catch
``CipherKeepError`` and show a friendly message, while the command line
tool (and the test suite) can still tell the cases apart.
"""

from __future__ import annotations


class CipherKeepError(Exception):
    """Base class for every error raised by CipherKeep."""


class FormatError(CipherKeepError):
    """The data is not a CipherKeep container, or the header is damaged."""


class CorruptFileError(CipherKeepError):
    """The container looks structurally right but is internally inconsistent."""


class WrongKeyError(CipherKeepError):
    """The key (k) is wrong.

    Raised when authentication of the ciphertext fails.  Note that a wrong key
    and a tampered file are deliberately reported the same way: an attacker
    learns nothing about *why* decryption failed.
    """


class UnsupportedAlgorithmError(CipherKeepError):
    """A cipher or KDF name that this build does not implement was requested."""
