"""
experiments/exp1_mbg_transactions.py - Eksperimen 1 CM2: Transaksi Domain MBG pada 3 Node.

Menguji pengiriman transaksi:
  - Normal: Beras Medium 100 kg @ Rp13.500 (sesuai HET) -> status_flag = NORMAL
  - Mark-up harga: Telur Ayam Ras 50 kg @ Rp36.000 (> +15% HET Rp29.000) -> ANOMALY_PRICE
  - Selisih terima: RECEIVED Beras Medium 92 kg (kirim 100 kg) -> DISCREPANCY:-8.0kg

Lalu mining di NODE-BGN, sinkronisasi ke NODE-AUDITOR & NODE-DAERAH via /nodes/resolve,
dan memverifikasi konsistensi panjang chain & hash terakhir di seluruh 3 node.

Penggunaan:
  python experiments/exp1_mbg_transactions.py
  python experiments/exp1_mbg_transactions.py --nodes http://127.0.0.1:5001 http://127.0.0.1:5002 http://127.0.0.1:5003
"""
import argparse
import os
import sys
import threading
import time

import requests
from werkzeug.serving import make_server

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from core.crypto import alamat_dari_public_key, buat_keypair, sha256_file, sign_transaksi
from network.node_server import buat_app


def nyalakan_3_node_lokal(ports=(5101, 5102, 5103), difficulty=4):
    """Jalankan 3 node Flask lokal di background thread untuk pengujian mandiri."""
    nama_nodes = ("NODE-BGN", "NODE-AUDITOR", "NODE-DAERAH")
    urls = [f"http://127.0.0.1:{p}" for p in ports]
    servers = []
    for nid, port in zip(nama_nodes, ports):
        peers = [u for u in urls if not u.endswith(str(port))]
        app = buat_app(node_id=nid, difficulty=difficulty, peers=peers)
        srv = make_server("127.0.0.1", port, app, threaded=True)
        t = threading.Thread(target=srv.serve_forever, daemon=True)
        t.start()
        servers.append(srv)
    time.sleep(0.3)
    return urls, servers


def buat_tx(tx_id, tx_type, priv, pub, role, item, qty, unit, price, doc_hash, prev_tx_id=None):
    tx = {
        "tx_id": tx_id,
        "tx_type": tx_type,
        "prev_tx_id": prev_tx_id,
        "batch_id": "BATCH-PALU-001",
        "sender_address": alamat_dari_public_key(pub),
        "sender_role": role,
        "sppg_id": "SPPG-01-PALU",
        "item_name": item,
        "quantity": qty,
        "unit": unit,
        "unit_price": price,
        "doc_hash": doc_hash,
        "status_flag": "NORMAL",
        "timestamp": round(time.time(), 3),
        "public_key": pub,
    }
    tx["signature"] = sign_transaksi(priv, tx)
    return tx


