"""
network/node_server.py - Full REST API Flask untuk 3 node konsorsium MBG (CP2 / CM3).

Mendukung mode lokal, Docker Compose, dan lintas 2 laptop (host 0.0.0.0).
Contoh menjalankan lokal (3 terminal):
  python -m network.node_server --node-id NODE-BGN     --port 5001 --peers http://127.0.0.1:5002,http://127.0.0.1:5003
  python -m network.node_server --node-id NODE-AUDITOR --port 5002 --peers http://127.0.0.1:5001,http://127.0.0.1:5003
  python -m network.node_server --node-id NODE-DAERAH  --port 5003 --peers http://127.0.0.1:5001,http://127.0.0.1:5002
"""
import argparse
import logging
import os
import threading
from datetime import datetime

from flask import Flask, jsonify, request, send_from_directory

from core.blockchain import Blockchain
from network.sync_client import (
    ambil_rantai_peers,
    broadcast_blok_ke_peers,
    broadcast_transaksi_ke_peers,
)
from storage.offchain_store import verify_doc
from storage.persistence import path_ledger_node

logging.getLogger("werkzeug").setLevel(logging.ERROR)

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEB_DIR = os.path.join(ROOT_DIR, "web")
_kunci_cetak = threading.Lock()


def log_node(node_id, pesan):
    """Cetak log console rapi dengan timestamp dan identitas node."""
    with _kunci_cetak:
        print(f"[{datetime.now():%H:%M:%S} {node_id}] {pesan}", flush=True)


