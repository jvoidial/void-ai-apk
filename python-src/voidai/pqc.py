"""Optional post-quantum cryptography helpers.

The base VOIDAI SDK has no third-party dependencies. Install the ``pqc`` extra
to enable ML-DSA-65 signatures and ML-KEM-768 key encapsulation through the
vetted ``cryptography`` package:

    python -m pip install "voidai[pqc]"

This module never implements a primitive itself. Package signing for Android
and iOS remains platform-classical; this is application and release-manifest
cryptography.
"""

from __future__ import annotations

import base64
import hashlib
import json
import os
import shutil
import subprocess
import time
from pathlib import Path

DISCLOSURE = (
    "ML-DSA and ML-KEM are applied only where this module is used. Android "
    "APK and iOS IPA signatures remain platform-classical."
)

try:  # pragma: no cover - exercised when the optional extra is installed
    import cryptography
    from cryptography.exceptions import InvalidSignature
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric import mldsa, mlkem
    _CRYPTO_ERROR = None
except Exception as exc:  # pragma: no cover - base install
    cryptography = None
    InvalidSignature = Exception
    serialization = None
    mldsa = None
    mlkem = None
    _CRYPTO_ERROR = exc


class PQCUnavailable(RuntimeError):
    """Raised when the optional post-quantum extra is not installed."""


def _require_crypto():
    if cryptography is None or mldsa is None or mlkem is None:
        raise PQCUnavailable(
            'post-quantum support is not installed; run: pip install "voidai[pqc]"'
        )


def _openssl_version():
    binary = shutil.which("openssl")
    if not binary:
        return None
    try:
        result = subprocess.run(
            [binary, "version"], capture_output=True, text=True, timeout=5, check=False
        )
    except (OSError, subprocess.SubprocessError):
        return None
    return (result.stdout or result.stderr or "").strip() or None


def status():
    """Return an honest capability report. No network calls."""
    available = cryptography is not None and mldsa is not None and mlkem is not None
    algorithms = []
    if available:
        algorithms = [
            name for name in ("ML-DSA-44", "ML-DSA-65", "ML-DSA-87")
            if hasattr(mldsa, name.replace("-", "") + "PrivateKey")
        ]
    kem_algorithms = []
    if available:
        kem_algorithms = [
            name for name in ("ML-KEM-512", "ML-KEM-768", "ML-KEM-1024")
            if hasattr(mlkem, name.replace("-", "") + "PrivateKey")
        ]
    return {
        "available": available,
        "cryptography": getattr(cryptography, "__version__", None),
        "mldsa": algorithms,
        "mlkem": kem_algorithms,
        "openssl": _openssl_version(),
        "transport": "Run scripts/check_tls_pq.py to verify hybrid X25519MLKEM768 TLS.",
        "application_pqc": "ML-DSA-65 signatures and ML-KEM-768 encapsulation when installed.",
        "package_signing": "Android APK and iOS IPA signatures remain platform-classical.",
        "disclosure": DISCLOSURE,
    }


def _algorithm_class(algorithm, kind="dsa"):
    _require_crypto()
    key = str(algorithm or "ML-DSA-65").upper().replace("_", "-")
    if kind == "dsa":
        mapping = {
            "ML-DSA-44": getattr(mldsa, "MLDSA44PrivateKey", None),
            "ML-DSA-65": getattr(mldsa, "MLDSA65PrivateKey", None),
            "ML-DSA-87": getattr(mldsa, "MLDSA87PrivateKey", None),
        }
    else:
        mapping = {
            "ML-KEM-512": getattr(mlkem, "MLKEM512PrivateKey", None),
            "ML-KEM-768": getattr(mlkem, "MLKEM768PrivateKey", None),
            "ML-KEM-1024": getattr(mlkem, "MLKEM1024PrivateKey", None),
        }
    mapping = {name: cls for name, cls in mapping.items() if cls is not None}
    if key not in mapping:
        raise ValueError("unsupported algorithm: %s" % algorithm)
    return key, mapping[key]


