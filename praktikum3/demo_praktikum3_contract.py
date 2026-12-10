"""
praktikum3/demo_praktikum3_contract.py - Demo Praktikum 3 (Smart Contract Mock-Up MBG).

Mendemonstrasikan:
  1. Deploy smart contract MBGProcurementContract -> cetak alamat contract (SC-MBG-...)
  2. Eksekusi fungsi pengubah state #1: create_pengadaan (normal & anomali peringatan)
  3. Penegakan aturan bisnis di contract: tolak harga > +50% HET & duplikat batch (tidak membuat blok!)
  4. Eksekusi fungsi pengubah state #2: update_pengadaan (catat penerimaan SPPG & selisih)
  5. Eksekusi fungsi pengubah state #3: delete_pengadaan (soft delete) + tolak update pasca-delete
  6. Eksekusi fungsi pembaca state: get_pengadaan, list_pengadaan, get_summary
  7. Uji ketahanan integritas: manipulasi blok lama -> is_chain_valid() == False
"""
import json
import os
import sys

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from core.blockchain import Blockchain
from core.smart_contract import ContractEngine
from core.wallet import Wallet


def main():
    print("=" * 78)
    print("DEMO PRAKTIKUM 3 - SMART CONTRACT MOCK-UP PENGADAAN BAHAN PANGAN MBG")
    print("=" * 78)

    bc = Blockchain(node_id="NODE-BGN", difficulty=4)
    supplier = Wallet("SUPPLIER-P3", role="SUPPLIER", simpan_file=False)

    # 1. Deploy Smart Contract
    print("\n[1] DEPLOY SMART CONTRACT (MBGProcurementContract)")
    tx_deploy = supplier.buat_tx_deploy_contract("tx_p3_deploy_01")
    ok, pesan, _ = bc.tambah_transaksi(tx_deploy)
    assert ok is True
    blok1, info1 = bc.mine_block()
    addr = tx_deploy["contract_address"]
    print(f"  Contract Address : {addr}")
    print(f"  Status           : {pesan}")
    print(f"  Mining           : {info1} | hash={blok1['hash'][:24]}...")

    # 2. Panggil fungsi pengubah state #1: create_pengadaan (SAH)
    print("\n[2] EKSEKUSI create_pengadaan() - DATA SAH (Beras Medium 100 kg @ Rp13.500)")
    tx_c1 = supplier.buat_tx_call_contract(
        "tx_p3_create_01",
        addr,
        "create_pengadaan",
        {
            "batch_id": "BATCH-MBG-101",
            "sppg_id": "SPPG-01-PALU",
            "item_name": "Beras Medium",
            "quantity": 100.0,
            "unit_price": 13500,
            "notes": "Pengiriman tahap 1",
        },
    )
    ok, pesan, _ = bc.tambah_transaksi(tx_c1)
    assert ok is True
    blok2, info2 = bc.mine_block()
    print(f"  Hasil  : {pesan}")
    print(f"  Mining : {info2}")

    # 3. Uji penegakan aturan bisnis oleh contract (HARUS DITOLAK & TIDAK BUAT BLOK)
    print("\n[3] UJI ATURAN BISNIS CONTRACT (HARGA EKSTREM > +50% HET -> HARUS DITOLAK)")
    panjang_sebelum = len(bc.chain)
    tx_ilegal = supplier.buat_tx_call_contract(
        "tx_p3_reject_01",
        addr,
        "create_pengadaan",
        {
            "batch_id": "BATCH-MBG-999",
            "sppg_id": "SPPG-01-PALU",
            "item_name": "Beras Medium",
            "quantity": 50.0,
            "unit_price": 25000,  # > +50% HET Rp13.500 (batas Rp20.250)
        },
    )
    ok_bad, alasan_bad, _ = bc.tambah_transaksi(tx_ilegal)
    print(f"  Diterima?     : {ok_bad}")
    print(f"  Alasan tolak  : {alasan_bad}")
    print(f"  Panjang chain : sebelum={panjang_sebelum} -> sesudah={len(bc.chain)} (tidak bertambah)")
    assert ok_bad is False and "CONTRACT REJECT" in alasan_bad
    assert len(bc.chain) == panjang_sebelum

    # 4. Panggil fungsi pengubah state #2: update_pengadaan (catat penerimaan 92 kg -> selisih -8.0kg)
    print("\n[4] EKSEKUSI update_pengadaan() - UPDATE PENERIMAAN SPPG (92 kg -> DISCREPANCY)")
    tx_u1 = supplier.buat_tx_call_contract(
        "tx_p3_update_01",
        addr,
        "update_pengadaan",
        {
            "batch_id": "BATCH-MBG-101",
            "received_qty": 92.0,
            "notes": "Diterima SPPG 92 kg (1 karung sobek)",
        },
    )
    ok, pesan, _ = bc.tambah_transaksi(tx_u1)
    assert ok is True
    blok3, info3 = bc.mine_block()
    print(f"  Hasil  : {pesan}")
    print(f"  Mining : {info3}")

    # 5. Panggil fungsi pengubah state #3: delete_pengadaan (soft delete) & uji tolak update setelahnya
    print("\n[5] EKSEKUSI delete_pengadaan() (SOFT DELETE) & TOLAK UPDATE SETELAH DELETE")
    tx_d1 = supplier.buat_tx_call_contract(
        "tx_p3_delete_01",
        addr,
        "delete_pengadaan",
        {"batch_id": "BATCH-MBG-101", "reason": "Batch ditutup setelah audit"},
    )
    ok, pesan, _ = bc.tambah_transaksi(tx_d1)
    assert ok is True
    blok4, info4 = bc.mine_block()
    print(f"  Soft Delete : {pesan} | {info4}")

    tx_u_after = supplier.buat_tx_call_contract(
        "tx_p3_update_after_del",
        addr,
        "update_pengadaan",
        {"batch_id": "BATCH-MBG-101", "unit_price": 14000},
    )
    ok_after, alasan_after, _ = bc.tambah_transaksi(tx_u_after)
    print(f"  Update pasca-delete : diterima={ok_after} | {alasan_after}")
    assert ok_after is False and "DELETED" in alasan_after

    # 6. Panggil fungsi pembaca state (replay dari chain!)
    print("\n[6] EKSEKUSI FUNGSI PEMBACA STATE (get_summary & get_pengadaan via Replay Chain)")
    engine_baru = ContractEngine(het_table=bc.domain.het_table).replay_from_chain(bc.chain)
    sc = engine_baru.contracts[addr]
    print("  Ringkasan Contract:", json.dumps(sc.get_summary(), indent=2))
    detail = sc.get_pengadaan("BATCH-MBG-101")
    print(f"  Status terkini BATCH-MBG-101 : {detail['record']['status']} | jumlah riwayat={len(detail['history'])}")
    for h in detail["history"]:
        print(f"    - Blok #{h['block_index']} | {h['action']:<6} | flag={h['status_flag']} | tx={h['tx_id']}")
    assert len(detail["history"]) == 3

    # 7. Uji ketahanan integritas (tamper Blok #2 -> deteksi otomatis)
    print("\n[7] UJI KETAHANAN INTEGRITAS (MANIPULASI BLOK #2)")
    assert bc.is_chain_valid() is True
    bc.chain[2]["transactions"][0]["args"]["unit_price"] = 99999
    val = bc.validasi_rantai()
    print(f"  Valid?     : {val['valid']}")
    print(f"  Blok rusak : #{val['index_rusak']} | {val['alasan']}")
    assert val["valid"] is False and val["index_rusak"] == 2

    print("\nDEMO PRAKTIKUM 3 SELESAI — SELURUH VERIFIKASI SMART CONTRACT LULUS.")


if __name__ == "__main__":
    main()
