"""
experiments/exp2_fork_longest_chain.py - Eksperimen 2 CM2: Simulasi Fork & Longest-Chain Rule.

Skenario:
  1. NODE-BGN menambang 1 blok (Blok #1 versi BGN) tanpa sinkronisasi.
  2. NODE-AUDITOR menambang 2 blok berbeda (Blok #1 & #2 versi AUDITOR) tanpa sinkronisasi.
  3. Terjadi FORK: indeks #1 pada NODE-BGN dan NODE-AUDITOR memiliki hash berbeda!
  4. Panggil /nodes/resolve di semua node -> semua node mengadopsi rantai valid terpanjang
     (milik NODE-AUDITOR dengan panjang 3 blok).

Penggunaan:
  python experiments/exp2_fork_longest_chain.py
  python experiments/exp2_fork_longest_chain.py --nodes http://127.0.0.1:5001 http://127.0.0.1:5002 http://127.0.0.1:5003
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

from core.crypto import alamat_dari_public_key, buat_keypair, sha256_str, sign_transaksi
from network.node_server import buat_app


def nyalakan_3_node_lokal(ports=(5201, 5202, 5203), difficulty=4):
    nama_nodes = ("NODE-BGN", "NODE-AUDITOR", "NODE-DAERAH")
    urls = [f"http://127.0.0.1:{p}" for p in ports]
    servers = []
    for nid, port in zip(nama_nodes, ports):
        peers = [u for u in urls if not u.endswith(str(port))]
        app = buat_app(node_id=nid, difficulty=difficulty, peers=peers)
        srv = make_server("127.0.0.1", port, app, threaded=True)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        servers.append(srv)
    time.sleep(0.3)
    return urls, servers


def buat_tx_cepat(tx_id, priv, pub, item, qty, price):
    tx = {
        "tx_id": tx_id,
        "tx_type": "SHIPPED",
        "prev_tx_id": None,
        "batch_id": f"BATCH-{tx_id}",
        "sender_address": alamat_dari_public_key(pub),
        "sender_role": "SUPPLIER",
        "sppg_id": "SPPG-01-PALU",
        "item_name": item,
        "quantity": qty,
        "unit": "kg",
        "unit_price": price,
        "doc_hash": sha256_str(f"dokumen-{tx_id}"),
        "status_flag": "NORMAL",
        "timestamp": round(time.time(), 3),
        "public_key": pub,
    }
    tx["signature"] = sign_transaksi(priv, tx)
    return tx


def main():
    ap = argparse.ArgumentParser(description="Eksperimen 2 CM2 - Fork & Longest-Chain Rule")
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
    print("EKSPERIMEN 2 (CM2) - SIMULASI FORK & RESOLUSI LONGEST-CHAIN RULE")
    print("=" * 78)

    try:
        priv, pub = buat_keypair()

        # 1. NODE-BGN menambang 1 blok (rantai pendek: 2 blok termasuk genesis)
        print("\n[1] NODE-BGN menambang 1 blok (cabang A, tanpa broadcast) ...")
        tx_a1 = buat_tx_cepat("tx_fork_bgn_1", priv, pub, "Beras Medium", 100.0, 13500)
        requests.post(f"{bgn}/transactions/new", json={"transaction": tx_a1, "broadcast": False}, timeout=5)
        m_bgn = requests.post(f"{bgn}/mine", json={"broadcast": False}, timeout=30).json()
        print(f"  NODE-BGN     Blok #{m_bgn['block']['index']} hash = {m_bgn['block']['hash']}")

        # 2. NODE-AUDITOR menambang 2 blok berbeda (cabang B: 3 blok termasuk genesis)
        print("\n[2] NODE-AUDITOR menambang 2 blok berbeda (cabang B, tanpa broadcast) ...")
        tx_b1 = buat_tx_cepat("tx_fork_aud_1", priv, pub, "Telur Ayam Ras", 40.0, 29000)
        requests.post(f"{auditor}/transactions/new", json={"transaction": tx_b1, "broadcast": False}, timeout=5)
        m_aud1 = requests.post(f"{auditor}/mine", json={"broadcast": False}, timeout=30).json()
        print(f"  NODE-AUDITOR Blok #{m_aud1['block']['index']} hash = {m_aud1['block']['hash']}")

        tx_b2 = buat_tx_cepat("tx_fork_aud_2", priv, pub, "Daging Ayam Ras", 25.0, 38000)
        requests.post(f"{auditor}/transactions/new", json={"transaction": tx_b2, "broadcast": False}, timeout=5)
        m_aud2 = requests.post(f"{auditor}/mine", json={"broadcast": False}, timeout=30).json()
        print(f"  NODE-AUDITOR Blok #{m_aud2['block']['index']} hash = {m_aud2['block']['hash']}")

        # 3. Tunjukkan terjadinya FORK sebelum resolve
        c_bgn = requests.get(f"{bgn}/chain", timeout=5).json()
        c_aud = requests.get(f"{auditor}/chain", timeout=5).json()
        c_dae = requests.get(f"{daerah}/chain", timeout=5).json()
        print("\n[3] KONDISI FORK (SEBELUM RESOLVE)")
        print(f"  NODE-BGN     : panjang={c_bgn['length']} | blok #1={c_bgn['chain'][1]['hash'][:24]}...")
        print(f"  NODE-AUDITOR : panjang={c_aud['length']} | blok #1={c_aud['chain'][1]['hash'][:24]}...")
        print(f"  NODE-DAERAH  : panjang={c_dae['length']} | (masih genesis)")
        assert c_bgn["chain"][1]["hash"] != c_aud["chain"][1]["hash"], "Seharusnya terjadi fork!"

        # 4. Jalankan /nodes/resolve di semua node
        print("\n[4] MENJALANKAN /nodes/resolve (LONGEST-CHAIN RULE)")
        for nama, url in (("NODE-BGN", bgn), ("NODE-AUDITOR", auditor), ("NODE-DAERAH", daerah)):
            res = requests.get(f"{url}/nodes/resolve", timeout=10).json()
            print(f"  {nama:12s}: replaced={str(res['replaced']):5s} | panjang={res['length']}")

        # 5. Verifikasi seluruh 3 node menyatu ke rantai terpanjang
        print("\n[5] KONDISI KONVERGEN (SETELAH RESOLVE)")
        tips = []
        for nama, url in (("NODE-BGN", bgn), ("NODE-AUDITOR", auditor), ("NODE-DAERAH", daerah)):
            c = requests.get(f"{url}/chain", timeout=5).json()
            tip = c["chain"][-1]["hash"]
            tips.append((c["length"], tip))
            print(f"  {nama:12s}: panjang={c['length']} | hash ujung={tip[:28]}...")

        assert len(set(tips)) == 1 and tips[0][0] == c_aud["length"]
        print("\nEKSPERIMEN 2 SELESAI - FORK TERSOLUSI DENGAN LONGEST-CHAIN RULE.")
    finally:
        for srv in servers:
            srv.shutdown()


if __name__ == "__main__":
    main()
