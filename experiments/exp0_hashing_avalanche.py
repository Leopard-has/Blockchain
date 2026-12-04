"""
experiments/exp0_hashing_avalanche.py - Eksperimen 0 CM2: Hashing SHA-256 & Avalanche Effect.

Membuktikan:
  1. Sifat Deterministik (input sama di-hash 2x menghasilkan digest identik)
  2. Sifat One-Way (ringkasan 64 hex tidak dapat dibalik ke data asli)
  3. Avalanche Effect (perbedaan 1 karakter pada harga 13500 vs 13501 mengubah ~50% bit)
  4. Hashing dokumen bukti off-chain (doc_hash)
"""
import os
import sys

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from core.crypto import canonical, sha256_file, sha256_obj


def hitung_beda_bit(hex_a, hex_b):
    """Hitung jumlah dan persentase bit yang berbeda antara dua hash SHA-256."""
    bin_a = bin(int(hex_a, 16))[2:].zfill(256)
    bin_b = bin(int(hex_b, 16))[2:].zfill(256)
    beda = sum(1 for a, b in zip(bin_a, bin_b) if a != b)
    return beda, (beda / 256.0) * 100.0


def main():
    print("=" * 78)
    print("EKSPERIMEN 0 (CM2) - SIMULASI SHA-256, DETERMINISME & AVALANCHE EFFECT")
    print("=" * 78)

    tx_asli = {
        "tx_id": "tx_mbg_0001",
        "tx_type": "SHIPPED",
        "batch_id": "BATCH-PALU-001",
        "sppg_id": "SPPG-01-PALU",
        "item_name": "Beras Medium",
        "quantity": 100.0,
        "unit": "kg",
        "unit_price": 13500,
    }
    tx_ubah_1_karakter = dict(tx_asli)
    tx_ubah_1_karakter["unit_price"] = 13501  # hanya beda 1 karakter: 0 -> 1

    # 1. Uji Deterministik
    hash_run1 = sha256_obj(tx_asli)
    hash_run2 = sha256_obj(tx_asli)
    print("\n[1] SIFAT DETERMINISTIK (Input identik di-hash 2 kali)")
    print(f"  Payload kanonik : {canonical(tx_asli).decode('utf-8')}")
    print(f"  Hash #1         : {hash_run1}")
    print(f"  Hash #2         : {hash_run2}")
    print(f"  Identik?        : {hash_run1 == hash_run2}")
    assert hash_run1 == hash_run2

    # 2. Uji One-Way (penjelasan ringkas + panjang tetap 256-bit)
    print("\n[2] SIFAT ONE-WAY & FIXED LENGTH")
    print(f"  Panjang input   : {len(canonical(tx_asli))} byte")
    print(f"  Panjang digest  : {len(hash_run1)} karakter hex (256 bit, tidak dapat dibalik)")

    # 3. Uji Avalanche Effect (beda 1 karakter: 13500 vs 13501)
    hash_beda = sha256_obj(tx_ubah_1_karakter)
    beda_bit, persen = hitung_beda_bit(hash_run1, hash_beda)
    print("\n[3] AVALANCHE EFFECT (Perbedaan hanya 1 karakter: unit_price 13500 vs 13501)")
    print(f"  {'Input A (13500)':16s} | {hash_run1}")
    print(f"  {'Input B (13501)':16s} | {hash_beda}")
    beda_hex = sum(1 for a, b in zip(hash_run1, hash_beda) if a != b)
    print(f"  Karakter hex berubah : {beda_hex}/64 ({beda_hex / 64 * 100:.2f}%)")
    print(f"  Bit berubah          : {beda_bit}/256 ({persen:.2f}%)")
    assert beda_bit > 80, "Avalanche effect seharusnya mengubah banyak bit!"

    # 4. Hashing file bukti off-chain
    nota = os.path.join(ROOT_DIR, "storage", "sample_docs", "nota_pengiriman_batch001.txt")
    doc_hash = sha256_file(nota)
    print("\n[4] HASHING DOKUMEN OFF-CHAIN (doc_hash)")
    print(f"  File            : {os.path.relpath(nota, ROOT_DIR)}")
    print(f"  SHA-256 doc_hash: {doc_hash}")

    print("\nEKSPERIMEN 0 SELESAI - SEMUA SIFAT SHA-256 TERBUKTI.")


if __name__ == "__main__":
    main()
