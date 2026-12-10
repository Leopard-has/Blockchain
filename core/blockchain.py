"""
core/blockchain.py - Kelas Blockchain lengkap MBG (CP2 + CP3 Smart Contract).

Menggabungkan:
  - IdentityRegistry (validator whitelist + identitas SUPPLIER/SPPG)
  - TransactionPool (mempool)
  - DomainValidator (SHIPPED/RECEIVED: HET & selisih barang)
  - ContractEngine (Smart Contract Mock-Up: deploy, call, state replay on-chain)
  - Authority-Gated Proof of Work + Longest-Chain Rule
  - Validasi blok peer, deteksi manipulasi blok lama, & audit anomali
"""
import copy
import hashlib
import threading
import time

from core.block import (
    FIELD_BLOK_WAJIB,
    buat_genesis,
    header_block,
    hitung_hash,
    tandatangani_blok,
    verifikasi_authority_blok,
    verifikasi_pow_blok,
)
from core.crypto import verifikasi_signature_transaksi
from core.domain_rules import DomainValidator
from core.mempool import TransactionPool
from core.smart_contract import ContractEngine
from core.transaction import validasi_struktur_transaksi
from core.wallet import IdentityRegistry, VALIDATOR_NODES, daftar_validator_default

MAKS_TX_PER_BLOCK = 20


