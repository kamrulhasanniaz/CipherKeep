"""Self-tests for the CipherKeep engine.

Run them with::

    python -m unittest discover -v

These are the tests worth showing in a report: they demonstrate a round trip
for every cipher, that a *wrong key* is rejected, and -- most importantly --
that a single flipped byte anywhere in the file is detected instead of being
silently decrypted into garbage.
"""

from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path

from cipherkeep import (
    FormatError,
    WrongKeyError,
    decrypt_bytes,
    decrypt_file,
    encrypt_bytes,
    encrypt_file,
    hash_bytes,
    hash_file,
    hash_text,
    hmac_hex,
    is_container,
    peek_header,
    check_password,
    pbkdf2_password,
    verify,
)
from cipherkeep.ciphers import ALGORITHMS
from cipherkeep import hashing

PASSWORD = "correct horse battery staple"
OTHER_PASSWORD = "Tr0ub4dor&3"


class RoundTripTests(unittest.TestCase):
    """Every cipher must survive encrypt -> decrypt unchanged."""

    SAMPLES = [
        b"",
        b"a",
        b"hello world",
        b"x" * 4096,
        bytes(range(256)) * 3,
        "unicode: অ আ ই café \U0001f512".encode("utf-8"),
    ]

    def test_all_algorithms_round_trip(self):
        for algorithm in ALGORITHMS:
            for sample in self.SAMPLES:
                with self.subTest(algorithm=algorithm, size=len(sample)):
                    blob = encrypt_bytes(sample, PASSWORD, algorithm=algorithm)
                    self.assertTrue(is_container(blob))
                    result = decrypt_bytes(blob, PASSWORD)
                    self.assertEqual(result.data, sample)

    def test_all_kdfs_round_trip(self):
        for kdf in ("scrypt", "pbkdf2-sha256", "pbkdf2-sha512"):
            with self.subTest(kdf=kdf):
                params = None if kdf == "scrypt" else {"iterations": 1_000}
                blob = encrypt_bytes(
                    b"payload", PASSWORD, kdf=kdf, kdf_params=params
                )
                self.assertEqual(decrypt_bytes(blob, PASSWORD).data, b"payload")

    def test_same_input_gives_different_output(self):
        """A fresh salt and nonce every time -- no deterministic ciphertext."""
        first = encrypt_bytes(b"same message", PASSWORD)
        second = encrypt_bytes(b"same message", PASSWORD)
        self.assertNotEqual(first, second)


class WrongKeyTests(unittest.TestCase):
    """A wrong key must fail loudly, for every algorithm."""

    def test_wrong_password_is_rejected(self):
        for algorithm in ALGORITHMS:
            with self.subTest(algorithm=algorithm):
                blob = encrypt_bytes(b"top secret", PASSWORD, algorithm=algorithm)
                with self.assertRaises(WrongKeyError):
                    decrypt_bytes(blob, OTHER_PASSWORD)

    def test_empty_password_is_rejected_by_encryption(self):
        with self.assertRaises(ValueError):
            encrypt_bytes(b"data", "")


class TamperTests(unittest.TestCase):
    """Flipping one bit anywhere must be detected."""

    def _flip(self, blob: bytes, index: int) -> bytes:
        mutated = bytearray(blob)
        mutated[index] ^= 0x01
        return bytes(mutated)

    def test_tampered_ciphertext_is_detected(self):
        for algorithm in ALGORITHMS:
            with self.subTest(algorithm=algorithm):
                blob = encrypt_bytes(b"integrity matters", PASSWORD, algorithm=algorithm)
                with self.assertRaises(WrongKeyError):
                    decrypt_bytes(self._flip(blob, len(blob) - 1), PASSWORD)

    def test_tampered_header_is_detected(self):
        """The header is associated data, so editing it breaks decryption."""
        blob = encrypt_bytes(b"header is authenticated", PASSWORD)
        # The header JSON starts at byte 8; rewrite one byte inside it.
        mutated = bytearray(blob)
        mutated[12] = ord("X") if mutated[12] != ord("X") else ord("Y")
        with self.assertRaises((WrongKeyError, FormatError)):
            decrypt_bytes(bytes(mutated), PASSWORD)

    def test_garbage_is_rejected(self):
        with self.assertRaises(FormatError):
            decrypt_bytes(b"this is just a plain text file, not a container", PASSWORD)

    def test_truncated_container_is_rejected(self):
        blob = encrypt_bytes(b"short", PASSWORD)
        with self.assertRaises(FormatError):
            decrypt_bytes(blob[:6], PASSWORD)


