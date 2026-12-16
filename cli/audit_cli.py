"""
cli/audit_cli.py - CLI Khusus Auditor Program MBG (BPKP / Pengawas Independen).

Fungsi:
  1. Menampilkan daftar seluruh transaksi bermasalah (ANOMALY_PRICE & DISCREPANCY)
     dari endpoint /audit/anomalies.
  2. Memverifikasi keaslian dokumen off-chain (nota/foto timbangan) dengan
     membandingkan SHA-256 file terhadap doc_hash di blockchain (/audit/verify-doc).

Penggunaan:
  python cli/audit_cli.py --node http://127.0.0.1:5002
  python cli/audit_cli.py --node http://127.0.0.1:5002 --verify-tx tx_001 --file storage/offchain_docs/nota_beras_batch001.txt
  python cli/audit_cli.py --demo
"""
import argparse
import os
import sys
import tempfile
import threading
import time

from werkzeug.serving import make_server

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from core.wallet import Wallet
from network.node_server import buat_app
from network.sync_client import kirim_get, kirim_post, kirim_transaksi
from storage.offchain_store import simpan_dan_replikasi

OFFCHAIN_DIR = os.path.join(ROOT_DIR, "storage", "offchain_docs")


def cetak_laporan_anomali(node_url):
    """Ambil dan cetak tabel transaksi ANOMALY_PRICE dan DISCREPANCY dari node."""
    st, data = kirim_get(f"{node_url.rstrip('/')}/audit/anomalies")
    if st != 200:
        print(f"[ERROR] Gagal mengambil data anomali dari {node_url}: HTTP {st} {data}")
        return []

    anomali = data.get("anomalies", [])
    print("\n" + "=" * 86)
    print(f"LAPORAN AUDIT ANOMALI PENGADAAN MBG ({node_url}) — Total: {len(anomali)}")
    print("=" * 86)
    if not anomali:
        print("  Tidak ditemukan anomali harga maupun selisih barang.")
        return []

    print(f"{'Blok':<5} | {'TX ID':<18} | {'Tipe':<8} | {'Komoditas':<16} | {'Qty':<9} | {'Harga':>10} | {'Flag'}")
    print("-" * 86)
    for a in anomali:
        print(
            f"#{a['block_index']:<4} | {a['tx_id']:<18} | {a['tx_type']:<8} | "
            f"{a['item_name'][:16]:<16} | {a['quantity']:<5}{a['unit']:<4} | "
            f"Rp{a['unit_price']:>8,.0f} | {a['status_flag']}"
        )
    print("-" * 86)
    return anomali


def verifikasi_dokumen_offchain(node_url, tx_id, file_path):
    """Verifikasi SHA-256 file lokal terhadap doc_hash transaksi di blockchain."""
    st, hasil = kirim_post(
        f"{node_url.rstrip('/')}/audit/verify-doc",
        {"tx_id": tx_id, "file_path": os.path.abspath(file_path)},
    )
    print(f"\n[VERIFIKASI DOC_HASH] tx_id={tx_id} | file={os.path.basename(file_path)}")
    if st != 200:
        print(f"  Status : GAGAL (HTTP {st}) -> {hasil.get('message')}")
        return False
    label = "COCOK (ASLI)" if hasil["match"] else "TIDAK COCOK (TERINDIKASI DIUBAH)"
    print(f"  Status        : {label}")
    print(f"  Hash On-Chain : {hasil['expected_hash']}")
    print(f"  Hash File     : {hasil['actual_hash']}")
    print(f"  Keterangan    : {hasil['reason']}")
    return hasil["match"]


