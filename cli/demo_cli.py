"""
cli/demo_cli.py - CLI Interaktif & Otomatis untuk Demo 11+1 Checkpoint CM3 Program MBG.

Cara penggunaan:
  1. Mode Interaktif (menu 1-12):
     python cli/demo_cli.py
  2. Mode Otomatis (jalankan Checkpoint #1 sampai #11 berurutan):
     python cli/demo_cli.py --run-all
     python cli/demo_cli.py --run-all --nodes http://127.0.0.1:5001 http://127.0.0.1:5002 http://127.0.0.1:5003
  3. Mode Bonus Checkpoint #12 (Lintas 2 Laptop via IP LAN):
     python cli/demo_cli.py --local-node http://127.0.0.1:5001 --lan-peer http://<IP_LAPTOP_B>:5003
"""
import argparse
import copy
import os
import sys
import threading
import time

from werkzeug.serving import make_server

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from core.block import hitung_hash
from core.wallet import Wallet
from network.node_server import buat_app
from network.sync_client import (
    daftarkan_identitas,
    daftarkan_peer,
    kirim_get,
    kirim_post,
    kirim_transaksi,
)
from storage.offchain_store import simpan_dan_replikasi

OFFCHAIN_DIR = os.path.join(ROOT_DIR, "storage", "offchain_docs")


def banner(no, judul):
    print("\n" + "=" * 78)
    print(f"=== CHECKPOINT #{no}: {judul.upper()} ===")
    print("=" * 78)


def nyalakan_3_node_lokal(ports=(5001, 5002, 5003), difficulty=4):
    """Nyalakan 3 node konsorsium lokal di background thread (mode mandiri)."""
    nama_nodes = ("NODE-BGN", "NODE-AUDITOR", "NODE-DAERAH")
    urls = [f"http://127.0.0.1:{p}" for p in ports]
    servers = []
    for nid, port in zip(nama_nodes, ports):
        self_url = f"http://127.0.0.1:{port}"
        peers = [u for u in urls if u != self_url]
        app = buat_app(node_id=nid, difficulty=difficulty, peers=peers, self_url=self_url)
        srv = make_server("127.0.0.1", port, app, threaded=True)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        servers.append(srv)
    time.sleep(0.3)
    return urls, servers