def buat_app(
    node_id="NODE-BGN",
    difficulty=4,
    peers=(),
    self_url=None,
    ledger_path=None,
):
    """Buat instance aplikasi Flask penuh untuk satu node konsorsium MBG."""
    app = Flask(__name__)
    bc = Blockchain(node_id=node_id, difficulty=difficulty, ledger_path=ledger_path)
    url_sendiri = (self_url or f"http://127.0.0.1:{node_id}").rstrip("/")
    for p in peers:
        if p.rstrip("/") != url_sendiri:
            bc.register_node(p)

    app.config["BLOCKCHAIN"] = bc
    app.config["SELF_URL"] = url_sendiri

    def jalankan_resolve():
        log_node(bc.node_id, f"[CP10] RESOLVE: memeriksa rantai dari {len(bc.peers)} peer ...")
        daftar_peer = ambil_rantai_peers(bc.peers)
        for peer, rantai in daftar_peer:
            log_node(bc.node_id, f"  peer {peer}: panjang={len(rantai)}")
        hasil = bc.replace_chain([r for _, r in daftar_peer])
        if hasil["diganti"]:
            log_node(
                bc.node_id,
                f"[CP10] RESOLVE: rantai DIGANTI ({hasil['panjang_lama']} -> "
                f"{hasil['panjang_baru']} blok) [longest-chain rule]",
            )
        else:
            log_node(
                bc.node_id,
                f"[CP10] RESOLVE: rantai lokal dipertahankan ({hasil['panjang_baru']} blok)",
            )
        return hasil

    @app.route("/health", methods=["GET"])
    def health():
        return jsonify(
            {
                "status": "ok",
                "node_id": bc.node_id,
                "role": "VALIDATOR" if bc.node_id in bc.validators else "OBSERVER",
                "difficulty": bc.difficulty,
                "chain_length": len(bc.chain),
                "pending_tx": bc.mempool.count(),
                "peers": sorted(bc.peers),
                "identities_count": len(bc.registry.identities),
            }
        ), 200

    @app.route("/identities/register", methods=["POST"])
    def register_identity():
        data = request.get_json(silent=True) or {}
        address = data.get("address", "")
        public_key = data.get("public_key", "")
        role = data.get("role", "")
        name = data.get("name", "")
        ok, pesan = bc.registry.register(address, public_key, role, name=name)
        if not ok:
            log_node(bc.node_id, f"[CP1] REGISTRASI IDENTITAS DITOLAK: {pesan}")
            return jsonify({"registered": False, "message": pesan}), 400
        log_node(bc.node_id, f"[CP1] IDENTITAS TERDAFTAR: {name or address} ({role}) -> {address}")
        return jsonify({"registered": True, "message": pesan, "identity": bc.registry.get(address)}), 201

    @app.route("/transactions/new", methods=["POST"])
    def new_transaction():
        data = request.get_json(silent=True) or {}
        tx = data.get("transaction", data)
        broadcast = bool(data.get("broadcast", False))

        ok, alasan, hasil = bc.tambah_transaksi(tx)
        if not ok:
            log_node(bc.node_id, f"[CP3] TRANSAKSI DITOLAK: {alasan}")
            return jsonify({"accepted": False, "message": alasan}), 400

        log_node(
            bc.node_id,
            f"[CP3][CP4] TRANSAKSI DITERIMA tx_id={hasil['tx_id']} tipe={hasil['tx_type']} "
            f"flag={hasil['status_flag']} | pool={bc.mempool.count()} pending",
        )
        if broadcast and bc.peers:
            hasil_bcast = broadcast_transaksi_ke_peers(bc.peers, hasil)
            for peer, (st, _) in hasil_bcast.items():
                log_node(bc.node_id, f"  relay tx ke {peer} (HTTP {st})")

        return jsonify(
            {
                "accepted": True,
                "message": alasan,
                "transaction": hasil,
                "pool_size": bc.mempool.count(),
            }
        ), 201

    @app.route("/pool", methods=["GET"])
    def get_pool():
        txs = bc.mempool.list_all()
        return jsonify({"count": len(txs), "transactions": txs}), 200

    @app.route("/mine", methods=["POST"])
    def mine():
        data = request.get_json(silent=True) or {}
        izinkan_kosong = bool(data.get("allow_empty", False))
        broadcast = bool(data.get("broadcast", True))

        if bc.node_id not in bc.validators:
            pesan = f"Node '{bc.node_id}' bukan validator terdaftar"
            log_node(bc.node_id, f"MINING DITOLAK: {pesan}")
            return jsonify({"success": False, "message": pesan}), 403

        if bc.mempool.count() == 0 and not izinkan_kosong:
            pesan = "pool kosong, tidak ada transaksi untuk ditambang"
            log_node(bc.node_id, f"MINING DITOLAK: {pesan}")
            return jsonify({"success": False, "message": pesan}), 400

        with bc.lock:
            kandidat = bc.siapkan_kandidat()

        log_node(
            bc.node_id,
            f"[CP5] BLOCK CANDIDATE #{kandidat['index']} dibentuk dari pool "
            f"({len(kandidat['transactions'])} tx) | prev={kandidat['previous_hash'][:20]}...",
        )
        log_node(bc.node_id, f"[CP6] PROOF OF WORK mulai (difficulty={bc.difficulty} / '{bc.prefix}') ...")

        blok, percobaan, durasi = bc.proof_of_work(kandidat)
        log_node(
            bc.node_id,
            f"[CP6] PROOF OF WORK selesai | percobaan={percobaan:,} | nonce={blok['nonce']} | "
            f"waktu={durasi:.4f}s | hash={blok['hash']}",
        )

        with bc.lock:
            if blok["previous_hash"] != bc.chain[-1]["hash"]:
                return jsonify({"success": False, "message": "rantai berubah saat mining"}), 409
            bc.chain.append(blok)
            bc.mempool.clear_mined([t["tx_id"] for t in blok["transactions"]])
            bc._sinkronkan_contract_state()
            bc._simpan_jika_aktif()

        log_node(
            bc.node_id,
            f"[CP7] BLOK #{blok['index']} DITAMBAHKAN | panjang_rantai={len(bc.chain)} | "
            f"pool={bc.mempool.count()} pending",
        )

        hasil_broadcast = {}
        if broadcast and bc.peers:
            log_node(bc.node_id, f"[CP10] BROADCAST >> menyiarkan blok #{blok['index']} ke {len(bc.peers)} peer")
            resp_peers = broadcast_blok_ke_peers(bc.peers, blok, app.config["SELF_URL"])
            for peer, (st, body) in resp_peers.items():
                log_node(bc.node_id, f"  << {peer} (HTTP {st}): {body.get('message', body.get('error', ''))}")
                hasil_broadcast[peer] = {"status": st, "response": body}

        return jsonify(
            {
                "success": True,
                "message": f"blok #{blok['index']} berhasil ditambang",
                "block": blok,
                "attempts": percobaan,
                "mining_time_sec": round(durasi, 4),
                "chain_length": len(bc.chain),
                "pool_size": bc.mempool.count(),
                "broadcast": hasil_broadcast,
            }
        ), 200

    @app.route("/blocks/receive", methods=["POST"])
    def receive_block():
        data = request.get_json(silent=True) or {}
        blok = data.get("block", data)
        sender = data.get("sender", "peer")

        ok, alasan, kode = bc.terima_blok_peer(blok)
        idx = blok.get("index", "?") if isinstance(blok, dict) else "?"
        if ok:
            log_node(
                bc.node_id,
                f"[CP10] BROADCAST << blok #{idx} dari {sender}: DITERIMA | "
                f"panjang={len(bc.chain)} | pool={bc.mempool.count()}",
            )
            return jsonify({"accepted": True, "message": alasan, "chain_length": len(bc.chain)}), 201

        if kode == "invalid_pow":
            log_node(bc.node_id, f"[CP11] BLOK #{idx} DARI {sender} DITOLAK (INVALID POW): {alasan}")
            return jsonify({"accepted": False, "code": "INVALID POW", "message": alasan}), 400

        log_node(bc.node_id, f"[CP10] BLOK #{idx} DARI {sender} DITOLAK ({kode}): {alasan}")
        if kode in ("ahead", "prev_mismatch") and bc.peers:
            hasil = jalankan_resolve()
            return jsonify(
                {
                    "accepted": False,
                    "code": kode,
                    "message": alasan,
                    "resolved": hasil["diganti"],
                    "chain_length": len(bc.chain),
                }
            ), 202

        return jsonify({"accepted": False, "code": kode, "message": alasan}), 400

    @app.route("/chain", methods=["GET"])
    def get_chain():
        with bc.lock:
            return jsonify({"length": len(bc.chain), "chain": list(bc.chain)}), 200

    @app.route("/validate", methods=["GET"])
    def validate():
        hasil = bc.validasi_rantai()
        if hasil["valid"]:
            log_node(bc.node_id, f"[CP8] VALIDASI RANTAI: VALID ({hasil['detail']})")
        else:
            log_node(
                bc.node_id,
                f"[CP9] VALIDASI RANTAI: TIDAK VALID | blok rusak #{hasil['index_rusak']} | "
                f"{hasil['alasan']} {hasil['detail']}",
            )
        return jsonify(hasil), 200

    @app.route("/debug/tamper", methods=["POST"])
    def debug_tamper():
        data = request.get_json(silent=True) or {}
        idx = int(data.get("index", 1))
        field = data.get("field", "unit_price")
        nilai_baru = data.get("value", 999999)
        with bc.lock:
            if idx <= 0 or idx >= len(bc.chain):
                return jsonify({"message": "index blok tidak valid"}), 400
            blok = bc.chain[idx]
            if blok["transactions"]:
                tx0 = blok["transactions"][0]
                if tx0.get("tx_type") == "CONTRACT_CALL" and isinstance(tx0.get("args"), dict):
                    tx0["args"][field] = nilai_baru
                else:
                    tx0[field] = nilai_baru
            else:
                blok["metadata"]["validator_node"] = "TAMPERED-NODE"
        log_node(
            bc.node_id,
            f"[CP9] DEBUG TAMPER: blok #{idx} transaksi[0]['{field}'] diubah menjadi {nilai_baru}",
        )
        return jsonify({"tampered": True, "index": idx, "field": field, "value": nilai_baru}), 200

    # ---- endpoint Smart Contract Mock-Up (CP3 / Praktikum 3 & Final Project) ----
    @app.route("/contracts/deploy", methods=["POST"])
    def deploy_contract():
        data = request.get_json(silent=True) or {}
        tx = data.get("transaction", data)
        broadcast = bool(data.get("broadcast", False))
        ok, alasan, hasil = bc.tambah_transaksi(tx)
        if not ok:
            log_node(bc.node_id, f"[SC] DEPLOY CONTRACT DITOLAK: {alasan}")
            return jsonify({"accepted": False, "message": alasan}), 400
        log_node(
            bc.node_id,
            f"[SC] CONTRACT DEPLOY DITERIMA addr={hasil['contract_address']} "
            f"tx={hasil['tx_id']} | pool={bc.mempool.count()}",
        )
        if broadcast and bc.peers:
            broadcast_transaksi_ke_peers(bc.peers, hasil)
        return jsonify(
            {
                "accepted": True,
                "message": alasan,
                "contract_address": hasil["contract_address"],
                "transaction": hasil,
                "pool_size": bc.mempool.count(),
            }
        ), 201

    @app.route("/contracts/call", methods=["POST"])
    def call_contract():
        data = request.get_json(silent=True) or {}
        tx = data.get("transaction", data)
        broadcast = bool(data.get("broadcast", False))
        ok, alasan, hasil = bc.tambah_transaksi(tx)
        if not ok:
            log_node(bc.node_id, f"[SC] EKSEKUSI CONTRACT DITOLAK: {alasan}")
            return jsonify({"accepted": False, "message": alasan}), 400
        log_node(
            bc.node_id,
            f"[SC] CONTRACT CALL DITERIMA {hasil['function']}() addr={hasil['contract_address']} "
            f"flag={hasil['status_flag']} | pool={bc.mempool.count()}",
        )
        if broadcast and bc.peers:
            broadcast_transaksi_ke_peers(bc.peers, hasil)
        return jsonify(
            {
                "accepted": True,
                "message": alasan,
                "transaction": hasil,
                "pool_size": bc.mempool.count(),
            }
        ), 201

    @app.route("/contracts", methods=["GET"])
    def list_contracts():
        with bc.lock:
            bc._sinkronkan_contract_state()
            daftar = [c.get_summary() for c in bc.contract_engine.contracts.values()]
        return jsonify({"count": len(daftar), "contracts": daftar}), 200

    @app.route("/contracts/<address>/state", methods=["GET"])
    def get_contract_state(address):
        include_deleted = request.args.get("include_deleted", "false").lower() in ("1", "true", "yes")
        batch_id = request.args.get("batch_id")
        with bc.lock:
            bc._sinkronkan_contract_state()
            contract = bc.contract_engine.contracts.get(address)
            if contract is None:
                return jsonify({"message": f"contract '{address}' tidak ditemukan"}), 404
            if batch_id:
                item = contract.get_pengadaan(batch_id)
                if item is None:
                    return jsonify({"message": f"batch '{batch_id}' tidak ditemukan"}), 404
                return jsonify({"contract_address": address, **item}), 200
            return jsonify(
                {
                    "summary": contract.get_summary(),
                    "records": contract.list_pengadaan(include_deleted=include_deleted),
                }
            ), 200

    @app.route("/nodes/register", methods=["POST"])
    def register_nodes():
        data = request.get_json(silent=True) or {}
        nodes = data.get("nodes", [])
        if not isinstance(nodes, list) or not nodes:
            return jsonify({"message": "kirim daftar URL pada field 'nodes'"}), 400
        for url in nodes:
            if url.rstrip("/") != app.config["SELF_URL"]:
                bc.register_node(url)
        log_node(bc.node_id, f"PEERS terdaftar: {sorted(bc.peers)}")
        return jsonify({"message": "peer berhasil didaftarkan", "peers": sorted(bc.peers)}), 201

    @app.route("/nodes/resolve", methods=["GET"])
    def resolve_nodes():
        hasil = jalankan_resolve()
        pesan = (
            "rantai lokal diganti dengan rantai valid terpanjang"
            if hasil["diganti"]
            else "rantai lokal sudah otoritatif / terpanjang"
        )
        return jsonify(
            {
                "replaced": hasil["diganti"],
                "message": pesan,
                "length": len(bc.chain),
                "tx_returned_to_pool": hasil["tx_dikembalikan"],
                "chain": bc.chain,
            }
        ), 200

    @app.route("/config/difficulty", methods=["POST"])
    def set_difficulty():
        data = request.get_json(silent=True) or {}
        try:
            bc.set_difficulty(int(data["difficulty"]))
        except (KeyError, TypeError, ValueError) as exc:
            return jsonify({"message": f"difficulty tidak valid: {exc}"}), 400
        log_node(bc.node_id, f"DIFFICULTY diubah menjadi {bc.difficulty} ('{bc.prefix}')")
        return jsonify({"difficulty": bc.difficulty, "prefix": bc.prefix}), 200

    @app.route("/audit/anomalies", methods=["GET"])
    def audit_anomalies():
        anomali = bc.daftar_anomali()
        return jsonify({"count": len(anomali), "anomalies": anomali}), 200

    @app.route("/audit/verify-doc", methods=["POST"])
    def audit_verify_doc():
        data = request.get_json(silent=True) or {}
        tx_id = data.get("tx_id")
        if not tx_id:
            return jsonify({"message": "field 'tx_id' wajib diisi"}), 400
        idx, tx = bc.cari_transaksi(tx_id)
        if tx is None:
            return jsonify({"found": False, "message": f"tx_id '{tx_id}' tidak ditemukan di blockchain"}), 404

        expected = tx["doc_hash"]
        if data.get("file_path"):
            hasil = verify_doc(data["file_path"], expected)
        elif data.get("doc_hash"):
            aktual = data["doc_hash"]
            cocok = aktual == expected
            hasil = {
                "match": cocok,
                "reason": "dokumen asli (hash cocok 100%)" if cocok else "DOKUMEN BERUBAH (hash tidak cocok!)",
                "actual_hash": aktual,
                "expected_hash": expected,
            }
        else:
            return jsonify({"message": "kirim 'file_path' atau 'doc_hash' untuk verifikasi"}), 400

        hasil["tx_id"] = tx_id
        hasil["block_index"] = idx
        return jsonify(hasil), 200

    @app.route("/explorer", methods=["GET"])
    def explorer():
        return send_from_directory(WEB_DIR, "explorer.html")

    return app


