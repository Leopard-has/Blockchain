"""
core/block.py - Struktur Block, Genesis Block, hashing header, dan authority signature.

Setiap blok menyimpan:
  index, timestamp, transactions, metadata (validator_node, validator_public_key,
  authority_signature, difficulty, mining_time_sec), previous_hash, nonce, hash.
"""
import hashlib

from core.crypto import canonical, sign_data, verify_signature

GENESIS_TIMESTAMP = 1758500000.0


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
        return False, f"validator '{node_id}' tidak terdaftar di whitelist konsorsium"
    if pub_key != validator_whitelist[node_id]:
        return False, f"public key validator '{node_id}' tidak cocok dengan whitelist"
    if not verify_signature(pub_key, core_metadata_blok(blok), sig):
        return False, f"authority_signature validator '{node_id}' tidak valid"
    return True, "authority validator valid"