class DemoRunner:
    """Menyimpan state antar-checkpoint agar dapat dijalankan satu per satu atau sekaligus."""

    def __init__(self, urls):
        self.urls = list(urls)
        self.bgn, self.auditor, self.daerah = self.urls
        self.prefix_id = f"cp_{int(time.time()) % 100000}"
        self.supplier = None
        self.sppg = None
        self.tx_normal = None
        self.tx_markup = None
        self.tx_received = None
        self.last_mine = None
        self.hasil_cp = {}

    def _panjang_semua(self):
        return [kirim_get(f"{u}/health")[1].get("chain_length", -1) for u in self.urls]

    def _pool_semua(self):
        return [kirim_get(f"{u}/pool")[1].get("count", -1) for u in self.urls]

    def _pastikan_identitas(self):
        if self.supplier is None or self.sppg is None:
            self.cp1_identitas()

    def _pastikan_transaksi_dibuat(self):
        self._pastikan_identitas()
        if self.tx_normal is None or self.tx_markup is None:
            self.cp2_buat_dan_sign_tx()

    # ------------------------------------------------------------------ #1
    def cp1_identitas(self):
        banner(1, "Pembuatan & Registrasi Identitas Aktor MBG")
        self.supplier = Wallet("SUPPLIER-PALU", role="SUPPLIER")
        self.sppg = Wallet("SPPG-01-PALU", role="SPPG")

        for w in (self.supplier, self.sppg):
            print(f"  {w.nama:15s} ({w.role:8s}) alamat : {w.address}")
            print(f"  {'':26s} pubkey : {w.public_key[:40]}...")
            print(f"  {'':26s} keyfile: {w.path} (private key lokal)")
            for u in self.urls:
                st, resp = daftarkan_identitas(u, w.info_publik())
                assert st == 201 and resp.get("registered") is True

        print("[PASS] Checkpoint #1: Identitas SUPPLIER-PALU & SPPG-01-PALU terdaftar di 3 node.")
        self.hasil_cp[1] = "PASS"

    # ------------------------------------------------------------------ #2
    def cp2_buat_dan_sign_tx(self):
        self._pastikan_identitas()
        banner(2, "Buat & Tandatangani Transaksi MBG + Hash Dokumen Off-Chain")
        nota1 = os.path.join(OFFCHAIN_DIR, "nota_beras_batch001.txt")
        nota2 = os.path.join(OFFCHAIN_DIR, "nota_beras_markup_batch002.txt")
        rep1 = simpan_dan_replikasi(nota1)
        rep2 = simpan_dan_replikasi(nota2)

        self.tx_normal = self.supplier.buat_transaksi(
            tx_id=f"{self.prefix_id}_ship_01",
            tx_type="SHIPPED",
            batch_id="BATCH-PALU-001",
            sppg_id="SPPG-01-PALU",
            item_name="Beras Medium",
            quantity=100.0,
            unit="kg",
            unit_price=13500,
            doc_hash=rep1["doc_hash"],
        )
        self.tx_markup = self.supplier.buat_transaksi(
            tx_id=f"{self.prefix_id}_ship_02",
            tx_type="SHIPPED",
            batch_id="BATCH-PALU-002",
            sppg_id="SPPG-01-PALU",
            item_name="Beras Medium",
            quantity=50.0,
            unit="kg",
            unit_price=16500,  # > Rp13.500 + 15% (Rp15.525) -> ANOMALY_PRICE
            doc_hash=rep2["doc_hash"],
        )

        print(f"  TX Normal  : {self.tx_normal['tx_id']} | Beras Medium 100 kg @ Rp13.500")
        print(f"    doc_hash : {self.tx_normal['doc_hash']}")
        print(f"    signature: {self.tx_normal['signature'][:48]}...")
        print(f"  TX Anomali : {self.tx_markup['tx_id']} | Beras Medium 50 kg @ Rp16.500 (mark-up)")
        print(f"    doc_hash : {self.tx_markup['doc_hash']}")
        print(f"    signature: {self.tx_markup['signature'][:48]}...")
        print("[PASS] Checkpoint #2: Dua transaksi SHIPPED dibuat, direplikasi off-chain, dan ditandatangani.")
        self.hasil_cp[2] = "PASS"

    # ------------------------------------------------------------------ #3
    def cp3_verifikasi_signature(self):
        self._pastikan_transaksi_dibuat()
        banner(3, "Verifikasi Signature & Penolakan Transaksi Palsu")

        st_ok, resp_ok = kirim_transaksi(self.bgn, self.tx_normal, broadcast=True)
        print(f"  [SAH]   Kirim {self.tx_normal['tx_id']} -> HTTP {st_ok} | flag={resp_ok['transaction']['status_flag']}")
        assert st_ok == 201 and resp_ok["transaction"]["status_flag"] == "NORMAL"

        tx_palsu = copy.deepcopy(self.tx_markup)
        tx_palsu["unit_price"] = 19900  # diubah tanpa tanda tangan ulang!
        st_bad, resp_bad = kirim_transaksi(self.bgn, tx_palsu, broadcast=False)
        print(f"  [PALSU] Ubah unit_price tanpa sign ulang -> HTTP {st_bad} | {resp_bad['message']}")
        assert st_bad == 400 and "INVALID SIGNATURE" in resp_bad["message"]

        st_anom, resp_anom = kirim_transaksi(self.bgn, self.tx_markup, broadcast=True)
        print(f"  [AUDIT] Kirim {self.tx_markup['tx_id']} (Rp16.500) -> HTTP {st_anom} | flag={resp_anom['transaction']['status_flag']}")
        assert st_anom == 201 and resp_anom["transaction"]["status_flag"] == "ANOMALY_PRICE"

        print("[PASS] Checkpoint #3: Transaksi sah diterima (201), transaksi palsu ditolak (400 INVALID SIGNATURE).")
        self.hasil_cp[3] = "PASS"

    # ------------------------------------------------------------------ #4
    def cp4_pool(self):
        banner(4, "Status Transaction Pool (Pending)")
        st, resp = kirim_get(f"{self.bgn}/pool")
        assert st == 200
        print(f"  Pool NODE-BGN : {resp['count']} transaksi pending | Pool [BGN, AUD, DAE] = {self._pool_semua()}")
        for tx in resp["transactions"]:
            print(f"    - {tx['tx_id']} | {tx['tx_type']:8s} | {tx['item_name']} | Rp{tx['unit_price']:,.0f} | flag={tx['status_flag']}")
        assert resp["count"] >= 2
        print("[PASS] Checkpoint #4: Daftar transaksi pending tampil di Transaction Pool.")
        self.hasil_cp[4] = "PASS"

    # ------------------------------------------------------------------ #5
    def cp5_block_candidate(self):
        banner(5, "Pembentukan Block Candidate dari Pool")
        _, chain_resp = kirim_get(f"{self.bgn}/chain")
        _, pool_resp = kirim_get(f"{self.bgn}/pool")
        ujung = chain_resp["chain"][-1]
        print(f"  Kandidat Index   : #{ujung['index'] + 1}")
        print(f"  Previous Hash    : {ujung['hash']}")
        print(f"  Jumlah TX di Pool: {pool_resp['count']} transaksi siap dimasukkan ke blok")
        assert pool_resp["count"] > 0
        print("[PASS] Checkpoint #5: Block candidate siap ditambang dari pool.")
        self.hasil_cp[5] = "PASS"

    # ------------------------------------------------------------------ #6
    def cp6_proof_of_work(self):
        banner(6, "Proof of Work (Mining Blok #1 di NODE-BGN)")
        st, resp = kirim_post(f"{self.bgn}/mine", {"broadcast": True}, timeout=60)
        assert st == 200 and resp.get("success") is True
        self.last_mine = resp
        blok = resp["block"]
        diff = blok["metadata"]["difficulty"]
        print(f"  Target Difficulty : {diff} ('{'0' * diff}')")
        print(f"  Nonce Ditemukan   : {blok['nonce']:,} ({resp['attempts']:,} percobaan)")
        print(f"  Waktu Mining      : {resp['mining_time_sec']} detik")
        print(f"  Hash Akhir        : {blok['hash']}")
        assert blok["hash"].startswith("0" * diff)
        print("[PASS] Checkpoint #6: Proof of Work selesai dan hash memenuhi target difficulty.")
        self.hasil_cp[6] = "PASS"

    # ------------------------------------------------------------------ #7
    def cp7_append_dan_clear_pool(self):
        banner(7, "Append Block ke Chain & Pengosongan Pool")
        _, pool_resp = kirim_get(f"{self.bgn}/pool")
        panjang = self._panjang_semua()
        pools = self._pool_semua()
        print(f"  Panjang Rantai [BGN, AUD, DAE] : {panjang}")
        print(f"  Jumlah Pool    [BGN, AUD, DAE] : {pools}")
        assert panjang[0] >= 2 and pool_resp["count"] == 0
        print("[PASS] Checkpoint #7: Blok ditambahkan ke chain dan pool NODE-BGN kembali 0.")
        self.hasil_cp[7] = "PASS"

    # ------------------------------------------------------------------ #8
    def cp8_validasi_rantai(self):
        banner(8, "Validasi Integritas Seluruh Blockchain")
        for nama, url in zip(("NODE-BGN", "NODE-AUDITOR", "NODE-DAERAH"), self.urls):
            st, resp = kirim_get(f"{url}/validate")
            assert st == 200 and resp["valid"] is True
            print(f"  {nama:12s} -> CHAIN VALID: {resp['valid']} ({resp['detail']})")
        print("[PASS] Checkpoint #8: Seluruh rantai pada 3 node berstatus VALID.")
        self.hasil_cp[8] = "PASS"

    # ------------------------------------------------------------------ #9
    def cp9_deteksi_manipulasi(self):
        self._pastikan_transaksi_dibuat()
        banner(9, "Transaksi RECEIVED (DISCREPANCY) & Deteksi Manipulasi Blok Lama")

        nota_terima = os.path.join(OFFCHAIN_DIR, "berita_acara_terima_sppg01.txt")
        rep_terima = simpan_dan_replikasi(nota_terima)
        self.tx_received = self.sppg.buat_transaksi(
            tx_id=f"{self.prefix_id}_recv_01",
            tx_type="RECEIVED",
            batch_id="BATCH-PALU-001",
            sppg_id="SPPG-01-PALU",
            item_name="Beras Medium",
            quantity=92.0,
            unit="kg",
            unit_price=13500,
            doc_hash=rep_terima["doc_hash"],
            prev_tx_id=self.tx_normal["tx_id"],
        )
        st_rx, resp_rx = kirim_transaksi(self.bgn, self.tx_received, broadcast=True)
        print(f"  Transaksi RECEIVED 92 kg -> HTTP {st_rx} | flag={resp_rx['transaction']['status_flag']}")
        assert st_rx == 201 and resp_rx["transaction"]["status_flag"] == "DISCREPANCY:-8.0kg"

        st_m, resp_m = kirim_post(f"{self.bgn}/mine", {"broadcast": True}, timeout=60)
        assert st_m == 200
        print(f"  Blok #{resp_m['block']['index']} ditambang (hash={resp_m['block']['hash'][:20]}...)")

        print("  Memanipulasi Blok #1 pada NODE-BGN (unit_price diubah paksa ke 999999) ...")
        st_t, _ = kirim_post(f"{self.bgn}/debug/tamper", {"index": 1, "field": "unit_price", "value": 999999})
        assert st_t == 200

        _, val_rusak = kirim_get(f"{self.bgn}/validate")
        print(f"  Validasi NODE-BGN pasca manipulasi -> valid={val_rusak['valid']} | blok rusak=#{val_rusak['index_rusak']}")
        print(f"  Alasan : {val_rusak['alasan']} | {val_rusak['detail']}")
        assert val_rusak["valid"] is False and val_rusak["index_rusak"] == 1
        print("[PASS] Checkpoint #9: Manipulasi Blok #1 terdeteksi secara otomatis oleh /validate.")
        self.hasil_cp[9] = "PASS"

    # ------------------------------------------------------------------ #10
    def cp10_broadcast_dan_longest_chain(self):
        self._pastikan_identitas()
        banner(10, "Pemulihan, Broadcast 3 Node & Longest-Chain Rule")

        # (a) Pulihkan NODE-BGN yang sebelumnya dimanipulasi lewat /nodes/resolve
        _, res_pulih = kirim_get(f"{self.bgn}/nodes/resolve")
        _, val_pulih = kirim_get(f"{self.bgn}/validate")
        print(f"  (a) Pemulihan NODE-BGN via resolve -> replaced={res_pulih['replaced']} | valid={val_pulih['valid']}")
        assert val_pulih["valid"] is True

        # (b) Mine blok baru di NODE-BGN + broadcast ke AUDITOR & DAERAH
        tx_sync = self.supplier.buat_transaksi(
            tx_id=f"{self.prefix_id}_sync_01",
            tx_type="SHIPPED",
            batch_id="BATCH-PALU-003",
            sppg_id="SPPG-01-PALU",
            item_name="Telur Ayam Ras",
            quantity=30.0,
            unit="kg",
            unit_price=29000,
            doc_hash=self.tx_normal["doc_hash"] if self.tx_normal else "a" * 64,
        )
        kirim_transaksi(self.bgn, tx_sync, broadcast=False)
        st_m, resp_m = kirim_post(f"{self.bgn}/mine", {"broadcast": True}, timeout=60)
        assert st_m == 200
        tips_b = [kirim_get(f"{u}/chain")[1]["chain"][-1]["hash"] for u in self.urls]
        print(f"  (b) Broadcast Blok #{resp_m['block']['index']} -> panjang={self._panjang_semua()} | tip identik={len(set(tips_b)) == 1}")
        assert len(set(tips_b)) == 1

        # (c) Skenario singkat longest-chain rule: AUDITOR menambang 2 blok tanpa broadcast
        print("  (c) Uji Longest-Chain: NODE-AUDITOR menambang 2 blok tanpa broadcast ...")
        for i in (1, 2):
            tx_lc = self.supplier.buat_transaksi(
                tx_id=f"{self.prefix_id}_lc_{i}",
                tx_type="SHIPPED",
                batch_id=f"BATCH-LC-{i}",
                sppg_id="SPPG-01-PALU",
                item_name="Susu UHT",
                quantity=100.0,
                unit="kotak",
                unit_price=6000,
                doc_hash="b" * 64,
            )
            kirim_transaksi(self.auditor, tx_lc, broadcast=False)
            kirim_post(f"{self.auditor}/mine", {"broadcast": False}, timeout=60)

        print(f"      Sebelum resolve -> panjang [BGN, AUD, DAE] = {self._panjang_semua()}")
        for u in (self.bgn, self.daerah):
            kirim_get(f"{u}/nodes/resolve")
        panjang_akhir = self._panjang_semua()
        tips_akhir = [kirim_get(f"{u}/chain")[1]["chain"][-1]["hash"] for u in self.urls]
        print(f"      Setelah resolve -> panjang [BGN, AUD, DAE] = {panjang_akhir} | tip identik={len(set(tips_akhir)) == 1}")
        assert len(set(panjang_akhir)) == 1 and len(set(tips_akhir)) == 1

        print("[PASS] Checkpoint #10: Broadcast 3 node & longest-chain rule berhasil konsisten.")
        self.hasil_cp[10] = "PASS"

    # ------------------------------------------------------------------ #11
    def cp11_tolak_blok_non_pow(self):
        self._pastikan_identitas()
        banner(11, "Penolakan Blok Tidak Sah (Non-PoW)")

        _, chain_sebelum = kirim_get(f"{self.daerah}/chain")
        panjang_awal = chain_sebelum["length"]
        ujung = chain_sebelum["chain"][-1]

        tx_fake = self.supplier.buat_transaksi(
            tx_id=f"{self.prefix_id}_fake_pow",
            tx_type="SHIPPED",
            batch_id="BATCH-SERANGAN",
            sppg_id="SPPG-01-PALU",
            item_name="Beras Medium",
            quantity=10.0,
            unit="kg",
            unit_price=13500,
            doc_hash="c" * 64,
        )
        blok_non_pow = {
            "index": ujung["index"] + 1,
            "timestamp": round(time.time(), 3),
            "transactions": [tx_fake],
            "metadata": {
                "validator_node": "NODE-BGN",
                "validator_public_key": ujung["metadata"].get("validator_public_key", ""),
                "authority_signature": "00" * 32,
                "difficulty": 4,
                "mining_time_sec": 0.0,
            },
            "previous_hash": ujung["hash"],
            "nonce": 0,
        }
        blok_non_pow["hash"] = hitung_hash(blok_non_pow)

        st, resp = kirim_post(
            f"{self.daerah}/blocks/receive",
            {"block": blok_non_pow, "sender": "penyerang-non-pow"},
        )
        _, chain_sesudah = kirim_get(f"{self.daerah}/chain")
        print(f"  Kirim blok nonce=0 (hash={blok_non_pow['hash'][:16]}...) ke NODE-DAERAH:")
        print(f"  Respons         : HTTP {st} | code={resp.get('code')} | {resp.get('message')}")
        print(f"  Panjang chain   : sebelum={panjang_awal} -> sesudah={chain_sesudah['length']} (tidak berubah)")
        assert st == 400 and resp.get("code") == "INVALID POW"
        assert chain_sesudah["length"] == panjang_awal

        print("[PASS] Checkpoint #11: Blok non-PoW ditolak dengan HTTP 400 INVALID POW.")
        self.hasil_cp[11] = "PASS"

    def run_all(self):
        langkah = [
            self.cp1_identitas,
            self.cp2_buat_dan_sign_tx,
            self.cp3_verifikasi_signature,
            self.cp4_pool,
            self.cp5_block_candidate,
            self.cp6_proof_of_work,
            self.cp7_append_dan_clear_pool,
            self.cp8_validasi_rantai,
            self.cp9_deteksi_manipulasi,
            self.cp10_broadcast_dan_longest_chain,
            self.cp11_tolak_blok_non_pow,
        ]
        for fn in langkah:
            fn()

        print("\n" + "=" * 78)
        print("RINGKASAN HASIL DEMO CM3 (CHECKPOINT #1 - #11)")
        print("=" * 78)
        for no in range(1, 12):
            print(f"  Checkpoint #{no:2d} : {self.hasil_cp.get(no, 'SKIPPED')}")
        print(f"  Panjang Rantai [BGN, AUD, DAE] = {self._panjang_semua()}")
        print(f"  Web Explorer                   = {self.bgn}/explorer")


