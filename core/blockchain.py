"""
core/blockchain.py - Inti Blockchain MBG (Authority-Gated PoW + Longest-Chain Rule).

Mengelola rantai blok, transaction pool, validasi domain MBG (HET & selisih barang),
Proof of Work dengan difficulty yang dapat dikonfigurasi, deteksi tampering,
dan resolusi konflik longest-chain.
"""
import copy
import hashlib
import json
import os
import threading
import time

from core.block import (
    buat_genesis,
    header_block,
    hitung_hash,
    tandatangani_blok,
    verifikasi_authority_blok,
)
from core.crypto import (
    alamat_dari_public_key,
    buat_keypair_dari_seed,
    verifikasi_signature_transaksi,
)

VALIDATOR_NODES = ("NODE-BGN", "NODE-AUDITOR", "NODE-DAERAH")
DEFAULT_HET_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "storage",
    "het_reference.json",
)


def daftar_validator_default():
    """Hasilkan keypair deterministik untuk 3 node konsorsium MBG (simulasi perkuliahan)."""
    hasil = {}
    for nama in VALIDATOR_NODES:
        priv, pub = buat_keypair_dari_seed(f"MBG-CONSORSIUM-VALIDATOR::{nama}")
        hasil[nama] = {
            "node_id": nama,
            "private_key": priv,
            "public_key": pub,
            "address": alamat_dari_public_key(pub),
        }
    return hasil


def muat_het(path=None):
    """Muat tabel acuan Harga Eceran Tertinggi (HET) bahan pangan MBG."""
    target = path or DEFAULT_HET_PATH
    if not os.path.exists(target):
        return {}
    with open(target, "r", encoding="utf-8") as f:
        return json.load(f)


def cari_transaksi_by_id(tx_id, chain, pool=()):
    """Cari transaksi berdasarkan tx_id di dalam rantai blok maupun pool."""
    for blok in chain:
        for tx in blok.get("transactions", []):
            if tx.get("tx_id") == tx_id:
                return tx
    for tx in pool:
        if tx.get("tx_id") == tx_id:
            return tx
    return None


def evaluasi_status_mbg(tx, chain, pool, het_table):
    """Evaluasi flag audit MBG (NORMAL / ANOMALY_PRICE / DISCREPANCY)."""
    tx_type = tx.get("tx_type")
    if tx_type == "SHIPPED":
        item = tx.get("item_name", "")
        harga = float(tx.get("unit_price", 0))
        info_het = het_table.get(item)
        if info_het:
            batas = info_het["het_price"] * (1 + info_het.get("max_tolerance_percent", 15) / 100.0)
            if harga > batas:
                return "ANOMALY_PRICE"
        return "NORMAL"

    if tx_type == "RECEIVED":
        prev_id = tx.get("prev_tx_id")
        shipped = cari_transaksi_by_id(prev_id, chain, pool)
        if shipped is not None:
            qty_kirim = float(shipped.get("quantity", 0))
            qty_terima = float(tx.get("quantity", 0))
            selisih = round(qty_terima - qty_kirim, 2)
            if selisih != 0:
                unit = tx.get("unit", shipped.get("unit", ""))
                return f"DISCREPANCY:{selisih:+.1f}{unit}"
        return "NORMAL"

    return "NORMAL"


