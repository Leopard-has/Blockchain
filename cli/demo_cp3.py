"""
cli/demo_cp3.py - Verifikasi Otomatis 12 Checkpoint Demo Final Project (Sub-CPMK 6 / CP3).

Menyalakan 3 node blockchain lokal + Aplikasi Web CRUD Flask + SQLite sementara,
lalu mengeksekusi seluruh 12 checkpoint Final Project secara berurutan.

Penggunaan:
  python cli/demo_cp3.py
"""
import os
import sys
import tempfile
import threading
import time

import requests
from werkzeug.serving import make_server

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from network.node_server import buat_app
from webapp.app import buat_web_app
from webapp.db import clear_db, get_record, list_records


def banner(no, judul):
    print("\n" + "=" * 78)
    print(f"=== FINAL PROJECT CHECKPOINT #{no:02d}: {judul.upper()} ===")
    print("=" * 78)


def main():
    ports = (5601, 5602, 5603)
    nama = ("NODE-BGN", "NODE-AUDITOR", "NODE-DAERAH")
    urls = [f"http://127.0.0.1:{p}" for p in ports]
    servers = []

    for nid, port in zip(nama, ports):
        self_url = f"http://127.0.0.1:{port}"
        peers = [u for u in urls if u != self_url]
        app_node = buat_app(node_id=nid, difficulty=4, peers=peers, self_url=self_url)
        srv = make_server("127.0.0.1", port, app_node, threaded=True)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        servers.append(srv)
    time.sleep(0.3)

    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = os.path.join(tmpdir, "demo_cp3.db")
        web_app = buat_web_app(node_url=urls[0], peer_urls=urls[1:], db_path=db_path, simpan_wallet=False)
        client = web_app.test_client()
        bgn, auditor, daerah = urls

        try:
            # CP #1
            banner(1, "Jaringan 3 Node Aktif (Genesis Identik) & Web Terhubung")
            gen = [requests.get(f"{u}/chain", timeout=5).json()["chain"][0]["hash"] for u in urls]
            print(f"  Genesis Hash 3 Node Identik? {len(set(gen)) == 1} ({gen[0][:24]}...)")
            assert len(set(gen)) == 1
            assert client.get("/").status_code == 200
            print("[PASS] Checkpoint #1")

            # CP #6 (deploy dulu sebelum CRUD)
            banner(6, "Smart Contract Dideploy & Dieksekusi On-Chain")
            r_dep = client.post("/contract/deploy", follow_redirects=True)
            assert r_dep.status_code == 200 and b"SC-MBG-" in r_dep.data
            sc_list = requests.get(f"{bgn}/contracts", timeout=5).json()["contracts"]
            print(f"  Contract Address : {sc_list[0]['contract_address']} (Blok #{sc_list[0]['deploy_block']})")
            print("[PASS] Checkpoint #6 (Deploy)")

            # CP #2
            banner(2, "Create Data lewat Form Web -> Pool -> PoW -> Block")
            r_c = client.post(
                "/create",
                data={
                    "batch_id": "BATCH-FP-001",
                    "sppg_id": "SPPG-01-PALU",
                    "item_name": "Beras Medium",
                    "quantity": "100",
                    "unit_price": "13500",
                    "notes": "Pengiriman awal MBG",
                },
                follow_redirects=True,
            )
            assert r_c.status_code == 200 and b"BATCH-FP-001" in r_c.data
            rec = get_record(db_path, "BATCH-FP-001")
            print(f"  Tercatat di Blok #{rec['last_block_index']} | flag={rec['status_flag']}")
            print("[PASS] Checkpoint #2")

            # CP #3
            banner(3, "Read Data di Web (SQLite + Nomor Blok)")
            r_list = client.get("/")
            assert b"BATCH-FP-001" in r_list.data and b"Blok #2" in r_list.data
            print(f"  Daftar aktif SQLite: {len(list_records(db_path, 'ACTIVE'))} item (BATCH-FP-001 @ Blok #{rec['last_block_index']})")
            print("[PASS] Checkpoint #3")

            # CP #4
            banner(4, "Update Data -> Block Baru & Riwayat Nilai Lama vs Baru")
            r_u = client.post(
                "/edit/BATCH-FP-001",
                data={
                    "sppg_id": "SPPG-01-PALU",
                    "quantity": "100",
                    "unit_price": "14200",
                    "received_qty": "92",
                    "notes": "Terima aktual 92 kg di SPPG",
                },
                follow_redirects=True,
            )
            assert r_u.status_code == 200 and b"13,500" in r_u.data and b"14,200" in r_u.data
            rec_u = get_record(db_path, "BATCH-FP-001")
            print(f"  Updated di Blok #{rec_u['last_block_index']} | harga Rp13.500 -> Rp14.200 | flag={rec_u['status_flag']}")
            print("[PASS] Checkpoint #4")

            # CP #5
            banner(5, "Soft Delete -> Hilang dari Daftar Aktif, Jejak Tetap di Chain")
            r_d = client.post("/delete/BATCH-FP-001", data={"reason": "Ditutup pasca audit"}, follow_redirects=True)
            assert r_d.status_code == 200
            assert len(list_records(db_path, "ACTIVE")) == 0
            assert len(list_records(db_path, "DELETED")) == 1
            print("  Daftar aktif=0, arsip soft-delete=1 (blok tidak dihapus).")
            print("[PASS] Checkpoint #5")

            # CP #7
            banner(7, "Aturan Bisnis Diatur Smart Contract (Tolak Pelanggaran & Tanpa Blok)")
            len_before = requests.get(f"{bgn}/chain", timeout=5).json()["length"]
            r_rej = client.post(
                "/create",
                data={
                    "batch_id": "BATCH-REJECT-01",
                    "sppg_id": "SPPG-01-PALU",
                    "item_name": "Beras Medium",
                    "quantity": "50",
                    "unit_price": "25000",  # > +50% HET
                },
            )
            len_after = requests.get(f"{bgn}/chain", timeout=5).json()["length"]
            assert r_rej.status_code == 400 and b"CONTRACT REJECT" in r_rej.data
            assert len_before == len_after
            print(f"  Harga Rp25.000 (> +50% HET) DITOLAK (HTTP 400) | panjang chain tetap {len_after}")
            print("[PASS] Checkpoint #7")

            # CP #8
            banner(8, "Verifikasi Chain Lewat Menu Aplikasi")
            r_val = client.get("/integrity")
            assert b"CHAIN VALID" in r_val.data
            print("  Menu Integritas melaporkan: CHAIN VALID")
            print("[PASS] Checkpoint #8")

            # CP #9
            banner(9, "Manipulasi Data Blok Lama -> Terdeteksi Beserta Indeks Blok Rusak")
            r_tmp = client.post("/integrity/tamper", data={"index": "2"}, follow_redirects=True)
            assert b"CHAIN TIDAK VALID" in r_tmp.data and b"BLOK RUSAK #2" in r_tmp.data
            print("  Manipulasi Blok #2 terdeteksi: CHAIN TIDAK VALID (BLOK RUSAK #2)")
            print("[PASS] Checkpoint #9")

            # CP #11 (pulihkan lewat resolve + cek sinkronisasi 3 node)
            banner(11, "Sinkronisasi Antar-Node & Pemulihan Lewat Resolve")
            r_res = client.post("/integrity/resolve", follow_redirects=True)
            assert b"CHAIN VALID" in r_res.data
            tips = [requests.get(f"{u}/chain", timeout=5).json()["chain"][-1]["hash"] for u in urls]
            assert len(set(tips)) == 1
            print(f"  3 Node tersinkronisasi identik | tip={tips[0][:24]}...")
            print("[PASS] Checkpoint #11")

            # CP #10
            banner(10, "Membangun Ulang State SQLite dari Chain (Replay)")
            clear_db(db_path)
            print(f"  Setelah dikosongkan -> total record SQLite = {len(list_records(db_path, None))}")
            r_reb = client.post("/integrity/rebuild", follow_redirects=True)
            assert b"Replay berhasil" in r_reb.data
            print(f"  Setelah replay      -> total record SQLite = {len(list_records(db_path, None))}")
            assert get_record(db_path, "BATCH-FP-001") is not None
            print("[PASS] Checkpoint #10")

            # CP #12
            banner(12, "Penolakan Blok Tidak Sah (Non-PoW)")
            r_inv = client.post("/integrity/test-invalid-block", follow_redirects=True)
            assert b"HTTP 400" in r_inv.data and b"INVALID POW" in r_inv.data
            print("  Blok non-PoW ditolak node: HTTP 400 INVALID POW")
            print("[PASS] Checkpoint #12")

            print("\n" + "=" * 78)
            print("SELURUH 12 CHECKPOINT FINAL PROJECT (CP3) LULUS 100%!")
            print("=" * 78)
        finally:
            for srv in servers:
                srv.shutdown()


if __name__ == "__main__":
    main()