def jalankan_checkpoint_12_lan(local_node, lan_peer):
    """Bonus Checkpoint #12: Uji broadcast & sinkronisasi lintas 2 laptop via IP LAN."""
    banner(12, "Bonus - Sinkronisasi Real-Time Lintas 2 Laptop (LAN)")
    local_node = local_node.rstrip("/")
    lan_peer = lan_peer.rstrip("/")
    print(f"  Node Laptop A (lokal) : {local_node}")
    print(f"  Node Laptop B (LAN)   : {lan_peer}")

    st_a, health_a = kirim_get(f"{local_node}/health")
    st_b, health_b = kirim_get(f"{lan_peer}/health")
    if st_a != 200 or st_b != 200:
        print(f"[GAGAL] Pastikan kedua node aktif (Laptop A={st_a}, Laptop B={st_b}).")
        return False

    daftarkan_peer(local_node, [lan_peer])
    daftarkan_peer(lan_peer, [local_node])

    w = Wallet("SUPPLIER-LAN", role="SUPPLIER")
    daftarkan_identitas(local_node, w.info_publik())
    daftarkan_identitas(lan_peer, w.info_publik())

    tx = w.buat_transaksi(
        tx_id=f"tx_lan_{int(time.time())}",
        tx_type="SHIPPED",
        batch_id="BATCH-LAN-001",
        sppg_id="SPPG-01-PALU",
        item_name="Beras Medium",
        quantity=100.0,
        unit="kg",
        unit_price=13500,
        doc_hash="d" * 64,
    )
    kirim_transaksi(local_node, tx, broadcast=False)
    st_m, resp_m = kirim_post(f"{local_node}/mine", {"broadcast": True}, timeout=60)
    assert st_m == 200
    kirim_get(f"{lan_peer}/nodes/resolve")

    _, ca = kirim_get(f"{local_node}/chain")
    _, cb = kirim_get(f"{lan_peer}/chain")
    tip_a = ca["chain"][-1]["hash"]
    tip_b = cb["chain"][-1]["hash"]
    print(f"  Laptop A: length={ca['length']} | tip={tip_a[:24]}...")
    print(f"  Laptop B: length={cb['length']} | tip={tip_b[:24]}...")
    if ca["length"] == cb["length"] and tip_a == tip_b:
        print("[PASS] Checkpoint #12: Sinkronisasi lintas 2 laptop berhasil identik!")
        return True
    print("[GAGAL] Rantai Laptop A dan Laptop B belum identik.")
    return False