def jalankan_mode_demo():
    """Demo mandiri auditor: catat anomali harga + selisih lalu uji doc_hash asli vs diubah."""
    port = 5302
    url = f"http://127.0.0.1:{port}"
    app = buat_app(node_id="NODE-AUDITOR", difficulty=4, self_url=url)
    srv = make_server("127.0.0.1", port, app, threaded=True)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    time.sleep(0.25)

    try:
        sup = Wallet("SUPPLIER-AUDIT", role="SUPPLIER", simpan_file=False)
        sppg = Wallet("SPPG-AUDIT", role="SPPG", simpan_file=False)

        nota_asli = os.path.join(OFFCHAIN_DIR, "nota_beras_batch001.txt")
        nota_markup = os.path.join(OFFCHAIN_DIR, "nota_beras_markup_batch002.txt")
        nota_terima = os.path.join(OFFCHAIN_DIR, "berita_acara_terima_sppg01.txt")

        rep1 = simpan_dan_replikasi(nota_asli)
        rep2 = simpan_dan_replikasi(nota_markup)
        rep3 = simpan_dan_replikasi(nota_terima)

        tx1 = sup.buat_transaksi(
            "tx_audit_001", "SHIPPED", "BATCH-AUD-01", "SPPG-01-PALU",
            "Beras Medium", 100.0, "kg", 13500, rep1["doc_hash"],
        )
        tx2 = sup.buat_transaksi(
            "tx_audit_002", "SHIPPED", "BATCH-AUD-02", "SPPG-01-PALU",
            "Beras Medium", 50.0, "kg", 16500, rep2["doc_hash"],
        )
        kirim_transaksi(url, tx1, broadcast=False)
        kirim_transaksi(url, tx2, broadcast=False)
        kirim_post(f"{url}/mine", {"broadcast": False}, timeout=30)

        tx3 = sppg.buat_transaksi(
            "tx_audit_003", "RECEIVED", "BATCH-AUD-01", "SPPG-01-PALU",
            "Beras Medium", 92.0, "kg", 13500, rep3["doc_hash"], prev_tx_id="tx_audit_001",
        )
        kirim_transaksi(url, tx3, broadcast=False)
        kirim_post(f"{url}/mine", {"broadcast": False}, timeout=30)

        anomali = cetak_laporan_anomali(url)
        flags = {a["status_flag"] for a in anomali}
        assert "ANOMALY_PRICE" in flags and "DISCREPANCY:-8.0kg" in flags

        # Uji 1: file off-chain asli -> COCOK
        cocok_asli = verifikasi_dokumen_offchain(url, "tx_audit_001", nota_asli)
        assert cocok_asli is True

        # Uji 2: salinan file dimodifikasi 1 karakter -> TIDAK COCOK
        with tempfile.NamedTemporaryFile("w", suffix="_nota_palsu.txt", delete=False, encoding="utf-8") as tmp:
            with open(nota_asli, "r", encoding="utf-8") as src:
                tmp.write(src.read().replace("13.500", "18.500"))
            path_palsu = tmp.name

        try:
            cocok_palsu = verifikasi_dokumen_offchain(url, "tx_audit_001", path_palsu)
            assert cocok_palsu is False
        finally:
            os.remove(path_palsu)

        print("\n[PASS] AUDIT CLI DEMO SELESAI — ANOMALY_PRICE, DISCREPANCY & VERIFIKASI DOC_HASH TERVERIFIKASI.")
    finally:
        srv.shutdown()


def main():
    ap = argparse.ArgumentParser(description="CLI Auditor Program MBG")
    ap.add_argument("--node", default="http://127.0.0.1:5002", help="URL node auditor")
    ap.add_argument("--verify-tx", default=None, help="tx_id yang ingin diverifikasi dokumennya")
    ap.add_argument("--file", default=None, help="Path file off-chain untuk dibandingkan dengan doc_hash")
    ap.add_argument("--demo", action="store_true", help="Jalankan simulasi audit mandiri")
    args = ap.parse_args()

    if args.demo:
        jalankan_mode_demo()
        return

    cetak_laporan_anomali(args.node)
    if args.verify_tx and args.file:
        ok = verifikasi_dokumen_offchain(args.node, args.verify_tx, args.file)
        sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
