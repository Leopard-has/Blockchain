"""
core/wallet.py - Pengelolaan Wallet ECDSA dan Identity Registry konsorsium MBG.

Private key aktor (SUPPLIER / SPPG) disimpan lokal di folder keys/ dan tidak pernah
dikirim ke node. Mendukung penandatanganan transaksi MBG maupun Smart Contract.
"""
import os
import time

from core.crypto import (
    alamat_dari_public_key,
    buat_keypair,
    buat_keypair_dari_seed,
    sign_transaksi,
)
from core.smart_contract import CONTRACT_NAME, alamat_contract

VALIDATOR_NODES = ("NODE-BGN", "NODE-AUDITOR", "NODE-DAERAH")
VALID_ROLES = ("SUPPLIER", "SPPG", "VALIDATOR")


def daftar_validator_default():
    """Hasilkan keypair deterministik untuk 3 node konsorsium MBG (simulasi perkuliahan)."""
    hasil = {}
    for nama in VALIDATOR_NODES:
        priv, pub = buat_keypair_dari_seed(f"MBG-CONSORSIUM-VALIDATOR::{nama}")
        hasil[nama] = {
            "node_id": nama,
            "role": "VALIDATOR",
            "private_key": priv,
            "public_key": pub,
            "address": alamat_dari_public_key(pub),
        }
    return hasil


class Wallet:
    """Identitas kriptografi (ECDSA SECP256k1) milik satu aktor MBG."""

    def __init__(self, nama, role="SUPPLIER", folder="keys", simpan_file=True):
        if role not in VALID_ROLES:
            raise ValueError(f"role tidak dikenal: {role}")
        self.nama = nama
        self.role = role
        self.path = os.path.join(folder, f"{nama}.key") if simpan_file else None

        if simpan_file:
            os.makedirs(folder, exist_ok=True)
            if os.path.exists(self.path):
                with open(self.path, "r", encoding="utf-8") as f:
                    baris = [b.strip() for b in f.read().splitlines() if b.strip()]
                self.private_key, self.public_key = baris[0], baris[1]
            else:
                self.private_key, self.public_key = buat_keypair()
                with open(self.path, "w", encoding="utf-8") as f:
                    f.write(f"{self.private_key}\n{self.public_key}\n")
                try:
                    os.chmod(self.path, 0o600)
                except OSError:
                    pass
        else:
            self.private_key, self.public_key = buat_keypair()

        self.address = alamat_dari_public_key(self.public_key)

    def info_publik(self):
        """Kembalikan data identitas publik (aman untuk didaftarkan ke node)."""
        return {
            "name": self.nama,
            "role": self.role,
            "address": self.address,
            "public_key": self.public_key,
        }

    def buat_transaksi(
        self,
        tx_id,
        tx_type,
        batch_id,
        sppg_id,
        item_name,
        quantity,
        unit,
        unit_price,
        doc_hash,
        prev_tx_id=None,
    ):
        """Bentuk transaksi MBG (SHIPPED/RECEIVED) lalu tandatangani dengan private key."""
        tx = {
            "tx_id": tx_id,
            "tx_type": tx_type,
            "prev_tx_id": prev_tx_id,
            "batch_id": batch_id,
            "sender_address": self.address,
            "sender_role": self.role,
            "sppg_id": sppg_id,
            "item_name": item_name,
            "quantity": float(quantity),
            "unit": unit,
            "unit_price": float(unit_price),
            "doc_hash": doc_hash,
            "status_flag": "NORMAL",
            "timestamp": round(time.time(), 3),
            "public_key": self.public_key,
        }
        tx["signature"] = sign_transaksi(self.private_key, tx)
        return tx

    def buat_tx_deploy_contract(self, tx_id, contract_name=CONTRACT_NAME):
        """Bentuk & tandatangani transaksi CONTRACT_DEPLOY untuk mendeploy smart contract."""
        addr = alamat_contract(contract_name, self.address, tx_id)
        tx = {
            "tx_id": tx_id,
            "tx_type": "CONTRACT_DEPLOY",
            "contract_name": contract_name,
            "contract_address": addr,
            "sender_address": self.address,
            "sender_role": self.role,
            "status_flag": "CONTRACT_DEPLOY",
            "timestamp": round(time.time(), 3),
            "public_key": self.public_key,
        }
        tx["signature"] = sign_transaksi(self.private_key, tx)
        return tx

    def buat_tx_call_contract(self, tx_id, contract_address, function_name, args):
        """Bentuk & tandatangani transaksi CONTRACT_CALL untuk memanggil fungsi contract."""
        tx = {
            "tx_id": tx_id,
            "tx_type": "CONTRACT_CALL",
            "contract_address": contract_address,
            "function": function_name,
            "args": dict(args),
            "sender_address": self.address,
            "sender_role": self.role,
            "status_flag": "NORMAL",
            "timestamp": round(time.time(), 3),
            "public_key": self.public_key,
        }
        tx["signature"] = sign_transaksi(self.private_key, tx)
        return tx


class IdentityRegistry:
    """Registri identitas aktor MBG (SUPPLIER, SPPG, VALIDATOR) pada setiap node."""

    def __init__(self):
        self.identities = {}
        self.validators = daftar_validator_default()
        for nid, info in self.validators.items():
            self.identities[info["address"]] = {
                "name": nid,
                "role": "VALIDATOR",
                "address": info["address"],
                "public_key": info["public_key"],
            }

    @property
    def validator_whitelist(self):
        return {nid: info["public_key"] for nid, info in self.validators.items()}

    def register(self, address, public_key, role, name=""):
        """Daftarkan identitas baru ke registri konsorsium."""
        if role not in VALID_ROLES:
            return False, f"role '{role}' tidak dikenal (pilih: {', '.join(VALID_ROLES)})"
        if alamat_dari_public_key(public_key) != address:
            return False, "address tidak cocok dengan public_key"
        self.identities[address] = {
            "name": name or address,
            "role": role,
            "address": address,
            "public_key": public_key,
        }
        return True, f"identitas {name or address} ({role}) terdaftar"

    def get(self, address):
        return self.identities.get(address)

    def list_all(self):
        return list(self.identities.values())