def menu_interaktif(runner):
    daftar = {
        "1": ("Identitas Aktor MBG (Wallet + Registrasi)", runner.cp1_identitas),
        "2": ("Buat & Sign Transaksi SHIPPED + doc_hash", runner.cp2_buat_dan_sign_tx),
        "3": ("Verifikasi Signature & Tolak Transaksi Palsu", runner.cp3_verifikasi_signature),
        "4": ("Lihat Status Transaction Pool", runner.cp4_pool),
        "5": ("Lihat Block Candidate dari Pool", runner.cp5_block_candidate),
        "6": ("Jalankan Proof of Work (Mine Blok)", runner.cp6_proof_of_work),
        "7": ("Cek Append Block & Clear Pool", runner.cp7_append_dan_clear_pool),
        "8": ("Validasi Seluruh Blockchain", runner.cp8_validasi_rantai),
        "9": ("Transaksi RECEIVED (DISCREPANCY) & Manipulasi Blok Lama", runner.cp9_deteksi_manipulasi),
        "10": ("Broadcast 3 Node & Longest-Chain Rule", runner.cp10_broadcast_dan_longest_chain),
        "11": ("Tolak Blok Non-PoW (HTTP 400 INVALID POW)", runner.cp11_tolak_blok_non_pow),
    }
    while True:
        print("\n" + "-" * 78)
        print("MENU INTERAKTIF DEMO CM3 - BLOCKCHAIN PENGADAAN MBG")
        print("-" * 78)
        for k, (label, _) in daftar.items():
            st = runner.hasil_cp.get(int(k), "-")
            print(f"  [{k:>2}] {label:<58} ({st})")
        print("  [12] Bonus: Uji Sinkronisasi Lintas 2 Laptop (masukkan IP LAN)")
        print("  [ A] Jalankan Semua Checkpoint #1 - #11 Otomatis")
        print("  [ 0] Keluar")
        pilihan = input("\nPilih menu: ").strip().upper()
        if pilihan == "0":
            break
        elif pilihan == "A":
            runner.run_all()
        elif pilihan == "12":
            peer = input("Masukkan URL node Laptop B (misal http://192.168.1.15:5003): ").strip()
            if peer:
                jalankan_checkpoint_12_lan(runner.bgn, peer)
        elif pilihan in daftar:
            try:
                daftar[pilihan][1]()
            except AssertionError as exc:
                print(f"[GAGAL] AssertionError: {exc}")
            except Exception as exc:
                print(f"[ERROR] {exc}")
        else:
            print("Pilihan tidak dikenal.")


