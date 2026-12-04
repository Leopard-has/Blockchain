"""
core/transaction.py - Struktur & validasi kriptografi transaksi dua tahap MBG.

Model Append-Only:
  - SHIPPED  : dikirim & ditandatangani oleh SUPPLIER
  - RECEIVED : dikirim & ditandatangani oleh SPPG dengan menautkan prev_tx_id
"""
import copy
import time

from core.crypto import (
    canonical,
    payload_transaksi,
    sha256_obj,
    sign_transaksi,
    verifikasi_signature_transaksi,
)

TX_TYPES = ("SHIPPED", "RECEIVED")
FIELD_WAJIB = (
    "tx_id",
    "tx_type",
    "batch_id",
    "sender_address",
    "sender_role",
    "sppg_id",
    "item_name",
    "quantity",
    "unit",
    "unit_price",
    "doc_hash",
    "timestamp",
    "public_key",
    "signature",
)


def validasi_struktur_transaksi(tx):
    """Periksa kelengkapan field wajib dan tipe transaksi -> (ok, alasan)."""
    if not isinstance(tx, dict):
        return False, "transaksi harus berupa objek JSON"
    kurang = [k for k in FIELD_WAJIB if k not in tx]
    if kurang:
        return False, f"field transaksi tidak lengkap: {', '.join(kurang)}"
    if tx["tx_type"] not in TX_TYPES:
        return False, f"tx_type tidak dikenal: {tx['tx_type']}"
    if tx["tx_type"] == "RECEIVED" and not tx.get("prev_tx_id"):
        return False, "transaksi RECEIVED wajib mengisi prev_tx_id"
    try:
        if float(tx["quantity"]) <= 0 or float(tx["unit_price"]) < 0:
            return False, "quantity harus > 0 dan unit_price tidak boleh negatif"
    except (TypeError, ValueError):
        return False, "quantity dan unit_price harus berupa angka"
    return True, "struktur valid"


class Transaction:
    """Wrapper ringan untuk transaksi MBG (selalu dapat dikonversi ke dict polos)."""

    def __init__(self, data):
        self.data = copy.deepcopy(data)
        self.data.setdefault("prev_tx_id", None)
        self.data.setdefault("status_flag", "NORMAL")
        self.data.setdefault("timestamp", round(time.time(), 3))

    def to_dict(self):
        return copy.deepcopy(self.data)

    @classmethod
    def from_dict(cls, data):
        return cls(data)

    def canonical_bytes(self):
        return canonical(payload_transaksi(self.data))

    def compute_hash(self):
        return sha256_obj(payload_transaksi(self.data))

    def sign(self, private_hex):
        self.data["signature"] = sign_transaksi(private_hex, self.data)
        return self.data["signature"]

    def verify_signature(self):
        return verifikasi_signature_transaksi(self.data)
