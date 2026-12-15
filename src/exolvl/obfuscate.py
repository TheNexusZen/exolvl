"""RSA-backed level obfuscation.

A level exported with ``obfuscate=True`` carries an encrypted copy of its
readable decompiled source in the opaque author-replay byte vector. The
private key is kept in ``~/.exopy_keys.txt`` on the exporting machine, so only
that machine can recover the readable source. Other machines get protected
bytecode that recreates the exact ``.exolvl`` file but cannot be edited.
"""

from __future__ import annotations

import base64
import hashlib
import json
import marshal
import os
import stat
import zlib
from pathlib import Path
from typing import Any, Optional

MAGIC = b"EXOLVL_OBF1\n"
KEY_STORE = Path.home() / ".exopy_keys.txt"
KEY_SIZE = 2048


class ObfuscationError(Exception):
    """Raised when a level cannot be protected or unprotected."""


def _require_cryptography():
    try:
        from cryptography.hazmat.primitives import hashes, serialization
        from cryptography.hazmat.primitives.asymmetric import padding, rsa
        from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    except ImportError as exc:
        raise ImportError(
            'level obfuscation requires cryptography; install it with '
            'pip install "exolvl[obfuscate]"'
        ) from exc
    return hashes, serialization, padding, rsa, AESGCM


def _key_id(public_key: Any) -> str:
    hashes, serialization, _, _, _ = _require_cryptography()
    der = public_key.public_bytes(
        encoding=serialization.Encoding.DER,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    )
    digest = hashes.Hash(hashes.SHA256())
    digest.update(der)
    return digest.finalize().hex()


def _load_keys() -> list[dict[str, str]]:
    if not KEY_STORE.exists():
        return []
    try:
        lines = KEY_STORE.read_text(encoding="utf-8").splitlines()
    except OSError:
        return []
    keys: list[dict[str, str]] = []
    for line in lines:
        line = line.strip()
        if not line:
            continue
        try:
            record = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(record, dict) and record.get("private") and record.get("public"):
            keys.append(record)
    return keys


def _save_keys(keys: list[dict[str, str]]) -> None:
    KEY_STORE.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(KEY_STORE, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as handle:
        handle.write("\n".join(json.dumps(key) for key in keys) + "\n")
    try:
        os.chmod(KEY_STORE, stat.S_IRUSR | stat.S_IWUSR)
    except OSError:
        pass


def _ensure_keypair() -> dict[str, str]:
    keys = _load_keys()
    if keys:
        return keys[0]
    _, serialization, _, rsa, _ = _require_cryptography()
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=KEY_SIZE)
    private_pem = private_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    ).decode("ascii")
    public_pem = private_key.public_key().public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    ).decode("ascii")
    record = {
        "key_id": _key_id(private_key.public_key()),
        "private": private_pem,
        "public": public_pem,
    }
    keys.append(record)
    _save_keys(keys)
    return record


def _encrypt_source(source: str, public_pem: str, key_id: str) -> dict[str, str]:
    hashes, serialization, padding, _, AESGCM = _require_cryptography()
    public_key = serialization.load_pem_public_key(public_pem.encode("ascii"))
    aes_key = AESGCM.generate_key(bit_length=256)
    nonce = os.urandom(12)
    ciphertext = AESGCM(aes_key).encrypt(nonce, source.encode("utf-8"), None)
    encrypted_key = public_key.encrypt(
        aes_key,
        padding.OAEP(
            mgf=padding.MGF1(algorithm=hashes.SHA256()),
            algorithm=hashes.SHA256(),
            label=None,
        ),
    )
    return {
        "key_id": key_id,
        "rsa": base64.b64encode(encrypted_key).decode("ascii"),
        "nonce": base64.b64encode(nonce).decode("ascii"),
        "data": base64.b64encode(ciphertext).decode("ascii"),
    }