def main():
    ap = argparse.ArgumentParser(description="Node Server Blockchain MBG (CP2 / CM3)")
    ap.add_argument("--node-id", default=os.environ.get("NODE_ID", "NODE-BGN"))
    ap.add_argument("--host", default=os.environ.get("NODE_HOST", "0.0.0.0"))
    ap.add_argument("--port", type=int, default=int(os.environ.get("NODE_PORT", "5001")))
    ap.add_argument("--difficulty", type=int, default=int(os.environ.get("DIFFICULTY", "4")))
    ap.add_argument("--peers", default=os.environ.get("PEERS", ""))
    ap.add_argument("--self-url", default=os.environ.get("SELF_URL", None))
    ap.add_argument(
        "--persist",
        action="store_true",
        default=os.environ.get("PERSIST_LEDGER", "").lower() in ("1", "true", "yes"),
        help="simpan & muat ledger otomatis ke storage/ledgers/<node_id>.json",
    )
    args = ap.parse_args()

    peers = [p.strip() for p in args.peers.split(",") if p.strip()]
    self_url = args.self_url or f"http://127.0.0.1:{args.port}"
    ledger_path = path_ledger_node(args.node_id) if args.persist else None

    app = buat_app(
        node_id=args.node_id,
        difficulty=args.difficulty,
        peers=peers,
        self_url=self_url,
        ledger_path=ledger_path,
    )
    log_node(
        args.node_id,
        f"NODE AKTIF di http://{args.host}:{args.port} (self={self_url}) | "
        f"difficulty={args.difficulty} | peers={peers or '-'} | explorer=/explorer",
    )
    app.run(host=args.host, port=args.port, threaded=True, use_reloader=False)


if __name__ == "__main__":
    main()
