"""Integration & unit tests Final Project (CP3): Smart Contract + Web CRUD Flask + SQLite Replay + 3 Node."""
import threading
import time

import pytest
import requests
from werkzeug.serving import make_server

from network.node_server import buat_app
from webapp.app import buat_web_app
from webapp.db import clear_db, get_record, list_records


@pytest.fixture
def lingkungan_final_project(tmp_path):
    """Nyalakan 3 node blockchain lokal + aplikasi Web CRUD Flask dengan SQLite sementara."""
    ports = (5501, 5502, 5503)
    nama = ("NODE-BGN", "NODE-AUDITOR", "NODE-DAERAH")
    urls = [f"http://127.0.0.1:{p}" for p in ports]
    servers = []
    for nid, port in zip(nama, ports):
        self_url = f"http://127.0.0.1:{port}"
        peers = [u for u in urls if u != self_url]
        app_node = buat_app(node_id=nid, difficulty=3, peers=peers, self_url=self_url)
        srv = make_server("127.0.0.1", port, app_node, threaded=True)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        servers.append(srv)
    time.sleep(0.25)

    db_path = str(tmp_path / "test_mbg.db")
    web_app = buat_web_app(
        node_url=urls[0],
        peer_urls=urls[1:],
        db_path=db_path,
        simpan_wallet=False,
    )
    web_app.config["TESTING"] = True
    yield web_app.test_client(), urls, db_path

    for srv in servers:
        srv.shutdown()


