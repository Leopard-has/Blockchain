"""
storage/offchain_store.py - Simulasi penyimpanan bukti off-chain (nota/foto) & replikasi.

File bukti fisik (misal surat jalan atau foto timbangan) disimpan di luar blockchain,
direplikasi ke direktori NODE-BGN dan NODE-AUDITOR, sementara hash SHA-256 (doc_hash)
dicatat pada transaksi blockchain agar integritas dokumen selalu bisa diverifikasi.
"""
import os
import shutil

from core.crypto import sha256_file

BASE_STORAGE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_REPLICA_ROOT = os.path.join(BASE_STORAGE, "offchain_replicas")
REPLICA_NODES = ("NODE-BGN", "NODE-AUDITOR")


def simpan_dan_replikasi(sumber_path, nama_simpan=None, replica_root=None):
    """Salin file bukti ke replika NODE-BGN & NODE-AUDITOR lalu kembalikan doc_hash & path."""
    if not os.path.isfile(sumber_path):
        raise FileNotFoundError(f"file dokumen tidak ditemukan: {sumber_path}")

    akar = replica_root or DEFAULT_REPLICA_ROOT
    nama = nama_simpan or os.path.basename(sumber_path)
    doc_hash = sha256_file(sumber_path)

    hasil_path = {}
    for nid in REPLICA_NODES:
        folder = os.path.join(akar, nid)
        os.makedirs(folder, exist_ok=True)
        tujuan = os.path.join(folder, f"{doc_hash[:12]}_{nama}")
        shutil.copy2(sumber_path, tujuan)
        hasil_path[nid] = tujuan

    return {
        "doc_hash": doc_hash,
        "filename": nama,
        "replicas": hasil_path,
    }


def verify_doc(file_path, expected_doc_hash):
    """Bandingkan SHA-256 file off-chain terhadap doc_hash di blockchain."""
    if not os.path.isfile(file_path):
        return {
            "match": False,
            "reason": f"file tidak ditemukan: {file_path}",
            "actual_hash": None,
            "expected_hash": expected_doc_hash,
        }
    aktual = sha256_file(file_path)
    cocok = aktual == expected_doc_hash
    return {
        "match": cocok,
        "reason": "dokumen asli (hash cocok 100%)" if cocok else "DOKUMEN BERUBAH (hash tidak cocok!)",
        "actual_hash": aktual,
        "expected_hash": expected_doc_hash,
    }