class Blockchain:
    """Rantai blok konsorsium MBG dengan Authority-Gated PoW, Longest-Chain & Smart Contract."""

    def __init__(
        self,
        node_id="NODE-BGN",
        difficulty=4,
        het_path=None,
        ledger_path=None,
    ):
        self.node_id = node_id
        self.difficulty = int(difficulty)
        self.registry = IdentityRegistry()
        self.validators = self.registry.validators
        self.domain = DomainValidator(het_path=het_path)
        self.contract_engine = ContractEngine(het_table=self.domain.het_table)
        self.mempool = TransactionPool()
        self.chain = [buat_genesis()]
        self.peers = set()
        self.ledger_path = ledger_path
        self.lock = threading.RLock()

        if self.ledger_path:
            from storage.persistence import muat_ledger

            tersimpan = muat_ledger(self.ledger_path)
            if tersimpan and self.is_chain_valid(tersimpan):
                self.chain = tersimpan
                self.contract_engine.replay_from_chain(self.chain)

    @property
    def prefix(self):
        return "0" * self.difficulty

    @property
    def validator_whitelist(self):
        return self.registry.validator_whitelist

    @property
    def pool(self):
        return self.mempool.list_all()

    def _simpan_jika_aktif(self):
        if self.ledger_path:
            from storage.persistence import simpan_ledger

            simpan_ledger(self.ledger_path, self.chain)

    def _sinkronkan_contract_state(self):
        self.contract_engine.replay_from_chain(self.chain)

    def set_difficulty(self, difficulty):
        d = int(difficulty)
        if d < 1:
            raise ValueError("difficulty minimal 1")
        with self.lock:
            self.difficulty = d

    def register_node(self, url):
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
        """Verifikasi struktur, ECDSA signature, & aturan domain/contract lalu masuk pool."""
        ok_struk, alasan_struk = validasi_struktur_transaksi(tx)
        if not ok_struk:
            return False, alasan_struk, None

        ok_sig, alasan_sig = verifikasi_signature_transaksi(tx)
        if not ok_sig:
            return False, alasan_sig, None

        with self.lock:
            tid = tx["tx_id"]
            if self.mempool.has(tid):
                return False, "transaksi sudah ada di pool", None
            if tid in self.semua_tx_id():
                return False, "transaksi sudah tercatat di blockchain", None

            tx_salinan = copy.deepcopy(tx)
            if tx["tx_type"] in ("CONTRACT_DEPLOY", "CONTRACT_CALL"):
                ok_sc, alasan_sc, flag = self.contract_engine.simulasi_tx(
                    tx_salinan, self.chain, pool=self.mempool.list_all()
                )
                if not ok_sc:
                    return False, alasan_sc, None
                tx_salinan["status_flag"] = flag
                self.mempool.add(tx_salinan)
                return True, f"diterima ke pool ({alasan_sc})", tx_salinan

            ok_dom, alasan_dom, flag = self.domain.evaluasi(
                tx_salinan, self.chain, self.mempool.list_all()
            )
            if not ok_dom:
                return False, alasan_dom, None

            tx_salinan["status_flag"] = flag
            self.mempool.add(tx_salinan)
            return True, f"diterima ke pool ({alasan_dom}; flag={flag})", tx_salinan

    # ---- kandidat blok & Proof of Work -----------------------------------
    def siapkan_kandidat(self, transaksi_list=None):
        if self.node_id not in self.validators:
            raise PermissionError(f"Node '{self.node_id}' bukan validator terdaftar")

        with self.lock:
            txs = (
                self.mempool.take_batch(MAKS_TX_PER_BLOCK)
                if transaksi_list is None
                else copy.deepcopy(list(transaksi_list))
            )
            ujung = self.chain[-1]
            info_val = self.validators[self.node_id]
            kandidat = {
                "index": ujung["index"] + 1,
                "timestamp": round(time.time(), 3),
                "transactions": txs,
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
        with self.lock:
            if self.mempool.count() == 0 and not izinkan_kosong:
                return None, "pool kosong, tidak ada transaksi untuk ditambang"
            kandidat = self.siapkan_kandidat()
        blok, percobaan, durasi = self.proof_of_work(kandidat)
        with self.lock:
            if blok["previous_hash"] != self.chain[-1]["hash"]:
                return None, "ujung rantai berubah selama mining"
            self.chain.append(blok)
            self.mempool.clear_mined([t["tx_id"] for t in blok["transactions"]])
            self._sinkronkan_contract_state()
            self._simpan_jika_aktif()
        return blok, f"blok #{blok['index']} ditambang ({percobaan:,} percobaan, {durasi:.4f}s)"

    # ---- penerimaan blok dari peer (CP10 & CP11) -------------------------
    def terima_blok_peer(self, blok):
        if not isinstance(blok, dict) or any(k not in blok for k in FIELD_BLOK_WAJIB):
            return False, "struktur blok tidak lengkap", "invalid"

        ok_pow, alasan_pow = verifikasi_pow_blok(blok, min_difficulty=self.difficulty)
        if not ok_pow:
            return False, alasan_pow, "invalid_pow"

        ok_auth, alasan_auth = verifikasi_authority_blok(blok, self.validator_whitelist)
        if not ok_auth:
            return False, alasan_auth, "invalid"

        for tx in blok["transactions"]:
            ok_struk, alasan_struk = validasi_struktur_transaksi(tx)
            if not ok_struk:
                return False, f"transaksi tidak valid: {alasan_struk}", "invalid"
            ok_sig, alasan_sig = verifikasi_signature_transaksi(tx)
            if not ok_sig:
                return False, f"transaksi tidak valid: {alasan_sig}", "invalid"

        with self.lock:
            ujung = self.chain[-1]
            if blok["index"] > ujung["index"] + 1:
                return (
                    False,
                    f"node tertinggal (blok #{blok['index']}, lokal baru #{ujung['index']})",
                    "ahead",
                )
            if blok["index"] <= ujung["index"]:
                return (
                    False,
                    f"blok #{blok['index']} sudah tertinggal (lokal di #{ujung['index']})",
                    "stale",
                )
            if blok["previous_hash"] != ujung["hash"]:
                return False, "previous_hash tidak cocok dengan ujung rantai lokal", "prev_mismatch"

            sudah = self.semua_tx_id()
            for tx in blok["transactions"]:
                if tx["tx_id"] in sudah:
                    return False, f"transaksi duplikat di blok: {tx['tx_id']}", "invalid"

            # Verifikasi semua transaksi smart contract di blok ini sah saat dieksekusi
            sim = ContractEngine(het_table=self.domain.het_table)
            sim.replay_from_chain(self.chain)
            for tx in blok["transactions"]:
                if tx["tx_type"] in ("CONTRACT_DEPLOY", "CONTRACT_CALL"):
                    ok_sc, alasan_sc, _ = sim.apply_tx(tx, block_index=blok["index"])
                    if not ok_sc:
                        return False, f"eksekusi contract gagal: {alasan_sc}", "invalid"

            self.chain.append(copy.deepcopy(blok))
            self.mempool.clear_mined([t["tx_id"] for t in blok["transactions"]])
            self._sinkronkan_contract_state()
            self._simpan_jika_aktif()
            return True, f"blok #{blok['index']} diterima (panjang rantai={len(self.chain)})", "ok"

    # ---- validasi seluruh rantai -----------------------------------------
    def validasi_rantai(self, rantai=None):
        rantai = self.chain if rantai is None else rantai
        if not rantai or rantai[0] != buat_genesis():
            return {
                "valid": False,
                "index_rusak": 0,
                "alasan": "Genesis Block tidak sesuai",
                "detail": "",
                "total_blocks": len(rantai),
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
                        "total_blocks": len(rantai),
                    }

                dihitung = hitung_hash(blok)
                if dihitung != blok["hash"]:
                    return {
                        "valid": False,
                        "index_rusak": i,
                        "alasan": "hash blok tidak cocok dengan isi blok (terdeteksi manipulasi)",
                        "detail": f"tersimpan={blok['hash'][:16]}... dihitung={dihitung[:16]}...",
                        "total_blocks": len(rantai),
                    }

                if blok["previous_hash"] != prev["hash"]:
                    return {
                        "valid": False,
                        "index_rusak": i,
                        "alasan": "previous_hash tidak cocok dengan hash blok sebelumnya",
                        "detail": f"previous_hash={blok['previous_hash'][:16]}... prev={prev['hash'][:16]}...",
                        "total_blocks": len(rantai),
                    }

                ok_pow, alasan_pow = verifikasi_pow_blok(blok, min_difficulty=1)
                if not ok_pow:
                    return {
                        "valid": False,
                        "index_rusak": i,
                        "alasan": alasan_pow,
                        "detail": "",
                        "total_blocks": len(rantai),
                    }

                ok_auth, alasan_auth = verifikasi_authority_blok(blok, self.validator_whitelist)
                if not ok_auth:
                    return {
                        "valid": False,
                        "index_rusak": i,
                        "alasan": alasan_auth,
                        "detail": "",
                        "total_blocks": len(rantai),
                    }

                for tx in blok["transactions"]:
                    ok_tx, alasan_tx = verifikasi_signature_transaksi(tx)
                    if not ok_tx:
                        return {
                            "valid": False,
                            "index_rusak": i,
                            "alasan": f"transaksi {tx.get('tx_id', '?')} tidak sah: {alasan_tx}",
                            "detail": "",
                            "total_blocks": len(rantai),
                        }
            except (KeyError, TypeError, ValueError) as exc:
                return {
                    "valid": False,
                    "index_rusak": i,
                    "alasan": f"struktur blok rusak: {exc}",
                    "detail": "",
                    "total_blocks": len(rantai),
                }

        return {
            "valid": True,
            "index_rusak": None,
            "alasan": "semua blok konsisten dan valid",
            "detail": f"total {len(rantai)} blok terverifikasi",
            "total_blocks": len(rantai),
        }

    def is_chain_valid(self, rantai=None):
        return self.validasi_rantai(rantai)["valid"]

    # ---- longest-chain rule ----------------------------------------------
    def replace_chain(self, kandidat_rantai_list):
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
                    "tx_dikembalikan": 0,
                    "lokal_valid": lokal_valid,
                }

            lama = self.chain
            hash_baru = {b["hash"] for b in terbaik}
            dibuang = [b for b in lama[1:] if b["hash"] not in hash_baru]

            self.chain = copy.deepcopy(terbaik)
            sudah = self.semua_tx_id()
            self.mempool.clear_mined(sudah)

            kembali = 0
            for b in dibuang:
                for tx in b.get("transactions", []):
                    tid = tx.get("tx_id")
                    if tid not in sudah and not self.mempool.has(tid):
                        if verifikasi_signature_transaksi(tx)[0]:
                            self.mempool.add(tx)
                            kembali += 1

            self._sinkronkan_contract_state()
            self._simpan_jika_aktif()
            return {
                "diganti": True,
                "panjang_lama": len(lama),
                "panjang_baru": len(self.chain),
                "tx_dikembalikan": kembali,
                "lokal_valid": lokal_valid,
            }

    # ---- audit MBG -------------------------------------------------------
    def cari_transaksi(self, tx_id):
        for blok in self.chain:
            for tx in blok.get("transactions", []):
                if tx.get("tx_id") == tx_id:
                    return blok["index"], tx
        return None, None

    def daftar_anomali(self):
        hasil = []
        with self.lock:
            for blok in self.chain:
                for tx in blok.get("transactions", []):
                    flag = tx.get("status_flag", "NORMAL")
                    if flag not in ("NORMAL", "CONTRACT_DEPLOY", "DELETED"):
                        args = tx.get("args", {})
                        hasil.append(
                            {
                                "block_index": blok["index"],
                                "tx_id": tx["tx_id"],
                                "tx_type": tx["tx_type"],
                                "prev_tx_id": tx.get("prev_tx_id"),
                                "batch_id": tx.get("batch_id", args.get("batch_id", "-")),
                                "sppg_id": tx.get("sppg_id", args.get("sppg_id", "-")),
                                "item_name": tx.get("item_name", args.get("item_name", "-")),
                                "quantity": tx.get("quantity", args.get("quantity", 0)),
                                "unit": tx.get("unit", args.get("unit", "")),
                                "unit_price": tx.get("unit_price", args.get("unit_price", 0)),
                                "status_flag": flag,
                                "doc_hash": tx.get("doc_hash", args.get("doc_hash", "")),
                            }
                        )
        return hasil
