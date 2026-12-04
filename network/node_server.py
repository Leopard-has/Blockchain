"""
network/node_server.py - Server REST API Flask untuk 3 node konsorsium MBG (CP1 / CM2).

Contoh menjalankan lokal (3 terminal):
  python -m network.node_server --node-id NODE-BGN     --port 5001
  python -m network.node_server --node-id NODE-AUDITOR --port 5002
  python -m network.node_server --node-id NODE-DAERAH  --port 5003
"""
import argparse
import logging
import os
import threading
from datetime import datetime

import requests
from flask import Flask, jsonify, request

from core.blockchain import Blockchain

logging.getLogger("werkzeug").setLevel(logging.ERROR)

_kunci_cetak = threading.Lock()


def log_node(node_id, pesan):
    """Cetak log console rapi dengan timestamp dan identitas node."""
    with _kunci_cetak:
        print(f"[{datetime.now():%H:%M:%S} {node_id}] {pesan}", flush=True)


def buat_app(node_id="NODE-BGN", difficulty=4, peers=()):
    """Buat instance aplikasi Flask untuk satu node blockchain MBG."""
    app = Flask(__name__)
    bc = Blockchain(node_id=node_id, difficulty=difficulty)
    for p in peers:
        bc.register_node(p)

    app.config["BLOCKCHAIN"] = bc

    @app.route("/health", methods=["GET"])
    def health():
        return jsonify(
            {
                "status": "ok",
                "node_id": bc.node_id,
                "difficulty": bc.difficulty,
                "chain_length": len(bc.chain),
                "pending_tx": len(bc.pool),
                "peers": sorted(bc.peers),
            }
        ), 200

    @app.route("/chain", methods=["GET"])
    def get_chain():
        with bc.lock:
            return jsonify({"length": len(bc.chain), "chain": list(bc.chain)}), 200

    @app.route("/pool", methods=["GET"])
    def get_pool():
        with bc.lock:
            return jsonify({"count": len(bc.pool), "transactions": list(bc.pool)}), 200

    @app.route("/transactions/new", methods=["POST"])
    def new_transaction():
        data = request.get_json(silent=True) or {}
        tx = data.get("transaction", data)
        ok, alasan, hasil = bc.tambah_transaksi(tx)
        if not ok:
            log_node(bc.node_id, f"TRANSAKSI DITOLAK: {alasan}")
            return jsonify({"accepted": False, "message": alasan}), 400

        log_node(
            bc.node_id,
            f"TRANSAKSI DITERIMA tx_id={hasil['tx_id']} tipe={hasil['tx_type']} "
            f"flag={hasil['status_flag']} | pool={len(bc.pool)}",
        )
        return jsonify(
            {
                "accepted": True,
                "message": alasan,
                "transaction": hasil,
                "pool_size": len(bc.pool),
            }
        ), 201

    @app.route("/mine", methods=["POST"])
    def mine():
        data = request.get_json(silent=True) or {}
        izinkan_kosong = bool(data.get("allow_empty", False))
        log_node(bc.node_id, f"MINING mulai (difficulty={bc.difficulty} / '{bc.prefix}') ...")
        blok, pesan = bc.mine_block(izinkan_kosong=izinkan_kosong)
        if blok is None:
            log_node(bc.node_id, f"MINING GAGAL: {pesan}")
            return jsonify({"success": False, "message": pesan}), 400

        log_node(
            bc.node_id,
            f"BLOK #{blok['index']} DITAMBANG | nonce={blok['nonce']} | "
            f"waktu={blok['metadata']['mining_time_sec']}s | hash={blok['hash'][:20]}...",
        )
        return jsonify(
            {
                "success": True,
                "message": pesan,
                "block": blok,
                "chain_length": len(bc.chain),
                "pool_size": len(bc.pool),
            }
        ), 200

    @app.route("/nodes/register", methods=["POST"])
    def register_nodes():
        data = request.get_json(silent=True) or {}
        nodes = data.get("nodes", [])
        if not isinstance(nodes, list) or not nodes:
            return jsonify({"message": "kirim daftar URL pada field 'nodes'"}), 400
        for url in nodes:
            bc.register_node(url)
        log_node(bc.node_id, f"PEERS terdaftar: {sorted(bc.peers)}")
        return jsonify({"message": "peer berhasil didaftarkan", "peers": sorted(bc.peers)}), 201

    @app.route("/nodes/resolve", methods=["GET"])
    def resolve_nodes():
        log_node(bc.node_id, f"RESOLVE: memeriksa rantai dari {len(bc.peers)} peer ...")
        kandidat_rantai = []
        for peer in sorted(bc.peers):
            try:
                resp = requests.get(f"{peer}/chain", timeout=5)
                if resp.status_code == 200:
                    body = resp.json()
                    log_node(bc.node_id, f"  peer {peer}: panjang={body['length']}")
                    kandidat_rantai.append(body["chain"])
            except requests.RequestException as exc:
                log_node(bc.node_id, f"  peer {peer} tidak terjangkau: {exc}")

        hasil = bc.replace_chain(kandidat_rantai)
        if hasil["diganti"]:
            log_node(
                bc.node_id,
                f"RESOLVE: rantai DIGANTI ({hasil['panjang_lama']} -> {hasil['panjang_baru']} blok) "
                f"[longest-chain rule]",
            )
            pesan = "rantai lokal diganti dengan rantai valid terpanjang"
        else:
            log_node(
                bc.node_id,
                f"RESOLVE: rantai lokal dipertahankan ({hasil['panjang_baru']} blok)",
            )
            pesan = "rantai lokal sudah otoritatif / terpanjang"

        return jsonify(
            {
                "replaced": hasil["diganti"],
                "message": pesan,
                "length": len(bc.chain),
                "chain": bc.chain,
            }
        ), 200

    @app.route("/validate", methods=["GET"])
    def validate():
        hasil = bc.validasi_rantai()
        status_teks = "VALID" if hasil["valid"] else f"TIDAK VALID (blok #{hasil['index_rusak']})"
        log_node(bc.node_id, f"VALIDASI RANTAI: {status_teks} - {hasil['alasan']}")
        return jsonify(hasil), 200

    @app.route("/config/difficulty", methods=["POST"])
    def set_difficulty():
        data = request.get_json(silent=True) or {}
        try:
            bc.set_difficulty(int(data["difficulty"]))
        except (KeyError, TypeError, ValueError) as exc:
            return jsonify({"message": f"difficulty tidak valid: {exc}"}), 400
        log_node(bc.node_id, f"DIFFICULTY diubah menjadi {bc.difficulty} ('{bc.prefix}')")
        return jsonify({"difficulty": bc.difficulty, "prefix": bc.prefix}), 200

    @app.route("/debug/tamper", methods=["POST"])
    def debug_tamper():
        data = request.get_json(silent=True) or {}
        idx = int(data.get("index", 1))
        with bc.lock:
            if idx <= 0 or idx >= len(bc.chain):
                return jsonify({"message": "index blok tidak valid"}), 400
            blok = bc.chain[idx]
            if blok["transactions"]:
                blok["transactions"][0]["unit_price"] = 999999
            else:
                blok["metadata"]["validator_node"] = "TAMPERED-NODE"
        log_node(bc.node_id, f"DEBUG TAMPER: data pada blok #{idx} diubah secara paksa")
        return jsonify({"message": f"blok #{idx} telah dimanipulasi"}), 200

    return app


def main():
    ap = argparse.ArgumentParser(description="Node Server Blockchain MBG (CP1)")
    ap.add_argument("--node-id", default=os.environ.get("NODE_ID", "NODE-BGN"))
    ap.add_argument("--host", default=os.environ.get("NODE_HOST", "0.0.0.0"))
    ap.add_argument("--port", type=int, default=int(os.environ.get("NODE_PORT", "5001")))
    ap.add_argument("--difficulty", type=int, default=int(os.environ.get("DIFFICULTY", "4")))
    ap.add_argument("--peers", default=os.environ.get("PEERS", ""))
    args = ap.parse_args()

    peers = [p.strip() for p in args.peers.split(",") if p.strip()]
    app = buat_app(node_id=args.node_id, difficulty=args.difficulty, peers=peers)
    log_node(
        args.node_id,
        f"NODE AKTIF di http://{args.host}:{args.port} | difficulty={args.difficulty} | peers={peers or '-'}",
    )
    app.run(host=args.host, port=args.port, threaded=True, use_reloader=False)


if __name__ == "__main__":
    main()
