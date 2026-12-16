"""Integration test 3 node Flask: broadcast, fork & longest-chain, reject non-PoW, audit & explorer."""
import copy
import threading
import time

import pytest
import requests
from werkzeug.serving import make_server

from core.block import hitung_hash
from core.wallet import Wallet
from network.node_server import buat_app


@pytest.fixture
def jaringan_3_node():
    ports = (5401, 5402, 5403)
    nama = ("NODE-BGN", "NODE-AUDITOR", "NODE-DAERAH")
    urls = [f"http://127.0.0.1:{p}" for p in ports]
    servers = []
    for nid, port in zip(nama, ports):
        self_url = f"http://127.0.0.1:{port}"
        peers = [u for u in urls if u != self_url]
        app = buat_app(node_id=nid, difficulty=3, peers=peers, self_url=self_url)
        srv = make_server("127.0.0.1", port, app, threaded=True)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        servers.append(srv)
    time.sleep(0.25)
    yield urls
    for srv in servers:
        srv.shutdown()


def test_sinkronisasi_broadcast_fork_dan_reject_non_pow(jaringan_3_node):
    bgn, auditor, daerah = jaringan_3_node
    sup = Wallet("SUP-NET", role="SUPPLIER", simpan_file=False)
    sppg = Wallet("SPPG-NET", role="SPPG", simpan_file=False)

    # 1. Register identitas & cek /explorer
    for u in jaringan_3_node:
        r = requests.post(f"{u}/identities/register", json=sup.info_publik(), timeout=5)
        assert r.status_code == 201
    exp = requests.get(f"{bgn}/explorer", timeout=5)
    assert exp.status_code == 200
    assert "MBG Blockchain Explorer" in exp.text

    # 2. Transaksi sah diterima & transaksi palsu ditolak 400
    tx1 = sup.buat_transaksi(
        "tx_net_1", "SHIPPED", "BATCH-N1", "SPPG-01",
        "Beras Medium", 100.0, "kg", 16500, "f" * 64,
    )
    tx_palsu = copy.deepcopy(tx1)
    tx_palsu["unit_price"] = 12000
    r_bad = requests.post(f"{bgn}/transactions/new", json={"transaction": tx_palsu}, timeout=5)
    assert r_bad.status_code == 400

    r_ok = requests.post(f"{bgn}/transactions/new", json={"transaction": tx1, "broadcast": True}, timeout=5)
    assert r_ok.status_code == 201
    assert r_ok.json()["transaction"]["status_flag"] == "ANOMALY_PRICE"

    # 3. Mine di NODE-BGN + broadcast otomatis ke AUDITOR & DAERAH
    r_mine = requests.post(f"{bgn}/mine", json={"broadcast": True}, timeout=30)
    assert r_mine.status_code == 200
    tips = [requests.get(f"{u}/chain", timeout=5).json()["chain"][-1]["hash"] for u in jaringan_3_node]
    assert len(set(tips)) == 1

    # 4. Audit anomali & verify-doc
    r_anom = requests.get(f"{auditor}/audit/anomalies", timeout=5).json()
    assert r_anom["count"] == 1
    r_doc = requests.post(
        f"{auditor}/audit/verify-doc",
        json={"tx_id": "tx_net_1", "doc_hash": "f" * 64},
        timeout=5,
    ).json()
    assert r_doc["match"] is True

    # 5. Simulasi fork: BGN mine 1 blok tanpa broadcast, AUDITOR mine 2 blok tanpa broadcast
    tx_f1 = sup.buat_transaksi("tx_f1", "SHIPPED", "BF1", "SPPG-01", "Susu UHT", 20.0, "kotak", 6000, "1" * 64)
    requests.post(f"{bgn}/transactions/new", json={"transaction": tx_f1, "broadcast": False}, timeout=5)
    requests.post(f"{bgn}/mine", json={"broadcast": False}, timeout=30)

    for idx in (1, 2):
        tx_a = sup.buat_transaksi(f"tx_fa_{idx}", "SHIPPED", f"BFA{idx}", "SPPG-01", "Susu UHT", 20.0, "kotak", 6000, "2" * 64)
        requests.post(f"{auditor}/transactions/new", json={"transaction": tx_a, "broadcast": False}, timeout=5)
        requests.post(f"{auditor}/mine", json={"broadcast": False}, timeout=30)

    # Resolve semua node -> panjang harus seragam 4 blok (milik AUDITOR)
    for u in (bgn, daerah):
        res = requests.get(f"{u}/nodes/resolve", timeout=10).json()
        assert res["replaced"] is True
        assert res["length"] == 4

    tips2 = [requests.get(f"{u}/chain", timeout=5).json()["chain"][-1]["hash"] for u in jaringan_3_node]
    assert len(set(tips2)) == 1

    # 6. Tolak blok non-PoW
    ujung = requests.get(f"{daerah}/chain", timeout=5).json()["chain"][-1]
    tx_rec = sppg.buat_transaksi(
        "tx_fake_pow", "RECEIVED", "BATCH-N1", "SPPG-01",
        "Beras Medium", 95.0, "kg", 16500, "9" * 64, prev_tx_id="tx_net_1",
    )
    blok_non_pow = {
        "index": ujung["index"] + 1,
        "timestamp": round(time.time(), 3),
        "transactions": [tx_rec],
        "metadata": {
            "validator_node": "NODE-BGN",
            "validator_public_key": "",
            "authority_signature": "",
            "difficulty": 3,
            "mining_time_sec": 0.0,
        },
        "previous_hash": ujung["hash"],
        "nonce": 0,
    }
    blok_non_pow["hash"] = hitung_hash(blok_non_pow)
    r_rej = requests.post(f"{daerah}/blocks/receive", json={"block": blok_non_pow}, timeout=5)
    assert r_rej.status_code == 400
    assert r_rej.json()["code"] == "INVALID POW"
