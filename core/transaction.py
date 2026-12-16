"""
core/transaction.py - Struktur & validasi kriptografi transaksi MBG (CP2 + CP3 Smart Contract).

Mendukung:
  - SHIPPED / RECEIVED (Model Append-Only dua tahap CP2)
  - CONTRACT_DEPLOY / CONTRACT_CALL (Smart Contract Mock-Up CP3 / Praktikum 3 & Final Project)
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

TX_TYPES = ("SHIPPED", "RECEIVED", "CONTRACT_DEPLOY", "CONTRACT_CALL")
FIELD_WAJIB_MBG = (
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
FIELD_WAJIB_DEPLOY = (
    "tx_id",
    "tx_type",
    "contract_name",
    "contract_address",
    "sender_address",
    "sender_role",
    "timestamp",
    "public_key",
    "signature",
)
FIELD_WAJIB_CALL = (
    "tx_id",
    "tx_type",
    "contract_address",
    "function",
    "args",
    "sender_address",
    "sender_role",
    "timestamp",
    "public_key",
    "signature",
)


def validasi_struktur_transaksi(tx):
    """Periksa kelengkapan field wajib dan tipe transaksi -> (ok, alasan)."""
    if not isinstance(tx, dict):
        return False, "transaksi harus berupa objek JSON"
    tx_type = tx.get("tx_type")
    if tx_type not in TX_TYPES:
        return False, f"tx_type tidak dikenal: {tx_type}"

    if tx_type == "CONTRACT_DEPLOY":
        kurang = [k for k in FIELD_WAJIB_DEPLOY if k not in tx]
        if kurang:
            return False, f"field CONTRACT_DEPLOY tidak lengkap: {', '.join(kurang)}"
        return True, "struktur CONTRACT_DEPLOY valid"

    if tx_type == "CONTRACT_CALL":
        kurang = [k for k in FIELD_WAJIB_CALL if k not in tx]
        if kurang:
            return False, f"field CONTRACT_CALL tidak lengkap: {', '.join(kurang)}"
        if not isinstance(tx["args"], dict):
            return False, "field 'args' pada CONTRACT_CALL harus berupa objek JSON"
        return True, "struktur CONTRACT_CALL valid"

    # Transaksi standar MBG (SHIPPED / RECEIVED)
    kurang = [k for k in FIELD_WAJIB_MBG if k not in tx]
    if kurang:
        return False, f"field transaksi tidak lengkap: {', '.join(kurang)}"
    if tx_type == "RECEIVED" and not tx.get("prev_tx_id"):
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