def test_12_checkpoint_final_project(lingkungan_final_project):
    client, urls, db_path = lingkungan_final_project
    bgn, auditor, daerah = urls

    # CP #1: Minimal 2-3 node aktif dengan Genesis identik, web terhubung ke node utama
    genesis_hashes = [requests.get(f"{u}/chain", timeout=5).json()["chain"][0]["hash"] for u in urls]
    assert len(set(genesis_hashes)) == 1
    r_home = client.get("/")
    assert r_home.status_code == 200
    assert b"NODE-BGN" in r_home.data

    # CP #6: Deploy Smart Contract via Web -> tercatat di Blok #1 & alamat SC-MBG-... tampil
    r_dep = client.post("/contract/deploy", follow_redirects=True)
    assert r_dep.status_code == 200
    assert b"SC-MBG-" in r_dep.data
    assert requests.get(f"{bgn}/chain", timeout=5).json()["length"] == 2

    # CP #2 & #3: Create data lewat form web -> masuk pool -> PoW -> Blok #2 -> tampil di Read (SQLite)
    r_create = client.post(
        "/create",
        data={
            "batch_id": "BATCH-WEB-01",
            "sppg_id": "SPPG-01-PALU",
            "item_name": "Beras Medium",
            "quantity": "100",
            "unit_price": "13500",
            "notes": "Kirim beras tahap 1",
        },
        follow_redirects=True,
    )
    assert r_create.status_code == 200
    assert b"BATCH-WEB-01" in r_create.data
    assert b"Blok #2" in r_create.data
    rec = get_record(db_path, "BATCH-WEB-01")
    assert rec is not None and rec["last_block_index"] == 2 and rec["status"] == "ACTIVE"

    # CP #7: Aturan bisnis diatur contract -> harga ekstrem > +50% HET DITOLAK & TIDAK membuat blok!
    panjang_sebelum = requests.get(f"{bgn}/chain", timeout=5).json()["length"]
    r_tolak = client.post(
        "/create",
        data={
            "batch_id": "BATCH-ILEGAL-99",
            "sppg_id": "SPPG-01-PALU",
            "item_name": "Beras Medium",
            "quantity": "50",
            "unit_price": "25000",  # > +50% HET Rp13.500 (maks Rp20.250)
            "notes": "Percobaan mark-up ekstrem",
        },
    )
    assert r_tolak.status_code == 400
    assert b"CONTRACT REJECT" in r_tolak.data
    assert requests.get(f"{bgn}/chain", timeout=5).json()["length"] == panjang_sebelum
    assert get_record(db_path, "BATCH-ILEGAL-99") is None

    # CP #4: Update data -> Blok #3 baru terbentuk; halaman riwayat menampilkan nilai lama & baru
    r_upd = client.post(
        "/edit/BATCH-WEB-01",
        data={
            "sppg_id": "SPPG-01-PALU",
            "quantity": "100",
            "unit_price": "14000",
            "received_qty": "92",
            "notes": "Diterima 92 kg di SPPG",
        },
        follow_redirects=True,
    )
    assert r_upd.status_code == 200
    assert b"13,500" in r_upd.data  # nilai lama masih terlihat di riwayat
    assert b"14,000" in r_upd.data  # nilai baru terlihat
    assert b"DISCREPANCY:-8.0kg" in r_upd.data
    assert get_record(db_path, "BATCH-WEB-01")["last_block_index"] == 3

    # CP #5: Soft Delete -> hilang dari daftar aktif, jejak tetap ada di rantai sebagai DELETED
    r_del = client.post("/delete/BATCH-WEB-01", data={"reason": "Selesai audit"}, follow_redirects=True)
    assert r_del.status_code == 200
    assert len(list_records(db_path, status="ACTIVE")) == 0
    assert len(list_records(db_path, status="DELETED")) == 1

    # CP #7 (tambahan): Update terhadap data DELETED WAJIB ditolak contract!
    panjang_pasca_del = requests.get(f"{bgn}/chain", timeout=5).json()["length"]
    r_upd_del = client.post(
        "/edit/BATCH-WEB-01",
        data={"sppg_id": "SPPG-01-PALU", "quantity": "100", "unit_price": "13500", "notes": "Coba ubah"},
    )
    assert r_upd_del.status_code == 400
    assert b"DELETED" in r_upd_del.data
    assert requests.get(f"{bgn}/chain", timeout=5).json()["length"] == panjang_pasca_del

    # CP #10: Kosongkan SQLite -> Rebuild/Replay dari Chain -> data kembali identik!
    clear_db(db_path)
    assert len(list_records(db_path, status=None)) == 0
    r_reb = client.post("/integrity/rebuild", follow_redirects=True)
    assert r_reb.status_code == 200
    assert b"Replay berhasil" in r_reb.data
    assert len(list_records(db_path, status="DELETED")) == 1
    assert get_record(db_path, "BATCH-WEB-01")["status_flag"] == "DISCREPANCY:-8.0kg"

    # CP #8 & #11: Validasi chain & sinkronisasi 3 node identik
    r_int = client.get("/integrity")
    assert r_int.status_code == 200
    assert b"CHAIN VALID" in r_int.data
    tips = [requests.get(f"{u}/chain", timeout=5).json()["chain"][-1]["hash"] for u in urls]
    assert len(set(tips)) == 1

    # CP #9: Tamper blok lama -> verifikasi mendeteksi chain TIDAK VALID + index blok rusak
    r_tamper = client.post("/integrity/tamper", data={"index": "2"}, follow_redirects=True)
    assert r_tamper.status_code == 200
    assert b"CHAIN TIDAK VALID" in r_tamper.data
    assert b"BLOK RUSAK #2" in r_tamper.data

    # CP #11 (pemulihan via resolve dari peer sehat)
    r_res = client.post("/integrity/resolve", follow_redirects=True)
    assert r_res.status_code == 200
    assert b"CHAIN VALID" in r_res.data

    # CP #12: Penolakan blok tidak sah (Non-PoW -> HTTP 400 INVALID POW)
    panjang_akhir = requests.get(f"{bgn}/chain", timeout=5).json()["length"]
    r_bad_blk = client.post("/integrity/test-invalid-block", follow_redirects=True)
    assert r_bad_blk.status_code == 200
    assert b"HTTP 400" in r_bad_blk.data
    assert b"INVALID POW" in r_bad_blk.data
    assert requests.get(f"{bgn}/chain", timeout=5).json()["length"] == panjang_akhir