def main():
    ap = argparse.ArgumentParser(description="Eksperimen 1 CM2 - Transaksi MBG 3 Node")
    ap.add_argument("--nodes", nargs=3, default=None, help="URL 3 node (BGN, AUDITOR, DAERAH)")
    ap.add_argument("--difficulty", type=int, default=4)
    args = ap.parse_args()

    servers = []
    if args.nodes:
        urls = args.nodes
        for i, u in enumerate(urls):
            peers = [p for j, p in enumerate(urls) if j != i]
            requests.post(f"{u}/nodes/register", json={"nodes": peers}, timeout=5)
    else:
        urls, servers = nyalakan_3_node_lokal(difficulty=args.difficulty)

    bgn, auditor, daerah = urls
    print("=" * 78)
    print("EKSPERIMEN 1 (CM2) - TRANSAKSI MBG NORMAL, ANOMALY_PRICE & DISCREPANCY")
    print("=" * 78)
    print(f"Node: BGN={bgn} | AUDITOR={auditor} | DAERAH={daerah}")

    try:
        sup_priv, sup_pub = buat_keypair()
        sppg_priv, sppg_pub = buat_keypair()
        doc1 = sha256_file(os.path.join(ROOT_DIR, "storage", "sample_docs", "nota_pengiriman_batch001.txt"))
        doc2 = sha256_file(os.path.join(ROOT_DIR, "storage", "sample_docs", "berita_acara_terima_sppg01.txt"))

        # 1. Kirim transaksi normal & transaksi mark-up harga ke NODE-BGN
        tx_normal = buat_tx("tx_exp1_001", "SHIPPED", sup_priv, sup_pub, "SUPPLIER", "Beras Medium", 100.0, "kg", 13500, doc1)
        tx_markup = buat_tx("tx_exp1_002", "SHIPPED", sup_priv, sup_pub, "SUPPLIER", "Telur Ayam Ras", 50.0, "kg", 36000, doc1)

        r1 = requests.post(f"{bgn}/transactions/new", json=tx_normal, timeout=5).json()
        r2 = requests.post(f"{bgn}/transactions/new", json=tx_markup, timeout=5).json()
        print("\n[1] KIRIM TRANSAKSI TAHAP 1 (SHIPPED) KE NODE-BGN")
        print(f"  tx_exp1_001 (Beras Rp13.500) -> flag = {r1['transaction']['status_flag']}")
        print(f"  tx_exp1_002 (Telur Rp36.000) -> flag = {r2['transaction']['status_flag']}")
        assert r1["transaction"]["status_flag"] == "NORMAL"
        assert r2["transaction"]["status_flag"] == "ANOMALY_PRICE"

        m1 = requests.post(f"{bgn}/mine", json={}, timeout=30).json()
        print(f"  Mine Blok #{m1['block']['index']} | nonce={m1['block']['nonce']} | hash={m1['block']['hash'][:20]}...")

        # 2. Kirim transaksi tahap 2 (RECEIVED dengan selisih -8.0 kg)
        tx_recv = buat_tx(
            "tx_exp1_003", "RECEIVED", sppg_priv, sppg_pub, "SPPG",
            "Beras Medium", 92.0, "kg", 13500, doc2, prev_tx_id="tx_exp1_001"
        )
        r3 = requests.post(f"{bgn}/transactions/new", json=tx_recv, timeout=5).json()
        print("\n[2] KIRIM TRANSAKSI TAHAP 2 (RECEIVED 92 kg vs 100 kg) KE NODE-BGN")
        print(f"  tx_exp1_003 (Beras 92.0 kg)  -> flag = {r3['transaction']['status_flag']}")
        assert r3["transaction"]["status_flag"] == "DISCREPANCY:-8.0kg"

        m2 = requests.post(f"{bgn}/mine", json={}, timeout=30).json()
        print(f"  Mine Blok #{m2['block']['index']} | nonce={m2['block']['nonce']} | hash={m2['block']['hash'][:20]}...")

        # 3. Sinkronkan NODE-AUDITOR & NODE-DAERAH
        print("\n[3] SINKRONISASI LEDGER KE 3 NODE (/nodes/resolve)")
        for nama, url in (("NODE-AUDITOR", auditor), ("NODE-DAERAH", daerah)):
            res = requests.get(f"{url}/nodes/resolve", timeout=10).json()
            print(f"  {nama:12s}: replaced={res['replaced']} | length={res['length']}")

        # 4. Verifikasi konsistensi di ketiga node
        print("\n[4] VERIFIKASI KONSISTENSI & VALIDITAS 3 NODE")
        ringkasan = []
        for nama, url in (("NODE-BGN", bgn), ("NODE-AUDITOR", auditor), ("NODE-DAERAH", daerah)):
            c = requests.get(f"{url}/chain", timeout=5).json()
            v = requests.get(f"{url}/validate", timeout=5).json()
            ujung_hash = c["chain"][-1]["hash"]
            ringkasan.append((c["length"], ujung_hash, v["valid"]))
            print(f"  {nama:12s}: length={c['length']} | valid={v['valid']} | tip={ujung_hash[:24]}...")

        assert len(set(ringkasan)) == 1 and ringkasan[0][2] is True
        print("\nEKSPERIMEN 1 SELESAI - SELURUH 3 NODE KONSISTEN & VALID.")
    finally:
        for srv in servers:
            srv.shutdown()


if __name__ == "__main__":
    main()
