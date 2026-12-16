"""
core/smart_contract.py - Smart Contract Mock-Up domain Program MBG (Praktikum 3 & Final Project).

Dibangun 100% from scratch dengan Python (tanpa Solidity, EVM, atau gas fee).
Aturan bisnis domain MBG ditegakkan langsung di dalam contract, bukan di controller web:
  - Fungsi pengubah state : create_pengadaan, update_pengadaan, delete_pengadaan (soft delete)
  - Fungsi pembaca state  : get_pengadaan, list_pengadaan, get_summary
  - State dapat dibangun ulang 100% secara deterministik dari rantai blok (replay_from_chain).
"""
import copy

from core.crypto import sha256_str
from core.domain_rules import muat_het

CONTRACT_NAME = "MBGProcurementContract"
MAX_CONTRACT_MARKUP_PERCENT = 50.0  # > +50% dari HET DITOLAK keras oleh contract


def alamat_contract(contract_name, owner_address, tx_id):
    """Bentuk alamat contract deterministik: SC-MBG-<12 hex>."""
    digest = sha256_str(f"{contract_name}:{owner_address}:{tx_id}")[:12].upper()
    return f"SC-MBG-{digest}"


class MBGProcurementContract:
    """Smart contract pengelolaan data pengadaan bahan pangan Program MBG."""

    def __init__(self, address, owner_address, het_table=None, deploy_block=0, deploy_tx_id=""):
        self.address = address
        self.name = CONTRACT_NAME
        self.owner_address = owner_address
        self.deploy_block = deploy_block
        self.deploy_tx_id = deploy_tx_id
        self.het_table = het_table if het_table is not None else muat_het()
        self.records = {}
        self.history = {}

    def _cek_harga_contract(self, item_name, unit_price):
        """Evaluasi harga terhadap HET: tolak jika > +50% HET, beri flag jika > +15% HET."""
        info = self.het_table.get(item_name)
        if not info:
            daftar = ", ".join(sorted(self.het_table.keys()))
            return False, f"CONTRACT REJECT: komoditas '{item_name}' tidak terdaftar di HET MBG ({daftar})", None

        het = float(info["het_price"])
        toleransi_warn = float(info.get("max_tolerance_percent", 15))
        batas_warn = round(het * (1.0 + toleransi_warn / 100.0), 2)
        batas_tolak = round(het * (1.0 + MAX_CONTRACT_MARKUP_PERCENT / 100.0), 2)

        if unit_price <= 0:
            return False, "CONTRACT REJECT: unit_price harus lebih dari 0", None
        if unit_price > batas_tolak:
            return (
                False,
                f"CONTRACT REJECT: harga Rp{unit_price:,.0f} melebihi batas maksimal kontrak "
                f"(+50% HET = Rp{batas_tolak:,.0f}, HET Rp{het:,.0f})",
                None,
            )
        flag = "ANOMALY_PRICE" if unit_price > batas_warn else "NORMAL"
        return True, info.get("unit", "kg"), flag

    # ---- FUNGSI PENGUBAH STATE #1: CREATE --------------------------------
    def create_pengadaan(self, args, meta):
        """Catat pengadaan bahan pangan baru dengan validasi aturan bisnis MBG."""
        batch_id = str(args.get("batch_id", "")).strip()
        sppg_id = str(args.get("sppg_id", "")).strip()
        item_name = str(args.get("item_name", "")).strip()
        notes = str(args.get("notes", "")).strip()
        doc_hash = str(args.get("doc_hash", "")).strip() or sha256_str(f"{batch_id}:{item_name}:{notes}")

        if not batch_id or not sppg_id or not item_name:
            return False, "CONTRACT REJECT: batch_id, sppg_id, dan item_name wajib diisi", None
        if batch_id in self.records:
            return False, f"CONTRACT REJECT: batch_id '{batch_id}' sudah terdaftar di contract", None

        try:
            quantity = float(args.get("quantity", 0))
            unit_price = float(args.get("unit_price", 0))
        except (TypeError, ValueError):
            return False, "CONTRACT REJECT: quantity dan unit_price harus berupa angka", None

        if quantity <= 0:
            return False, "CONTRACT REJECT: quantity harus lebih dari 0", None

        ok_harga, unit_atau_err, flag = self._cek_harga_contract(item_name, unit_price)
        if not ok_harga:
            return False, unit_atau_err, None

        unit = str(args.get("unit") or unit_atau_err).strip()
        record = {
            "batch_id": batch_id,
            "sppg_id": sppg_id,
            "item_name": item_name,
            "quantity": quantity,
            "received_qty": None,
            "unit": unit,
            "unit_price": unit_price,
            "status": "ACTIVE",
            "status_flag": flag,
            "doc_hash": doc_hash,
            "notes": notes,
            "contract_address": self.address,
            "created_by": meta["sender"],
            "updated_by": meta["sender"],
            "last_block_index": meta["block_index"],
            "last_tx_id": meta["tx_id"],
            "created_at": meta["timestamp"],
            "updated_at": meta["timestamp"],
        }
        self.records[batch_id] = record
        self.history[batch_id] = [
            {
                "action": "CREATE",
                "block_index": meta["block_index"],
                "tx_id": meta["tx_id"],
                "timestamp": meta["timestamp"],
                "actor": meta["sender"],
                "old_value": None,
                "new_value": copy.deepcopy(record),
                "status_flag": flag,
            }
        ]
        return True, f"pengadaan '{batch_id}' berhasil dicatat (flag={flag})", flag

    # ---- FUNGSI PENGUBAH STATE #2: UPDATE --------------------------------
    def update_pengadaan(self, args, meta):
        """Perbarui data pengadaan aktif (harga, jumlah, atau penerimaan SPPG)."""
        batch_id = str(args.get("batch_id", "")).strip()
        if batch_id not in self.records:
            return False, f"CONTRACT REJECT: batch_id '{batch_id}' tidak ditemukan", None

        lama = copy.deepcopy(self.records[batch_id])
        if lama["status"] != "ACTIVE":
            return (
                False,
                f"CONTRACT REJECT: batch '{batch_id}' berstatus DELETED dan tidak dapat diubah",
                None,
            )

        baru = copy.deepcopy(lama)
        try:
            if "quantity" in args and args["quantity"] is not None and args["quantity"] != "":
                baru["quantity"] = float(args["quantity"])
            if "unit_price" in args and args["unit_price"] is not None and args["unit_price"] != "":
                baru["unit_price"] = float(args["unit_price"])
            if "received_qty" in args and args["received_qty"] is not None and args["received_qty"] != "":
                baru["received_qty"] = float(args["received_qty"])
        except (TypeError, ValueError):
            return False, "CONTRACT REJECT: nilai numerik (quantity/unit_price/received_qty) tidak valid", None

        if "sppg_id" in args and str(args["sppg_id"]).strip():
            baru["sppg_id"] = str(args["sppg_id"]).strip()
        if "notes" in args and args["notes"] is not None:
            baru["notes"] = str(args["notes"]).strip()
        if "doc_hash" in args and str(args["doc_hash"]).strip():
            baru["doc_hash"] = str(args["doc_hash"]).strip()

        if baru["quantity"] <= 0:
            return False, "CONTRACT REJECT: quantity harus lebih dari 0", None

        ok_harga, unit_atau_err, flag = self._cek_harga_contract(baru["item_name"], baru["unit_price"])
        if not ok_harga:
            return False, unit_atau_err, None

        if baru["received_qty"] is not None:
            if baru["received_qty"] < 0:
                return False, "CONTRACT REJECT: received_qty tidak boleh negatif", None
            if baru["received_qty"] > baru["quantity"] * 1.2:
                return (
                    False,
                    f"CONTRACT REJECT: received_qty ({baru['received_qty']}) melebihi batas wajar (+20% dari kirim {baru['quantity']})",
                    None,
                )
            selisih = round(baru["received_qty"] - baru["quantity"], 2)
            if selisih != 0:
                flag = f"DISCREPANCY:{selisih:+.1f}{baru['unit']}"

        baru["status_flag"] = flag
        baru["updated_by"] = meta["sender"]
        baru["last_block_index"] = meta["block_index"]
        baru["last_tx_id"] = meta["tx_id"]
        baru["updated_at"] = meta["timestamp"]

        self.records[batch_id] = baru
        self.history[batch_id].append(
            {
                "action": "UPDATE",
                "block_index": meta["block_index"],
                "tx_id": meta["tx_id"],
                "timestamp": meta["timestamp"],
                "actor": meta["sender"],
                "old_value": lama,
                "new_value": copy.deepcopy(baru),
                "status_flag": flag,
            }
        )
        return True, f"pengadaan '{batch_id}' diperbarui (flag={flag})", flag

    # ---- FUNGSI PENGUBAH STATE #3: SOFT DELETE ---------------------------
    def delete_pengadaan(self, args, meta):
        """Soft delete pengadaan: ubah status menjadi DELETED tanpa menghapus blok lama."""
        batch_id = str(args.get("batch_id", "")).strip()
        if batch_id not in self.records:
            return False, f"CONTRACT REJECT: batch_id '{batch_id}' tidak ditemukan", None

        lama = copy.deepcopy(self.records[batch_id])
        if lama["status"] != "ACTIVE":
            return False, f"CONTRACT REJECT: batch '{batch_id}' sudah berstatus DELETED", None

        baru = copy.deepcopy(lama)
        baru["status"] = "DELETED"
        alasan = str(args.get("reason", "dinonaktifkan melalui aplikasi web")).strip()
        baru["notes"] = f"[SOFT DELETE] {alasan}" if not baru["notes"] else f"{baru['notes']} | [SOFT DELETE] {alasan}"
        baru["updated_by"] = meta["sender"]
        baru["last_block_index"] = meta["block_index"]
        baru["last_tx_id"] = meta["tx_id"]
        baru["updated_at"] = meta["timestamp"]

        self.records[batch_id] = baru
        self.history[batch_id].append(
            {
                "action": "DELETE",
                "block_index": meta["block_index"],
                "tx_id": meta["tx_id"],
                "timestamp": meta["timestamp"],
                "actor": meta["sender"],
                "old_value": lama,
                "new_value": copy.deepcopy(baru),
                "status_flag": "DELETED",
            }
        )
        return True, f"pengadaan '{batch_id}' ditandai DELETED (soft delete)", "DELETED"

    # ---- FUNGSI PEMBACA STATE (READ-ONLY) --------------------------------
    def get_pengadaan(self, batch_id):
        """Baca satu data pengadaan terkini beserta seluruh riwayat perubahannya."""
        if batch_id not in self.records:
            return None
        return {
            "record": copy.deepcopy(self.records[batch_id]),
            "history": copy.deepcopy(self.history.get(batch_id, [])),
        }

    def list_pengadaan(self, include_deleted=False):
        """Baca daftar pengadaan dari state contract."""
        hasil = []
        for rec in self.records.values():
            if include_deleted or rec["status"] == "ACTIVE":
                hasil.append(copy.deepcopy(rec))
        return sorted(hasil, key=lambda r: (r["created_at"], r["batch_id"]))

    def get_summary(self):
        """Ringkasan state on-chain contract."""
        aktif = sum(1 for r in self.records.values() if r["status"] == "ACTIVE")
        terhapus = sum(1 for r in self.records.values() if r["status"] == "DELETED")
        anomali = sum(
            1 for r in self.records.values() if r["status_flag"] not in ("NORMAL", "DELETED")
        )
        return {
            "contract_address": self.address,
            "contract_name": self.name,
            "owner_address": self.owner_address,
            "deploy_block": self.deploy_block,
            "deploy_tx_id": self.deploy_tx_id,
            "total_records": len(self.records),
            "total_active": aktif,
            "total_deleted": terhapus,
            "total_anomalies": anomali,
        }

    def execute(self, function_name, args, meta):
        """Dispatcher pemanggilan fungsi pengubah state contract."""
        fungsi = {
            "create_pengadaan": self.create_pengadaan,
            "update_pengadaan": self.update_pengadaan,
            "delete_pengadaan": self.delete_pengadaan,
        }.get(function_name)
        if fungsi is None:
            return False, f"CONTRACT REJECT: fungsi '{function_name}' tidak dikenal", None
        return fungsi(args or {}, meta)


