"""
praktikum1/demo_cm1_mbg.py - Demo Praktikum 1 (Case Method 1) domain Program MBG.

Mendemonstrasikan:
  1. Pembuatan identitas ECDSA (SUPPLIER & SPPG)
  2. Hashing dokumen off-chain (doc_hash)
  3. Transaksi dua tahap SHIPPED (100 kg) -> RECEIVED (92 kg, DISCREPANCY)
  4. Mining blok dengan Proof of Work & struktur header blok lengkap
  5. Validasi rantai (is_chain_valid() == True)
  6. Deteksi manipulasi 1 field blok lama (is_chain_valid() == False)
"""
import json
import os
import sys
import time

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from core.blockchain import Blockchain
from core.crypto import (
    alamat_dari_public_key,
    buat_keypair,
    sha256_file,
    sign_transaksi,
)


def buat_tx_mbg(
    tx_id,
    tx_type,
    priv_key,
    pub_key,
    role,
    batch_id,
    sppg_id,
    item_name,
    quantity,
    unit,
    unit_price,
    doc_hash,
    prev_tx_id=None,
):
    """Helper sederhana membuat dan menandatangani transaksi MBG."""
    tx = {
        "tx_id": tx_id,
        "tx_type": tx_type,
        "prev_tx_id": prev_tx_id,
        "batch_id": batch_id,
        "sender_address": alamat_dari_public_key(pub_key),
        "sender_role": role,
        "sppg_id": sppg_id,
        "item_name": item_name,
        "quantity": quantity,
        "unit": unit,
        "unit_price": unit_price,
        "doc_hash": doc_hash,
        "status_flag": "NORMAL",
        "timestamp": round(time.time(), 3),
        "public_key": pub_key,
    }
    tx["signature"] = sign_transaksi(priv_key, tx)
    return tx


def main():
    print("=" * 76)
    print("DEMO PRAKTIKUM 1 (CM1) - BLOCKCHAIN PENGADAAN BAHAN PANGAN PROGRAM MBG")
    print("=" * 76)

    # 1. Buat identitas Pemasok (SUPPLIER) dan SPPG penerima
    sup_priv, sup_pub = buat_keypair()
    sppg_priv, sppg_pub = buat_keypair()
    sup_addr = alamat_dari_public_key(sup_pub)
    sppg_addr = alamat_dari_public_key(sppg_pub)

    print("\n[1] IDENTITAS AKTOR (ECDSA SECP256k1)")
    print(f"  SUPPLIER alamat : {sup_addr} | pub={sup_pub[:28]}...")
    print(f"  SPPG     alamat : {sppg_addr} | pub={sppg_pub[:28]}...")

    # 2. Hitung doc_hash file bukti off-chain
    nota_kirim = os.path.join(ROOT_DIR, "storage", "sample_docs", "nota_pengiriman_batch001.txt")
    nota_terima = os.path.join(ROOT_DIR, "storage", "sample_docs", "berita_acara_terima_sppg01.txt")
    hash_kirim = sha256_file(nota_kirim)
    hash_terima = sha256_file(nota_terima)

    print("\n[2] HASH BUKTI OFF-CHAIN (SHA-256)")
    print(f"  Nota Pengiriman : {hash_kirim}")
    print(f"  Berita Terima   : {hash_terima}")

    # 3. Buat blockchain lokal & catat transaksi tahap 1 (SHIPPED 100 kg)
    bc = Blockchain(node_id="NODE-BGN", difficulty=4)

    tx_shipped = buat_tx_mbg(
        tx_id="tx_mbg_0001",
        tx_type="SHIPPED",
        priv_key=sup_priv,
        pub_key=sup_pub,
        role="SUPPLIER",
        batch_id="BATCH-PALU-001",
        sppg_id="SPPG-01-PALU",
        item_name="Beras Medium",
        quantity=100.0,
        unit="kg",
        unit_price=13500,
        doc_hash=hash_kirim,
    )
    ok, pesan, tx1_masuk = bc.tambah_transaksi(tx_shipped)
    print("\n[3] TRANSAKSI TAHAP 1 (SHIPPED 100 kg) -> MINE BLOK #1")
    print(f"  Status pool : {ok} ({pesan})")
    blok1, info1 = bc.mine_block()
    print(f"  Mining      : {info1}")

    # 4. Catat transaksi tahap 2 (RECEIVED 92 kg -> selisih -8.0 kg)
    tx_received = buat_tx_mbg(
        tx_id="tx_mbg_0002",
        tx_type="RECEIVED",
        priv_key=sppg_priv,
        pub_key=sppg_pub,
        role="SPPG",
        batch_id="BATCH-PALU-001",
        sppg_id="SPPG-01-PALU",
        item_name="Beras Medium",
        quantity=92.0,
        unit="kg",
        unit_price=13500,
        doc_hash=hash_terima,
        prev_tx_id="tx_mbg_0001",
    )
    ok, pesan, tx2_masuk = bc.tambah_transaksi(tx_received)
    print("\n[4] TRANSAKSI TAHAP 2 (RECEIVED 92 kg, prev_tx_id=tx_mbg_0001) -> MINE BLOK #2")
    print(f"  Status pool : {ok} ({pesan})")
    print(f"  Status Flag : {tx2_masuk['status_flag']}")
    blok2, info2 = bc.mine_block()
    print(f"  Mining      : {info2}")

    # 5. Tampilkan struktur lengkap header Blok #1 dan #2
    print("\n[5] STRUKTUR HEADER BLOK DI RANTAI")
    for b in bc.chain:
        ringkas = {
            "index": b["index"],
            "timestamp": b["timestamp"],
            "previous_hash": b["previous_hash"],
            "nonce": b["nonce"],
            "hash": b["hash"],
            "metadata": {
                "validator_node": b["metadata"]["validator_node"],
                "difficulty": b["metadata"]["difficulty"],
                "mining_time_sec": b["metadata"]["mining_time_sec"],
            },
            "jumlah_tx": len(b["transactions"]),
        }
        print(json.dumps(ringkas, indent=2))

    # 6. Validasi sebelum manipulasi
    print("\n[6] VALIDASI RANTAI KONDISI NORMAL")
    valid_awal = bc.is_chain_valid()
    print(f"  is_chain_valid() == {valid_awal}")
    assert valid_awal is True, "Rantai normal seharusnya valid!"

    # 7. Simulasi manipulasi 1 field pada Blok #1 (ubah harga 13500 -> 18000)
    print("\n[7] SIMULASI MANIPULASI BLOK LAMA (BLOK #1: unit_price 13500 -> 18000)")
    bc.chain[1]["transactions"][0]["unit_price"] = 18000
    hasil_tamper = bc.validasi_rantai()
    valid_setelah = bc.is_chain_valid()
    print(f"  is_chain_valid() == {valid_setelah}")
    print(f"  Blok rusak       : #{hasil_tamper['index_rusak']}")
    print(f"  Alasan           : {hasil_tamper['alasan']}")
    print(f"  Detail           : {hasil_tamper['detail']}")
    assert valid_setelah is False, "Manipulasi seharusnya terdeteksi!"

    print("\nDEMO PRAKTIKUM 1 (CM1) SELESAI - SEMUA VERIFIKASI LULUS.")


if __name__ == "__main__":
    main()
