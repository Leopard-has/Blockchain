"""
core/block.py - Struktur Block, Genesis Block, hashing header, PoW & authority check.

Mendukung fungsi langsung (kompatibel CP1) maupun wrapper kelas `Block` (CP2).
"""
import copy
import hashlib

from core.crypto import canonical, sign_data, verify_signature

GENESIS_TIMESTAMP = 1758500000.0
FIELD_BLOK_WAJIB = ("index", "timestamp", "transactions", "metadata", "previous_hash", "nonce", "hash")


def core_metadata_blok(blok):
    """Data inti blok yang ditandatangani validator sebagai authority_signature."""
    meta = blok.get("metadata", {})
    return canonical(
        {
            "index": blok["index"],
            "timestamp": blok["timestamp"],
            "transactions": blok["transactions"],
            "previous_hash": blok["previous_hash"],
            "validator_node": meta.get("validator_node", ""),
            "validator_public_key": meta.get("validator_public_key", ""),
            "difficulty": meta.get("difficulty", 0),
        }
    )


def header_block(blok):
    """Header blok kanonik untuk perhitungan SHA-256 PoW (tanpa mining_time_sec)."""
    meta = blok.get("metadata", {})
    meta_tetap = {
        "validator_node": meta.get("validator_node", ""),
        "validator_public_key": meta.get("validator_public_key", ""),
        "authority_signature": meta.get("authority_signature", ""),
        "difficulty": meta.get("difficulty", 0),
    }
    return canonical(
        {
            "index": blok["index"],
            "timestamp": blok["timestamp"],
            "transactions": blok["transactions"],
            "metadata": meta_tetap,
            "previous_hash": blok["previous_hash"],
        }
    )


def hitung_hash(blok, nonce=None):
    """Hitung SHA-256(header_block + ':' + nonce)."""
    n = blok["nonce"] if nonce is None else nonce
    return hashlib.sha256(header_block(blok) + b":" + str(n).encode("utf-8")).hexdigest()


def buat_genesis():
    """Buat Genesis Block deterministik (identik di semua node konsorsium)."""
    blok = {
        "index": 0,
        "timestamp": GENESIS_TIMESTAMP,
        "transactions": [],
        "metadata": {
            "validator_node": "GENESIS",
            "validator_public_key": "",
            "authority_signature": "",
            "difficulty": 0,
            "mining_time_sec": 0.0,
        },
        "previous_hash": "0" * 64,
        "nonce": 0,
    }
    blok["hash"] = hitung_hash(blok)
    return blok


def tandatangani_blok(kandidat, validator_private_hex):
    """Isi metadata['authority_signature'] menggunakan private key validator."""
    sig = sign_data(validator_private_hex, core_metadata_blok(kandidat))
    kandidat["metadata"]["authority_signature"] = sig
    return kandidat


def verifikasi_authority_blok(blok, validator_whitelist):
    """Pastikan blok dibuat dan ditandatangani oleh node validator terdaftar."""
    meta = blok.get("metadata", {})
    node_id = meta.get("validator_node")
    pub_key = meta.get("validator_public_key", "")
    sig = meta.get("authority_signature", "")

    if node_id not in validator_whitelist:
        return False, f"INVALID AUTHORITY: validator '{node_id}' tidak terdaftar di whitelist"
    if pub_key != validator_whitelist[node_id]:
        return False, f"INVALID AUTHORITY: public key validator '{node_id}' tidak cocok"
    if not verify_signature(pub_key, core_metadata_blok(blok), sig):
        return False, f"INVALID AUTHORITY: authority_signature '{node_id}' tidak valid"
    return True, "authority validator valid"


def verifikasi_pow_blok(blok, min_difficulty=1):
    """Pastikan hash blok cocok dengan isinya dan memenuhi target difficulty PoW."""
    if not isinstance(blok, dict) or any(k not in blok for k in FIELD_BLOK_WAJIB):
        return False, "struktur blok tidak lengkap"
    dihitung = hitung_hash(blok)
    if dihitung != blok["hash"]:
        return False, "hash blok tidak cocok dengan isi blok"
    diff = int(blok.get("metadata", {}).get("difficulty", 0))
    if diff < min_difficulty:
        return False, f"INVALID POW: difficulty blok ({diff}) di bawah syarat minimum ({min_difficulty})"
    prefix = "0" * diff
    if not blok["hash"].startswith(prefix):
        return False, f"INVALID POW: hash '{blok['hash'][:16]}...' tidak diawali '{prefix}'"
    return True, "proof of work valid"


class Block:
    """Wrapper ringan untuk objek blok MBG."""

    def __init__(self, data):
        self.data = copy.deepcopy(data)

    def to_dict(self):
        return copy.deepcopy(self.data)

    def compute_hash(self, nonce=None):
        return hitung_hash(self.data, nonce=nonce)

    def has_valid_pow(self, min_difficulty=1):
        return verifikasi_pow_blok(self.data, min_difficulty=min_difficulty)

    def has_valid_authority(self, validator_whitelist):
        return verifikasi_authority_blok(self.data, validator_whitelist)