class ContractEngine:
    """Mengelola seluruh instance smart contract yang terdeploy di rantai blok."""

    def __init__(self, het_table=None):
        self.het_table = het_table if het_table is not None else muat_het()
        self.contracts = {}

    def apply_tx(self, tx, block_index=None):
        """Terapkan satu transaksi CONTRACT_DEPLOY / CONTRACT_CALL -> (ok, alasan, flag)."""
        tx_type = tx.get("tx_type")
        if tx_type == "CONTRACT_DEPLOY":
            nama = tx.get("contract_name", CONTRACT_NAME)
            addr = tx.get("contract_address") or alamat_contract(nama, tx["sender_address"], tx["tx_id"])
            if addr in self.contracts:
                return False, f"CONTRACT REJECT: contract '{addr}' sudah terdeploy", None
            self.contracts[addr] = MBGProcurementContract(
                address=addr,
                owner_address=tx["sender_address"],
                het_table=self.het_table,
                deploy_block=block_index if block_index is not None else 0,
                deploy_tx_id=tx["tx_id"],
            )
            return True, f"contract {nama} dideploy di alamat {addr}", "CONTRACT_DEPLOY"

        if tx_type == "CONTRACT_CALL":
            addr = tx.get("contract_address", "")
            contract = self.contracts.get(addr)
            if contract is None:
                return False, f"CONTRACT REJECT: contract '{addr}' belum dideploy", None
            meta = {
                "sender": tx["sender_address"],
                "role": tx.get("sender_role", ""),
                "tx_id": tx["tx_id"],
                "timestamp": tx["timestamp"],
                "block_index": block_index,
            }
            return contract.execute(tx.get("function", ""), tx.get("args", {}), meta)

        return True, "bukan transaksi contract", tx.get("status_flag", "NORMAL")

    def replay_from_chain(self, chain, extra_pool=()):
        """Bangun ulang seluruh state contract dari Block #0 sampai ujung rantai (+ opsional pool)."""
        self.contracts = {}
        for blok in chain:
            idx = blok.get("index", 0)
            for tx in blok.get("transactions", []):
                if tx.get("tx_type") in ("CONTRACT_DEPLOY", "CONTRACT_CALL"):
                    self.apply_tx(tx, block_index=idx)
        for tx in extra_pool:
            if tx.get("tx_type") in ("CONTRACT_DEPLOY", "CONTRACT_CALL"):
                self.apply_tx(tx, block_index=None)
        return self

    def simulasi_tx(self, tx, chain, pool=()):
        """Uji validitas eksekusi contract atas state terbaru (chain + pool) tanpa mengubah state aktif."""
        sim = ContractEngine(het_table=self.het_table)
        sim.replay_from_chain(chain, extra_pool=pool)
        return sim.apply_tx(tx, block_index=len(chain))