def _write_private(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_bytes(data)
    try:
        os.chmod(tmp, 0o600)
    except OSError:
        pass
    tmp.replace(path)
    return path


def _write_public(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return path


def generate_keypair(out_dir=".", algorithm="ML-DSA-65", force=False):
    """Generate an ML-DSA signing keypair and return file paths."""
    key, key_class = _algorithm_class(algorithm, "dsa")
    out = Path(out_dir).expanduser()
    stem = key.lower()
    private_path = out / (stem + "-private.pem")
    public_path = out / (stem + "-public.pem")
    if not force and (private_path.exists() or public_path.exists()):
        raise ValueError("key files already exist; use force=True or another directory")
    private_key = key_class.generate()
    private_bytes = private_key.private_bytes(
        serialization.Encoding.PEM,
        serialization.PrivateFormat.PKCS8,
        serialization.NoEncryption(),
    )
    public_bytes = private_key.public_key().public_bytes(
        serialization.Encoding.PEM,
        serialization.PublicFormat.SubjectPublicKeyInfo,
    )
    _write_private(private_path, private_bytes)
    _write_public(public_path, public_bytes)
    return {
        "algorithm": key,
        "private_key": str(private_path),
        "public_key": str(public_path),
        "public_sha256": hashlib.sha256(public_bytes).hexdigest(),
    }


def generate_kem_keypair(out_dir=".", algorithm="ML-KEM-768", force=False):
    """Generate an ML-KEM keypair for encapsulation."""
    key, key_class = _algorithm_class(algorithm, "kem")
    out = Path(out_dir).expanduser()
    stem = key.lower()
    private_path = out / (stem + "-private.pem")
    public_path = out / (stem + "-public.pem")
    if not force and (private_path.exists() or public_path.exists()):
        raise ValueError("key files already exist; use force=True or another directory")
    private_key = key_class.generate()
    private_bytes = private_key.private_bytes(
        serialization.Encoding.PEM,
        serialization.PrivateFormat.PKCS8,
        serialization.NoEncryption(),
    )
    public_bytes = private_key.public_key().public_bytes(
        serialization.Encoding.PEM,
        serialization.PublicFormat.SubjectPublicKeyInfo,
    )
    _write_private(private_path, private_bytes)
    _write_public(public_path, public_bytes)
    return {
        "algorithm": key,
        "private_key": str(private_path),
        "public_key": str(public_path),
        "public_sha256": hashlib.sha256(public_bytes).hexdigest(),
    }


def _key_name(key, fallback):
    name = key.__class__.__name__.replace("PrivateKey", "").replace("PublicKey", "")
    if name.startswith("MLDSA"):
        return "ML-DSA-" + name[5:]
    if name.startswith("MLKEM"):
        return "ML-KEM-" + name[5:]
    return fallback


def _load_private(path):
    _require_crypto()
    data = Path(path).read_bytes()
    return serialization.load_pem_private_key(data, password=None)


def _load_public(path):
    _require_crypto()
    data = Path(path).read_bytes()
    return serialization.load_pem_public_key(data)


def sign_file(path, key_path, signature_path=None):
    """Sign a file with an ML-DSA private key and write the raw signature."""
    private_key = _load_private(key_path)
    data = Path(path).read_bytes()
    signature = private_key.sign(data)
    target = Path(signature_path) if signature_path else Path(str(path) + ".mldsa65.sig")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(signature)
    return {
        "path": str(target),
        "algorithm": _key_name(private_key, "ML-DSA-65"),
        "signature_sha256": hashlib.sha256(signature).hexdigest(),
        "bytes": len(signature),
    }


def verify_file(path, signature_path, public_key_path):
    """Return True when the ML-DSA signature verifies."""
    public_key = _load_public(public_key_path)
    data = Path(path).read_bytes()
    signature = Path(signature_path).read_bytes()
    try:
        public_key.verify(signature, data)
    except InvalidSignature:
        return False
    return True


def _sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def manifest(paths, root=None, version=""):
    """Build a deterministic release manifest for files or directories."""
    root_path = Path(root).resolve() if root else None
    files = []
    for item in paths:
        path = Path(item)
        candidates = sorted(path.rglob("*")) if path.is_dir() else [path]
        for candidate in candidates:
            if not candidate.is_file():
                continue
            resolved = candidate.resolve()
            if root_path:
                try:
                    name = str(resolved.relative_to(root_path))
                except ValueError:
                    name = resolved.name
            else:
                name = candidate.name
            files.append({
                "name": name.replace(os.sep, "/"),
                "bytes": resolved.stat().st_size,
                "sha256": _sha256(resolved),
            })
    files.sort(key=lambda item: item["name"])
    return {
        "format": "voidai-pq-manifest-v1",
        "version": str(version or ""),
        "created_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "algorithm": "ML-DSA-65",
        "files": files,
        "disclosure": DISCLOSURE,
    }


def write_manifest(data, path):
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return target


def encapsulate(public_key_path):
    """Encapsulate a shared secret with ML-KEM-768."""
    public_key = _load_public(public_key_path)
    shared_secret, ciphertext = public_key.encapsulate()
    return {
        "algorithm": _key_name(public_key, "ML-KEM-768"),
        "ciphertext": base64.b64encode(ciphertext).decode("ascii"),
        "shared_secret": base64.b64encode(shared_secret).decode("ascii"),
        "ciphertext_bytes": len(ciphertext),
        "shared_secret_bytes": len(shared_secret),
    }


def decapsulate(private_key_path, ciphertext_b64):
    """Recover the shared secret from an ML-KEM ciphertext."""
    private_key = _load_private(private_key_path)
    ciphertext = base64.b64decode(str(ciphertext_b64 or ""), validate=True)
    shared_secret = private_key.decapsulate(ciphertext)
    return {
        "algorithm": _key_name(private_key, "ML-KEM-768"),
        "shared_secret": base64.b64encode(shared_secret).decode("ascii"),
        "shared_secret_bytes": len(shared_secret),
    }
