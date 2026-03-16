"""
DFMiner — PGP Key Management & Encryption Service
Uses pgpy (pure Python OpenPGP, RFC 4880) for key operations and file encryption.
Private keys are NEVER stored on the server.
"""
import io
import logging
from datetime import datetime, timezone

import pgpy
from pgpy.constants import (
    PubKeyAlgorithm,
    KeyFlags,
    HashAlgorithm,
    SymmetricKeyAlgorithm,
    CompressionAlgorithm,
    EllipticCurveOID,
)
from fastapi import HTTPException
from sqlalchemy.orm import Session

from src.models.pgp_key import DFMinerPGPKey
from src.schemas.pgp import (
    PGPKeyUpload,
    PGPKeyGenerate,
    PGPKeyResponse,
    PGPKeyGenerateResponse,
    PGPKeyListResponse,
)

logger = logging.getLogger(__name__)


class PGPKeyService:
    """Manages per-user PGP public keys (CRUD + validation)."""

    def __init__(self, db: Session):
        self.db = db

    def upload_key(self, data: PGPKeyUpload, user_id: str) -> PGPKeyResponse:
        """Parse and store an ASCII-armored PGP public key."""
        try:
            key, _ = pgpy.PGPKey.from_blob(data.public_key_armor)
        except Exception as e:
            raise HTTPException(status_code=400, detail=f"Invalid PGP key: {e}")

        if key.is_private:
            raise HTTPException(
                status_code=400,
                detail="Private key detected. Only upload PUBLIC keys — "
                       "private keys should never leave your machine.",
            )

        if key.is_expired:
            raise HTTPException(status_code=400, detail="This key has expired.")

        # Check encryption capability
        can_encrypt = False
        for uid_key, flags_set in key.key_flags.items():
            if KeyFlags.EncryptCommunications in flags_set or KeyFlags.EncryptStorage in flags_set:
                can_encrypt = True
                break
        if not can_encrypt:
            raise HTTPException(
                status_code=400,
                detail="This key does not have encryption capability. "
                       "Upload a key with EncryptCommunications or EncryptStorage flags.",
            )

        fingerprint = str(key.fingerprint).replace(" ", "")

        # Check duplicate
        existing = self.db.query(DFMinerPGPKey).filter(
            DFMinerPGPKey.fingerprint == fingerprint
        ).first()
        if existing:
            raise HTTPException(
                status_code=409,
                detail=f"A key with fingerprint {fingerprint[-8:]} already exists.",
            )

        # Extract UID info
        uid_name = None
        uid_email = None
        if key.userids:
            uid = key.userids[0]
            uid_name = uid.name or None
            uid_email = uid.email or None

        # Determine algorithm/key_size
        algo = key.key_algorithm.name if key.key_algorithm else "Unknown"
        key_size = key.key_size or 0

        # Expiration
        expires_at = None
        if key.expires_at is not None:
            expires_at = key.expires_at

        # Handle default flag
        if data.is_default:
            self._clear_default(user_id)

        entry = DFMinerPGPKey(
            user_id=user_id,
            key_label=data.key_label,
            fingerprint=fingerprint,
            key_id=fingerprint[-16:],
            algorithm=algo,
            key_size=key_size,
            public_key_armor=str(key),
            uid_name=uid_name,
            uid_email=uid_email,
            expires_at=expires_at,
            is_default=data.is_default,
        )
        self.db.add(entry)
        self.db.flush()

        return PGPKeyResponse.model_validate(entry)

    def generate_key_pair(self, data: PGPKeyGenerate, user_id: str) -> PGPKeyGenerateResponse:
        """Generate an RSA or ECDSA key pair. Returns private key ONCE (never stored)."""
        if data.algorithm == "RSA":
            key = pgpy.PGPKey.new(PubKeyAlgorithm.RSAEncryptOrSign, data.key_size)
        else:
            # ECDSA — use NIST P-256 for signing, add encryption subkey
            key = pgpy.PGPKey.new(PubKeyAlgorithm.ECDSA, EllipticCurveOID.NIST_P256)

        uid = pgpy.PGPUID.new(data.name, email=data.email)
        usage_flags = {
            KeyFlags.EncryptCommunications,
            KeyFlags.EncryptStorage,
        }
        if data.algorithm == "RSA":
            usage_flags.add(KeyFlags.Sign)

        key.add_uid(uid, usage=usage_flags, hashes=[
            HashAlgorithm.SHA256, HashAlgorithm.SHA512,
        ], ciphers=[
            SymmetricKeyAlgorithm.AES256, SymmetricKeyAlgorithm.AES192,
        ], compression=[
            CompressionAlgorithm.ZLIB, CompressionAlgorithm.ZIP,
        ])

        # For ECDSA, add an encryption subkey (ECDH)
        if data.algorithm != "RSA":
            subkey = pgpy.PGPKey.new(PubKeyAlgorithm.ECDH, EllipticCurveOID.NIST_P256)
            key.add_subkey(subkey, usage={
                KeyFlags.EncryptCommunications,
                KeyFlags.EncryptStorage,
            })

        # Protect with passphrase if provided
        if data.passphrase:
            key.protect(data.passphrase, SymmetricKeyAlgorithm.AES256, HashAlgorithm.SHA256)

        private_key_armor = str(key)
        public_key_armor = str(key.pubkey)
        fingerprint = str(key.fingerprint).replace(" ", "")
        algo = key.key_algorithm.name if key.key_algorithm else data.algorithm
        key_size_val = key.key_size or data.key_size

        # Check duplicate fingerprint
        existing = self.db.query(DFMinerPGPKey).filter(
            DFMinerPGPKey.fingerprint == fingerprint
        ).first()
        if existing:
            raise HTTPException(status_code=409, detail="Key with this fingerprint already exists.")

        if data.is_default:
            self._clear_default(user_id)

        entry = DFMinerPGPKey(
            user_id=user_id,
            key_label=data.key_label,
            fingerprint=fingerprint,
            key_id=fingerprint[-16:],
            algorithm=algo,
            key_size=key_size_val,
            public_key_armor=public_key_armor,
            uid_name=data.name,
            uid_email=data.email,
            expires_at=None,
            is_default=data.is_default,
        )
        self.db.add(entry)
        self.db.flush()

        resp = PGPKeyGenerateResponse.model_validate(entry)
        resp.private_key_armor = private_key_armor
        return resp

    def list_keys(self, user_id: str) -> PGPKeyListResponse:
        keys = (
            self.db.query(DFMinerPGPKey)
            .filter(DFMinerPGPKey.user_id == user_id, DFMinerPGPKey.is_active == True)
            .order_by(DFMinerPGPKey.is_default.desc(), DFMinerPGPKey.created_at.desc())
            .all()
        )
        return PGPKeyListResponse(
            keys=[PGPKeyResponse.model_validate(k) for k in keys],
            total=len(keys),
        )

    def get_key(self, key_id: str, user_id: str) -> PGPKeyResponse:
        key = self.db.query(DFMinerPGPKey).filter(
            DFMinerPGPKey.id == key_id,
            DFMinerPGPKey.user_id == user_id,
        ).first()
        if not key:
            raise HTTPException(status_code=404, detail="PGP key not found")
        return PGPKeyResponse.model_validate(key)

    def delete_key(self, key_id: str, user_id: str) -> None:
        key = self.db.query(DFMinerPGPKey).filter(
            DFMinerPGPKey.id == key_id,
            DFMinerPGPKey.user_id == user_id,
        ).first()
        if not key:
            raise HTTPException(status_code=404, detail="PGP key not found")
        self.db.delete(key)
        self.db.flush()

    def set_default(self, key_id: str, user_id: str) -> PGPKeyResponse:
        key = self.db.query(DFMinerPGPKey).filter(
            DFMinerPGPKey.id == key_id,
            DFMinerPGPKey.user_id == user_id,
        ).first()
        if not key:
            raise HTTPException(status_code=404, detail="PGP key not found")

        self._clear_default(user_id)
        key.is_default = True
        self.db.flush()
        return PGPKeyResponse.model_validate(key)

    def get_default_key(self, user_id: str) -> DFMinerPGPKey | None:
        return self.db.query(DFMinerPGPKey).filter(
            DFMinerPGPKey.user_id == user_id,
            DFMinerPGPKey.is_default == True,
            DFMinerPGPKey.is_active == True,
        ).first()

    def _clear_default(self, user_id: str) -> None:
        self.db.query(DFMinerPGPKey).filter(
            DFMinerPGPKey.user_id == user_id,
            DFMinerPGPKey.is_default == True,
        ).update({"is_default": False})


class PGPEncryptionService:
    """Stateless PGP encryption utility for data export files."""

    @staticmethod
    def encrypt_bytes(data: bytes, public_key_armor: str, filename: str = "export.dat") -> bytes:
        """Encrypt raw bytes with a PGP public key. Returns ASCII-armored ciphertext."""
        try:
            pub_key, _ = pgpy.PGPKey.from_blob(public_key_armor)
        except Exception as e:
            raise HTTPException(status_code=400, detail=f"Invalid public key: {e}")

        if pub_key.is_expired:
            raise HTTPException(status_code=400, detail="PGP key has expired — cannot encrypt.")

        message = pgpy.PGPMessage.new(data, file=True, filename=filename)
        encrypted = pub_key.encrypt(message)
        return str(encrypted).encode("utf-8")

    @staticmethod
    def encrypt_stream(
        stream: io.BytesIO, public_key_armor: str, filename: str = "export.dat",
    ) -> io.BytesIO:
        """Encrypt a BytesIO stream. Returns a new BytesIO with encrypted content."""
        raw = stream.getvalue()
        encrypted_bytes = PGPEncryptionService.encrypt_bytes(raw, public_key_armor, filename)
        return io.BytesIO(encrypted_bytes)
