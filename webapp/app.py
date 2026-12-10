"""
webapp/app.py - Aplikasi Web CRUD Flask terintegrasi Jaringan Blockchain MBG (Final Project / CP3).

Menghubungkan antarmuka web CRUD (Create, Read + Riwayat, Update, Soft Delete) ke:
  1. Jaringan multi-node blockchain melalui REST API (/contracts/deploy, /contracts/call, /mine, /chain, /validate, /nodes/resolve, /blocks/receive)
  2. Smart Contract MBGProcurementContract (penegakan aturan bisnis on-chain)
  3. Basis data SQLite sebagai indeks state terkini yang selalu dapat dibangun ulang dari chain (replay)

Contoh menjalankan:
  python -m webapp.app --port 5000 --node http://127.0.0.1:5001 --peers http://127.0.0.1:5002,http://127.0.0.1:5003
"""
import argparse
import os
import time
import uuid
from datetime import datetime

from flask import Flask, flash, redirect, render_template, request, url_for

from core.block import hitung_hash
from core.domain_rules import muat_het
from core.smart_contract import ContractEngine
from core.wallet import Wallet
from network.sync_client import daftarkan_identitas, kirim_get, kirim_post
from webapp.db import (
    DEFAULT_DB_PATH,
    clear_db,
    get_active_contract,
    get_record,
    init_db,
    list_records,
    rebuild_from_chain,
)


def _format_waktu(ts):
    try:
        return datetime.fromtimestamp(float(ts)).strftime("%Y-%m-%d %H:%M:%S")
    except (TypeError, ValueError):
        return str(ts)


