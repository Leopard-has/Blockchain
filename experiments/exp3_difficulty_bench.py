"""
experiments/exp3_difficulty_bench.py - Eksperimen 3 CM2: Benchmark PoW Difficulty 4 vs 5.

Menjalankan penambangan berulang (default 3 iterasi) pada:
  - Difficulty 4 (prefix '0000')
  - Difficulty 5 (prefix '00000')
Lalu menampilkan tabel rapi berisi nonce, waktu mining (detik), rata-rata,
dan rasio peningkatan waktu komputasi.
"""
import argparse
import os
import sys
import time

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from core.blockchain import Blockchain
from core.crypto import alamat_dari_public_key, buat_keypair, sha256_str, sign_transaksi


def jalankan_uji(difficulty, iterasi):
    """Jalankan mining sebanyak `iterasi` kali pada tingkat difficulty tertentu."""
    bc = Blockchain(node_id="NODE-BGN", difficulty=difficulty)
    priv, pub = buat_keypair()
    hasil = []
    for i in range(1, iterasi + 1):
        tx = {
            "tx_id": f"tx_bench_d{difficulty}_{i}",
            "tx_type": "SHIPPED",
            "prev_tx_id": None,
            "batch_id": f"BATCH-BENCH-{i}",
            "sender_address": alamat_dari_public_key(pub),
            "sender_role": "SUPPLIER",
            "sppg_id": "SPPG-01-PALU",
            "item_name": "Beras Medium",
            "quantity": 100.0,
            "unit": "kg",
            "unit_price": 13500,
            "doc_hash": sha256_str(f"bench-{difficulty}-{i}"),
            "status_flag": "NORMAL",
            "timestamp": round(time.time(), 3),
            "public_key": pub,
        }
        tx["signature"] = sign_transaksi(priv, tx)
        bc.tambah_transaksi(tx)
        blok, _ = bc.mine_block()
        hasil.append(
            {
                "difficulty": difficulty,
                "iterasi": i,
                "nonce": blok["nonce"],
                "mining_time_sec": blok["metadata"]["mining_time_sec"],
                "hash": blok["hash"],
            }
        )
    return hasil


def main():
    ap = argparse.ArgumentParser(description="Eksperimen 3 CM2 - Benchmark PoW 0000 vs 00000")
    ap.add_argument("--iterasi", type=int, default=3, help="Jumlah iterasi per level difficulty")
    args = ap.parse_args()

    print("=" * 78)
    print("EKSPERIMEN 3 (CM2) - BENCHMARK PROOF OF WORK (DIFFICULTY 0000 vs 00000)")
    print("=" * 78)

    semua_hasil = {}
    for diff in (4, 5):
        print(f"\nMenjalankan {args.iterasi} iterasi untuk difficulty={diff} (target '{'0' * diff}') ...")
        semua_hasil[diff] = jalankan_uji(diff, args.iterasi)

    print("\n" + "-" * 78)
    print(f"{'Difficulty':<12} | {'Iter':<4} | {'Nonce':>12} | {'Waktu (detik)':>14} | {'Hash (20 hex awal)'}")
    print("-" * 78)
    rata_rata = {}
    for diff in (4, 5):
        baris = semua_hasil[diff]
        for r in baris:
            print(
                f"{'0' * diff + f' ({diff})':<12} | {r['iterasi']:<4} | "
                f"{r['nonce']:>12,} | {r['mining_time_sec']:>14.4f} | {r['hash'][:20]}..."
            )
        avg = sum(r["mining_time_sec"] for r in baris) / len(baris)
        avg_nonce = sum(r["nonce"] for r in baris) / len(baris)
        rata_rata[diff] = (avg, avg_nonce)
        print("-" * 78)
        print(
            f"RATA-RATA d={diff:<2} | {'':<4} | {avg_nonce:>12,.1f} | {avg:>14.4f} |"
        )
        print("-" * 78)

    avg4 = max(rata_rata[4][0], 1e-6)
    avg5 = rata_rata[5][0]
    rasio = avg5 / avg4
    print(f"\nRasio peningkatan waktu (d=5 / d=4) : {rasio:.2f}x (teoritis ~16x)")
    print("EKSPERIMEN 3 SELESAI.")


if __name__ == "__main__":
    main()