class Blockchain:
    """Rantai blok konsorsium MBG dengan Authority-Gated PoW & Longest-Chain."""

    def __init__(self, node_id="NODE-BGN", difficulty=4, het_path=None):
        self.node_id = node_id
        self.difficulty = int(difficulty)
        self.validators = daftar_validator_default()
        self.validator_whitelist = {
            nid: info["public_key"] for nid, info in self.validators.items()
        }
        self.het_table = muat_het(het_path)
        self.chain = [buat_genesis()]
        self.pool = []
        self.peers = set()
        self.lock = threading.RLock()

    @property
    def prefix(self):
        return "0" * self.difficulty

    def set_difficulty(self, difficulty):
        """Ubah target difficulty PoW (minimal 1)."""
        d = int(difficulty)
        if d < 1:
            raise ValueError("difficulty minimal 1")
        with self.lock:
            self.difficulty = d

    def register_node(self, url):
        """Daftarkan URL peer baru ke daftar peer node ini."""
        bersih = url.strip().rstrip("/")
        if bersih:
            self.peers.add(bersih)

    # ---- transaction pool ------------------------------------------------
    def semua_tx_id(self, rantai=None):
        rantai = self.chain if rantai is None else rantai
        return {
            tx.get("tx_id")
            for b in rantai
            for tx in b.get("transactions", [])
            if tx.get("tx_id")
        }

    def tambah_transaksi(self, tx):
        """Validasi signature & aturan domain MBG, lalu masukkan transaksi ke pool."""
        wajib = [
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
        ]
        if not isinstance(tx, dict) or any(k not in tx for k in wajib):
            return False, "field transaksi MBG tidak lengkap", None

        if tx["tx_type"] not in ("SHIPPED", "RECEIVED"):
            return False, f"tx_type tidak dikenal: {tx['tx_type']}", None

        if tx["tx_type"] == "RECEIVED" and not tx.get("prev_tx_id"):
            return False, "transaksi RECEIVED wajib mengisi prev_tx_id", None

        ok_sig, alasan_sig = verifikasi_signature_transaksi(tx)
        if not ok_sig:
            return False, alasan_sig, None

        with self.lock:
            tid = tx["tx_id"]
            if tid in {t["tx_id"] for t in self.pool}:
                return False, "transaksi sudah ada di pool", tid
            if tid in self.semua_tx_id():
                return False, "transaksi sudah tercatat di blockchain", tid

            tx_salinan = copy.deepcopy(tx)
            tx_salinan["status_flag"] = evaluasi_status_mbg(
                tx_salinan, self.chain, self.pool, self.het_table
            )
            self.pool.append(tx_salinan)
            return True, f"diterima ke pool (flag={tx_salinan['status_flag']})", tx_salinan

    # ---- kandidat blok & Proof of Work -----------------------------------
    def siapkan_kandidat(self, transaksi_list=None):
        """Bentuk kandidat blok baru dan tandatangani metadata validator."""
        if self.node_id not in self.validators:
            raise PermissionError(f"Node '{self.node_id}' bukan validator terdaftar")

        with self.lock:
            txs = list(self.pool) if transaksi_list is None else list(transaksi_list)
            ujung = self.chain[-1]
            info_val = self.validators[self.node_id]
            kandidat = {
                "index": ujung["index"] + 1,
                "timestamp": round(time.time(), 3),
                "transactions": copy.deepcopy(txs),
                "metadata": {
                    "validator_node": self.node_id,
                    "validator_public_key": info_val["public_key"],
                    "authority_signature": "",
                    "difficulty": self.difficulty,
                    "mining_time_sec": 0.0,
                },
                "previous_hash": ujung["hash"],
            }
            return tandatangani_blok(kandidat, info_val["private_key"])

    def proof_of_work(self, kandidat):
        """Cari nonce hingga SHA-256(header + ':' + nonce) diawali '0' * difficulty."""
        target_diff = int(kandidat["metadata"]["difficulty"])
        target_prefix = "0" * target_diff
        dasar = hashlib.sha256(header_block(kandidat) + b":")
        mulai = time.perf_counter()
        nonce = 0
        while True:
            h = dasar.copy()
            h.update(str(nonce).encode("utf-8"))
            hx = h.hexdigest()
            if hx.startswith(target_prefix):
                break
            nonce += 1
        durasi = time.perf_counter() - mulai
        blok = copy.deepcopy(kandidat)
        blok["metadata"]["mining_time_sec"] = round(durasi, 4)
        blok["nonce"] = nonce
        blok["hash"] = hx
        return blok, nonce + 1, durasi

    def mine_block(self, izinkan_kosong=False):
        """Tambang blok baru dari transaksi di pool lalu masukkan ke rantai."""
        with self.lock:
            if not self.pool and not izinkan_kosong:
                return None, "pool kosong, tidak ada transaksi untuk ditambang"
            kandidat = self.siapkan_kandidat()
        blok, percobaan, durasi = self.proof_of_work(kandidat)
        with self.lock:
            if blok["previous_hash"] != self.chain[-1]["hash"]:
                return None, "rantai berubah selama mining, ulangi mining"
            self.chain.append(blok)
            sudah_masuk = {t["tx_id"] for t in blok["transactions"]}
            self.pool = [t for t in self.pool if t["tx_id"] not in sudah_masuk]
        return blok, f"blok #{blok['index']} ditambang ({percobaan:,} percobaan, {durasi:.4f}s)"

    # ---- validasi rantai & deteksi tampering -----------------------------
    def validasi_rantai(self, rantai=None):
        """Periksa integritas seluruh blok: genesis, hash, prev_hash, PoW, authority, signature."""
        rantai = self.chain if rantai is None else rantai
        if not rantai or rantai[0] != buat_genesis():
            return {
                "valid": False,
                "index_rusak": 0,
                "alasan": "Genesis Block tidak sesuai",
                "detail": "",
            }

        for i in range(1, len(rantai)):
            blok = rantai[i]
            prev = rantai[i - 1]
            try:
                if blok["index"] != i:
                    return {
                        "valid": False,
                        "index_rusak": i,
                        "alasan": "index blok tidak berurutan",
                        "detail": f"diharapkan {i}, ditemukan {blok['index']}",
                    }

                dihitung = hitung_hash(blok)
                if dihitung != blok["hash"]:
                    return {
                        "valid": False,
                        "index_rusak": i,
                        "alasan": "hash blok tidak cocok dengan isi blok (terdeteksi manipulasi)",
                        "detail": f"tersimpan={blok['hash'][:16]}... dihitung={dihitung[:16]}...",
                    }

                if blok["previous_hash"] != prev["hash"]:
                    return {
                        "valid": False,
                        "index_rusak": i,
                        "alasan": "previous_hash tidak cocok dengan hash blok sebelumnya",
                        "detail": f"previous_hash={blok['previous_hash'][:16]}... prev={prev['hash'][:16]}...",
                    }

                diff = int(blok["metadata"].get("difficulty", self.difficulty))
                if diff < 1 or not blok["hash"].startswith("0" * diff):
                    return {
                        "valid": False,
                        "index_rusak": i,
                        "alasan": "INVALID POW: hash tidak memenuhi target difficulty",
                        "detail": f"hash={blok['hash'][:16]}... target={'0' * diff}",
                    }

                ok_auth, alasan_auth = verifikasi_authority_blok(blok, self.validator_whitelist)
                if not ok_auth:
                    return {
                        "valid": False,
                        "index_rusak": i,
                        "alasan": alasan_auth,
                        "detail": "",
                    }

                for tx in blok["transactions"]:
                    ok_tx, alasan_tx = verifikasi_signature_transaksi(tx)
                    if not ok_tx:
                        return {
                            "valid": False,
                            "index_rusak": i,
                            "alasan": f"transaksi {tx.get('tx_id', '?')} tidak sah: {alasan_tx}",
                            "detail": "",
                        }
            except (KeyError, TypeError, ValueError) as exc:
                return {
                    "valid": False,
                    "index_rusak": i,
                    "alasan": f"struktur blok rusak: {exc}",
                    "detail": "",
                }

        return {
            "valid": True,
            "index_rusak": None,
            "alasan": "semua blok konsisten dan valid",
            "detail": f"total {len(rantai)} blok terverifikasi",
        }

    def is_chain_valid(self, rantai=None):
        """Kembalikan True jika seluruh rantai valid, False jika ada manipulasi/kerusakan."""
        return self.validasi_rantai(rantai)["valid"]

    # ---- longest-chain rule ----------------------------------------------
    def replace_chain(self, kandidat_rantai_list):
        """Adopsi rantai valid terpanjang dari peer (longest-chain rule)."""
        with self.lock:
            lokal_valid = self.is_chain_valid(self.chain)
            batas = len(self.chain) if lokal_valid else 0
            terbaik = None
            for rantai in kandidat_rantai_list:
                if not self.is_chain_valid(rantai):
                    continue
                if len(rantai) > batas and (terbaik is None or len(rantai) > len(terbaik)):
                    terbaik = rantai

            if terbaik is None:
                return {
                    "diganti": False,
                    "panjang_lama": len(self.chain),
                    "panjang_baru": len(self.chain),
                    "lokal_valid": lokal_valid,
                }

            panjang_lama = len(self.chain)
            self.chain = copy.deepcopy(terbaik)
            sudah_masuk = self.semua_tx_id()
            self.pool = [t for t in self.pool if t["tx_id"] not in sudah_masuk]
            return {
                "diganti": True,
                "panjang_lama": panjang_lama,
                "panjang_baru": len(self.chain),
                "lokal_valid": lokal_valid,
            }