class FileTests(unittest.TestCase):
    """Encrypting and decrypting real files on disk."""

    def test_binary_file_round_trip(self):
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            original = folder / "photo.jpg"
            payload = os.urandom(200_000)          # pretend it is an image
            original.write_bytes(payload)

            sealed = folder / "photo.jpg.ck"
            result = encrypt_file(original, sealed, PASSWORD)
            self.assertTrue(sealed.is_file())
            self.assertNotEqual(sealed.read_bytes(), payload)
            self.assertGreater(result.output_size, result.input_size)

            restored = folder / "restored.jpg"
            decrypt_file(sealed, restored, PASSWORD)
            self.assertEqual(restored.read_bytes(), payload)

    def test_wrong_password_leaves_no_output_file(self):
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            original = folder / "notes.txt"
            original.write_text("just some notes", encoding="utf-8")

            sealed = folder / "notes.txt.ck"
            encrypt_file(original, sealed, PASSWORD)

            # A path that does not exist yet, so we can prove that a failed
            # decryption writes nothing at all.
            restored = folder / "recovered.txt"
            with self.assertRaises(WrongKeyError):
                decrypt_file(sealed, restored, OTHER_PASSWORD)
            self.assertFalse(restored.exists())

    def test_header_can_be_read_without_password(self):
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            original = folder / "report.pdf"
            original.write_bytes(b"%PDF-1.4 fake")
            sealed = folder / "report.pdf.ck"
            encrypt_file(original, sealed, PASSWORD, algorithm="hybrid")

            header = peek_header(sealed)
            self.assertEqual(header["name"], "report.pdf")
            self.assertEqual(header["algo"], "hybrid")
            self.assertEqual(header["size"], len(b"%PDF-1.4 fake"))


class HashingTests(unittest.TestCase):
    """Known-answer tests plus the password-storage helpers."""

    def test_known_vectors(self):
        self.assertEqual(
            hash_text("abc", "SHA-256"),
            "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad",
        )
        self.assertEqual(
            hash_text("abc", "MD5"), "900150983cd24fb0d6963f7d28e17f72"
        )
        self.assertEqual(
            hash_text("abc", "SHA-1"), "a9993e364706816aba3e25717850c26c9cd0d89d"
        )

    def test_hmac_rfc4231_case_2(self):
        self.assertEqual(
            hmac_hex(b"what do ya want for nothing?", "Jefe", "SHA-256"),
            "5bdcc146bf60754e6a042426089575c75a003f089d2739839dec58b964ec3843",
        )

    def test_file_and_bytes_agree(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "data.bin"
            payload = os.urandom(5000)
            path.write_bytes(payload)
            self.assertEqual(hash_file(path), hash_bytes(payload))

    def test_verify_is_case_insensitive(self):
        digest = hash_text("hello", "SHA-256")
        self.assertTrue(verify(digest.upper(), digest))
        self.assertTrue(verify("  " + digest + "\n", digest))
        self.assertFalse(verify("deadbeef", digest))

    def test_every_algorithm_produces_a_digest(self):
        for name in hashing.algorithms():
            with self.subTest(algorithm=name):
                digest = hash_bytes(b"sample", name)
                self.assertTrue(digest)
                self.assertTrue(all(c in "0123456789abcdef" for c in digest))


class PasswordStorageTests(unittest.TestCase):
    """Passwords are stored as slow salted digests, never in the clear."""

    def test_password_round_trip(self):
        record = pbkdf2_password("s3cret!", iterations=1_000)
        self.assertTrue(check_password("s3cret!", record))
        self.assertFalse(check_password("s3cret", record))
        self.assertFalse(check_password("", record))

    def test_salt_makes_records_unique(self):
        first = pbkdf2_password("same", iterations=1_000)
        second = pbkdf2_password("same", iterations=1_000)
        self.assertNotEqual(first, second)

    def test_malformed_record_is_rejected_not_crashed(self):
        self.assertFalse(check_password("x", "not-a-real-record"))
        self.assertFalse(check_password("x", ""))


if __name__ == "__main__":
    unittest.main(verbosity=2)