def main():
    ap = argparse.ArgumentParser(description="CLI Demo 11+1 Checkpoint Blockchain MBG (CM3)")
    ap.add_argument("--run-all", action="store_true", help="Jalankan Checkpoint #1 s/d #11 otomatis")
    ap.add_argument("--nodes", nargs=3, default=None, help="URL 3 node aktif (BGN AUDITOR DAERAH)")
    ap.add_argument("--difficulty", type=int, default=4, help="Difficulty saat menyalakan node lokal")
    ap.add_argument("--lan-peer", default=None, help="URL node peer Laptop B untuk Checkpoint #12")
    ap.add_argument("--local-node", default="http://127.0.0.1:5001", help="URL node Laptop A untuk Checkpoint #12")
    args = ap.parse_args()

    if args.lan_peer:
        ok = jalankan_checkpoint_12_lan(args.local_node, args.lan_peer)
        sys.exit(0 if ok else 1)

    servers = []
    if args.nodes:
        urls = args.nodes
        for i, u in enumerate(urls):
            peers = [p for j, p in enumerate(urls) if j != i]
            daftarkan_peer(u, peers)
    else:
        urls, servers = nyalakan_3_node_lokal(difficulty=args.difficulty)

    runner = DemoRunner(urls)
    try:
        if args.run_all:
            runner.run_all()
        else:
            menu_interaktif(runner)
    finally:
        for srv in servers:
            srv.shutdown()


if __name__ == "__main__":
    main()