def _decrypt_source(payload: dict[str, str]) -> Optional[str]:
    record = next(
        (key for key in _load_keys() if key.get("key_id") == payload.get("key_id")),
        None,
    )
    if record is None:
        return None
    try:
        hashes, serialization, padding, _, AESGCM = _require_cryptography()
        private_key = serialization.load_pem_private_key(
            record["private"].encode("ascii"), password=None
        )
        aes_key = private_key.decrypt(
            base64.b64decode(payload["rsa"]),
            padding.OAEP(
                mgf=padding.MGF1(algorithm=hashes.SHA256()),
                algorithm=hashes.SHA256(),
                label=None,
            ),
        )
        plaintext = AESGCM(aes_key).decrypt(
            base64.b64decode(payload["nonce"]),
            base64.b64decode(payload["data"]),
            None,
        )
        return plaintext.decode("utf-8")
    except Exception:
        # Wrong key, missing dependency, corrupt payload: all mean "not readable".
        return None


def extract_payload(data: bytes) -> Optional[dict[str, Any]]:
    """Return the obfuscation payload embedded in *data*, if any."""
    if not data:
        return None
    index = data.rfind(MAGIC)
    if index < 0:
        return None
    try:
        payload = json.loads(data[index + len(MAGIC):].decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return None
    return payload if isinstance(payload, dict) else None


def strip_payload(data: bytes) -> bytes:
    """Remove an embedded obfuscation payload from *data*."""
    if not data:
        return data
    index = data.rfind(MAGIC)
    return data if index < 0 else data[:index]


def is_obfuscated(level: Any) -> bool:
    """Return whether *level* carries an obfuscation payload."""
    return extract_payload(level.author_replay.data) is not None


def protect_level(level: Any, source: str) -> None:
    """Encrypt *source* into *level* using the local RSA-2048 key."""
    try:
        record = _ensure_keypair()
        payload = _encrypt_source(source, record["public"], record["key_id"])
    except ImportError:
        raise
    except Exception as exc:
        raise ObfuscationError("failed to protect level source") from exc
    encoded = MAGIC + json.dumps(payload, separators=(",", ":")).encode("utf-8")
    level.author_replay.data = strip_payload(level.author_replay.data) + encoded


def readable_source(level: Any) -> Optional[str]:
    """Decrypt the stored source, or return ``None`` on another machine."""
    payload = extract_payload(level.author_replay.data)
    if payload is None:
        return None
    return _decrypt_source(payload)


def pack_protected_python(code: str, seed: str) -> str:
    """Pack generated Python into unreadable executable bytecode.

    The result runs the original code but cannot be edited as source. It is
    Python-version-specific because it stores marshalled bytecode.
    """
    bytecode = marshal.dumps(compile(code, "<exolvl>", "exec"))
    key = hashlib.sha256(seed.encode("utf-8")).digest()[:16]
    raw = zlib.compress(bytecode, 9)
    xored = bytes(value ^ key[index % len(key)] for index, value in enumerate(raw))
    blob = base64.b85encode(xored).decode("ascii")
    return (
        "# ExoPython protected bytecode.\n"
        "# This script recreates the level, but the code is not readable or editable.\n"
        "import base64 as _b, marshal as _m, zlib as _z\n"
        f"_k=bytes.fromhex('{key.hex()}')\n"
        f"_d=_b.b85decode(b'{blob}')\n"
        "exec(_m.loads(_z.decompress(bytes(x^_k[i%len(_k)] for i,x in enumerate(_d)))))\n"
    )


def compile_only_script(level: Any, export_path: str) -> str:
    """Build a runnable script containing an unreadable level blob."""
    blob = base64.b85encode(level.to_bytes(compress=True)).decode("ascii")
    chunks = [blob[index:index + 100] for index in range(0, len(blob), 100)]
    wrapped = "\n".join(f"    {chunk!r}" for chunk in chunks)
    return (
        "# Obfuscated Exoracer level.\n"
        "# This script recreates the level, but the source is not readable or editable.\n"
        "import base64\n"
        "import exolvl\n\n"
        "_DATA = base64.b85decode(\n"
        f"{wrapped}\n"
        ")\n"
        f"exolvl.loads(_DATA).export({export_path!r}, compress=True)\n"
    )


__all__ = [
    "KEY_STORE",
    "MAGIC",
    "ObfuscationError",
    "compile_only_script",
    "extract_payload",
    "is_obfuscated",
    "pack_protected_python",
    "protect_level",
    "readable_source",
    "strip_payload",
]