def buat_web_app(
    node_url="http://127.0.0.1:5001",
    peer_urls=(),
    db_path=DEFAULT_DB_PATH,
    wallet_folder="keys",
    simpan_wallet=True,
):
    """Factory aplikasi web Flask CRUD MBG yang terhubung ke jaringan node blockchain."""
    template_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "templates")
    app = Flask(__name__, template_folder=template_dir)
    app.secret_key = "mbg-final-project-blockchain-secret"

    primary_node = node_url.rstrip("/")
    all_nodes = [primary_node] + [p.rstrip("/") for p in peer_urls if p.strip() and p.rstrip("/") != primary_node]
    het_table = muat_het()
    operator_wallet = Wallet("WEB-OPERATOR-MBG", role="SUPPLIER", folder=wallet_folder, simpan_file=simpan_wallet)

    init_db(db_path)

    app.config["PRIMARY_NODE"] = primary_node
    app.config["ALL_NODES"] = all_nodes
    app.config["DB_PATH"] = db_path
    app.config["WALLET"] = operator_wallet
    app.jinja_env.filters["waktu"] = _format_waktu

    def sinkronkan_sqlite():
        """Ambil rantai terbaru dari node utama dan sinkronkan ke SQLite via replay."""
        st, body = kirim_get(f"{primary_node}/chain", timeout=5)
        if st == 200 and isinstance(body.get("chain"), list):
            return rebuild_from_chain(db_path, body["chain"], het_table=het_table), body["chain"]
        return None, []

    def info_node_utama():
        st, body = kirim_get(f"{primary_node}/health", timeout=5)
        if st == 200:
            return body
        return None

    def pastikan_identitas_terdaftar():
        daftarkan_identitas(primary_node, operator_wallet.info_publik())

    def dapatkan_contract_address():
        meta = get_active_contract(db_path)
        if meta:
            return meta["contract_address"]
        sinkronkan_sqlite()
        meta = get_active_contract(db_path)
        return meta["contract_address"] if meta else None

    # ------------------------------------------------------------------
    # HALAMAN UTAMA: READ DATA AKTIF + STATUS NODE & CONTRACT (CP #1, #3, #5, #6)
    # ------------------------------------------------------------------
    @app.route("/", methods=["GET"])
    def index():
        node_info = info_node_utama()
        contract = get_active_contract(db_path)
        aktif = list_records(db_path, status="ACTIVE")
        terhapus = list_records(db_path, status="DELETED")

        # Jika DB kosong tetapi node sudah memiliki blok > 1, lakukan auto-sync awal
        if node_info and node_info.get("chain_length", 1) > 1 and not contract and not aktif:
            sinkronkan_sqlite()
            contract = get_active_contract(db_path)
            aktif = list_records(db_path, status="ACTIVE")
            terhapus = list_records(db_path, status="DELETED")

        # Baca ringkasan state langsung dari fungsi baca smart contract (read-only)
        contract_state = None
        if contract:
            st_sc, body_sc = kirim_get(f"{primary_node}/contracts/{contract['contract_address']}/state")
            if st_sc == 200:
                contract_state = body_sc.get("summary")

        return render_template(
            "index.html",
            node_url=primary_node,
            node_info=node_info,
            contract=contract,
            contract_state=contract_state,
            aktif=aktif,
            terhapus=terhapus,
            wallet=operator_wallet,
        )

    # ------------------------------------------------------------------
    # DEPLOY SMART CONTRACT ON-CHAIN (CP #6)
    # ------------------------------------------------------------------
    @app.route("/contract/deploy", methods=["POST"])
    def deploy_contract():
        pastikan_identitas_terdaftar()
        tx_id = f"tx_deploy_{uuid.uuid4().hex[:8]}"
        tx = operator_wallet.buat_tx_deploy_contract(tx_id)
        st, resp = kirim_post(f"{primary_node}/contracts/deploy", {"transaction": tx, "broadcast": True})
        if st != 201:
            flash(f"Deploy contract gagal: {resp.get('message', resp.get('error'))}", "error")
            return redirect(url_for("index"))

        st_m, resp_m = kirim_post(f"{primary_node}/mine", {"broadcast": True}, timeout=60)
        if st_m != 200:
            flash(f"Mining blok deploy gagal: {resp_m.get('message', resp_m.get('error'))}", "error")
            return redirect(url_for("index"))

        sinkronkan_sqlite()
        blok = resp_m["block"]
        flash(
            f"Smart Contract berhasil dideploy di alamat {tx['contract_address']} "
            f"(Blok #{blok['index']}, nonce={blok['nonce']}, waktu={resp_m['mining_time_sec']}s).",
            "success",
        )
        return redirect(url_for("index"))

    # ------------------------------------------------------------------
    # CREATE PENGADAAN -> CONTRACT CALL -> POOL -> POW -> BLOCK (CP #2, #6, #7)
    # ------------------------------------------------------------------
    @app.route("/create", methods=["GET", "POST"])
    def create_page():
        contract_addr = dapatkan_contract_address()
        if request.method == "POST":
            if not contract_addr:
                flash("Smart contract belum dideploy. Silakan klik 'Deploy Smart Contract' terlebih dahulu.", "error")
                return redirect(url_for("index"))

            args = {
                "batch_id": request.form.get("batch_id", "").strip(),
                "sppg_id": request.form.get("sppg_id", "").strip(),
                "item_name": request.form.get("item_name", "").strip(),
                "quantity": request.form.get("quantity", "").strip(),
                "unit_price": request.form.get("unit_price", "").strip(),
                "notes": request.form.get("notes", "").strip(),
            }
            tx_id = f"tx_create_{uuid.uuid4().hex[:8]}"
            tx = operator_wallet.buat_tx_call_contract(tx_id, contract_addr, "create_pengadaan", args)

            # Kirim ke node: aturan bisnis ditegakkan oleh Smart Contract di node!
            st, resp = kirim_post(f"{primary_node}/contracts/call", {"transaction": tx, "broadcast": True})
            if st != 201:
                flash(
                    f"Operasi DITOLAK oleh Smart Contract (tidak membuat blok): "
                    f"{resp.get('message', resp.get('error'))}",
                    "error",
                )
                return render_template("form.html", mode="create", record=args, het_table=het_table), 400

            st_m, resp_m = kirim_post(f"{primary_node}/mine", {"broadcast": True}, timeout=60)
            if st_m != 200:
                flash(f"Transaksi masuk pool namun mining gagal: {resp_m.get('message')}", "error")
                return redirect(url_for("index"))

            sinkronkan_sqlite()
            blok = resp_m["block"]
            flag = resp["transaction"]["status_flag"]
            flash(
                f"Create berhasil! Tercatat di Blok #{blok['index']} (nonce={blok['nonce']}, "
                f"flag={flag}, hash={blok['hash'][:16]}...).",
                "success",
            )
            return redirect(url_for("index"))

        return render_template("form.html", mode="create", record={}, het_table=het_table)

    # ------------------------------------------------------------------
    # READ DETAIL + RIWAYAT PERUBAHAN DARI BLOCKCHAIN (CP #3, #4, #5)
    # ------------------------------------------------------------------
    @app.route("/detail/<batch_id>", methods=["GET"])
    def detail_page(batch_id):
        record = get_record(db_path, batch_id)
        st_c, body_c = kirim_get(f"{primary_node}/chain", timeout=5)
        history = []
        if st_c == 200 and isinstance(body_c.get("chain"), list):
            engine = ContractEngine(het_table=het_table).replay_from_chain(body_c["chain"])
            for contract in engine.contracts.values():
                item = contract.get_pengadaan(batch_id)
                if item:
                    history = item["history"]
                    if record is None:
                        record = item["record"]
                    break

        if record is None:
            flash(f"Data batch '{batch_id}' tidak ditemukan.", "error")
            return redirect(url_for("index"))

        return render_template("detail.html", record=record, history=history)

    # ------------------------------------------------------------------
    # UPDATE PENGADAAN -> BLOCK BARU, NILAI LAMA TETAP DI CHAIN (CP #4, #7)
    # ------------------------------------------------------------------
    @app.route("/edit/<batch_id>", methods=["GET", "POST"])
    def edit_page(batch_id):
        contract_addr = dapatkan_contract_address()
        record = get_record(db_path, batch_id)
        if request.method == "POST":
            if not contract_addr:
                flash("Smart contract belum dideploy.", "error")
                return redirect(url_for("index"))

            args = {
                "batch_id": batch_id,
                "sppg_id": request.form.get("sppg_id", "").strip(),
                "quantity": request.form.get("quantity", "").strip(),
                "unit_price": request.form.get("unit_price", "").strip(),
                "received_qty": request.form.get("received_qty", "").strip(),
                "notes": request.form.get("notes", "").strip(),
            }
            tx_id = f"tx_update_{uuid.uuid4().hex[:8]}"
            tx = operator_wallet.buat_tx_call_contract(tx_id, contract_addr, "update_pengadaan", args)

            st, resp = kirim_post(f"{primary_node}/contracts/call", {"transaction": tx, "broadcast": True})
            if st != 201:
                flash(
                    f"Update DITOLAK oleh Smart Contract (tidak membuat blok): "
                    f"{resp.get('message', resp.get('error'))}",
                    "error",
                )
                return render_template(
                    "form.html", mode="edit", record={**(record or {}), **args}, het_table=het_table
                ), 400

            st_m, resp_m = kirim_post(f"{primary_node}/mine", {"broadcast": True}, timeout=60)
            if st_m != 200:
                flash(f"Mining blok update gagal: {resp_m.get('message')}", "error")
                return redirect(url_for("detail_page", batch_id=batch_id))

            sinkronkan_sqlite()
            blok = resp_m["block"]
            flag = resp["transaction"]["status_flag"]
            flash(
                f"Update berhasil dicatat di Blok #{blok['index']} (flag={flag}). "
                f"Nilai lama tetap tersimpan di riwayat blockchain.",
                "success",
            )
            return redirect(url_for("detail_page", batch_id=batch_id))

        if record is None:
            flash(f"Batch '{batch_id}' tidak ditemukan.", "error")
            return redirect(url_for("index"))
        return render_template("form.html", mode="edit", record=record, het_table=het_table)

    # ------------------------------------------------------------------
    # SOFT DELETE -> BLOCK BARU MENANDAI DELETED, TIDAK HAPUS BLOK (CP #5, #7)
    # ------------------------------------------------------------------
    @app.route("/delete/<batch_id>", methods=["POST"])
    def delete_record(batch_id):
        contract_addr = dapatkan_contract_address()
        if not contract_addr:
            flash("Smart contract belum dideploy.", "error")
            return redirect(url_for("index"))

        reason = request.form.get("reason", "Dinonaktifkan melalui aplikasi web").strip()
        tx_id = f"tx_delete_{uuid.uuid4().hex[:8]}"
        tx = operator_wallet.buat_tx_call_contract(
            tx_id, contract_addr, "delete_pengadaan", {"batch_id": batch_id, "reason": reason}
        )
        st, resp = kirim_post(f"{primary_node}/contracts/call", {"transaction": tx, "broadcast": True})
        if st != 201:
            flash(
                f"Delete DITOLAK oleh Smart Contract: {resp.get('message', resp.get('error'))}",
                "error",
            )
            return redirect(url_for("index"))

        st_m, resp_m = kirim_post(f"{primary_node}/mine", {"broadcast": True}, timeout=60)
        if st_m != 200:
            flash(f"Mining blok soft delete gagal: {resp_m.get('message')}", "error")
            return redirect(url_for("index"))

        sinkronkan_sqlite()
        blok = resp_m["block"]
        flash(
            f"Soft delete '{batch_id}' tercatat di Blok #{blok['index']}. "
            f"Data hilang dari daftar aktif, jejak tetap abadi di blockchain.",
            "success",
        )
        return redirect(url_for("index"))

    # ------------------------------------------------------------------
    # MENU INTEGRITAS, REPLAY SQLITE & JARINGAN MULTI-NODE (CP #8 - #12)
    # ------------------------------------------------------------------
    @app.route("/integrity", methods=["GET"])
    def integrity_page():
        st_v, val = kirim_get(f"{primary_node}/validate", timeout=5)
        validasi = val if st_v == 200 else {"valid": False, "alasan": "Node tidak terjangkau"}

        status_nodes = []
        for u in all_nodes:
            st_h, h = kirim_get(f"{u}/health", timeout=3)
            st_c, c = kirim_get(f"{u}/chain", timeout=3)
            st_vn, vn = kirim_get(f"{u}/validate", timeout=3)
            tip = c["chain"][-1]["hash"] if st_c == 200 and c.get("chain") else "-"
            genesis = c["chain"][0]["hash"] if st_c == 200 and c.get("chain") else "-"
            status_nodes.append(
                {
                    "url": u,
                    "online": st_h == 200,
                    "node_id": h.get("node_id", "-") if st_h == 200 else "OFFLINE",
                    "chain_length": h.get("chain_length", 0) if st_h == 200 else 0,
                    "pending_tx": h.get("pending_tx", 0) if st_h == 200 else 0,
                    "valid": vn.get("valid", False) if st_vn == 200 else False,
                    "genesis_hash": genesis,
                    "tip_hash": tip,
                }
            )

        aktif = list_records(db_path, status="ACTIVE")
        terhapus = list_records(db_path, status="DELETED")
        return render_template(
            "integrity.html",
            primary_node=primary_node,
            validasi=validasi,
            status_nodes=status_nodes,
            db_active_count=len(aktif),
            db_deleted_count=len(terhapus),
        )

    @app.route("/integrity/tamper", methods=["POST"])
    def integrity_tamper():
        idx = int(request.form.get("index", 1))
        st, resp = kirim_post(
            f"{primary_node}/debug/tamper",
            {"index": idx, "field": "unit_price", "value": 999999},
        )
        if st == 200:
            flash(f"Simulasi manipulasi dijalankan pada Blok #{idx}. Cek status validasi di bawah!", "error")
        else:
            flash(f"Gagal memanipulasi blok #{idx}: {resp.get('message')}", "error")
        return redirect(url_for("integrity_page"))

    @app.route("/integrity/clear-db", methods=["POST"])
    def integrity_clear_db():
        clear_db(db_path)
        flash("Basis data SQLite dikosongkan (0 baris). Klik 'Rebuild State dari Chain' untuk membangun ulang.", "info")
        return redirect(url_for("integrity_page"))

    @app.route("/integrity/rebuild", methods=["POST"])
    def integrity_rebuild():
        hasil, chain = sinkronkan_sqlite()
        if hasil is None:
            flash("Gagal mengambil rantai dari node utama.", "error")
        else:
            flash(
                f"Replay berhasil! SQLite dibangun ulang dari {hasil['blocks_replayed']} blok: "
                f"{hasil['contracts_rebuilt']} contract & {hasil['records_rebuilt']} record dipulihkan.",
                "success",
            )
        return redirect(url_for("integrity_page"))

    @app.route("/integrity/resolve", methods=["POST"])
    def integrity_resolve():
        ringkas = []
        for u in all_nodes:
            st, resp = kirim_get(f"{u}/nodes/resolve", timeout=10)
            if st == 200:
                ringkas.append(f"{u}: replaced={resp['replaced']} (len={resp['length']})")
            else:
                ringkas.append(f"{u}: OFFLINE")
        sinkronkan_sqlite()
        flash("Sinkronisasi /nodes/resolve selesai -> " + " | ".join(ringkas), "success")
        return redirect(url_for("integrity_page"))

    @app.route("/integrity/test-invalid-block", methods=["POST"])
    def integrity_test_invalid_block():
        st_c, c = kirim_get(f"{primary_node}/chain", timeout=5)
        if st_c != 200 or not c.get("chain"):
            flash("Node tidak terjangkau.", "error")
            return redirect(url_for("integrity_page"))
        ujung = c["chain"][-1]
        blok_palsu = {
            "index": ujung["index"] + 1,
            "timestamp": round(time.time(), 3),
            "transactions": [],
            "metadata": {
                "validator_node": "NODE-BGN",
                "validator_public_key": "",
                "authority_signature": "",
                "difficulty": 4,
                "mining_time_sec": 0.0,
            },
            "previous_hash": ujung["hash"],
            "nonce": 0,
        }
        blok_palsu["hash"] = hitung_hash(blok_palsu)
        st, resp = kirim_post(
            f"{primary_node}/blocks/receive",
            {"block": blok_palsu, "sender": "uji-web-non-pow"},
        )
        flash(
            f"Uji Blok Non-PoW -> HTTP {st} | code={resp.get('code')} | {resp.get('message')}",
            "success" if st == 400 and resp.get("code") == "INVALID POW" else "error",
        )
        return redirect(url_for("integrity_page"))

    return app


def main():
    ap = argparse.ArgumentParser(description="Aplikasi Web CRUD Blockchain MBG (Final Project / CP3)")
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=5000)
    ap.add_argument("--node", default="http://127.0.0.1:5001", help="URL node blockchain utama")
    ap.add_argument("--peers", default="http://127.0.0.1:5002,http://127.0.0.1:5003", help="URL node peer lain (pisah koma)")
    ap.add_argument("--db", default=DEFAULT_DB_PATH, help="Path file SQLite state cache")
    args = ap.parse_args()

    peers = [p.strip() for p in args.peers.split(",") if p.strip()]
    app = buat_web_app(node_url=args.node, peer_urls=peers, db_path=args.db)
    print(f"[WEB MBG] Aktif di http://{args.host}:{args.port} | terhubung ke node={args.node} | peers={peers}", flush=True)
    app.run(host=args.host, port=args.port, debug=False, use_reloader=False)


if __name__ == "__main__":
    main()
