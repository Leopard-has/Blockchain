"""
core/domain_rules.py - Validator aturan bisnis domain Program MBG.

Aturan utama:
  1. SHIPPED  : cek unit_price terhadap tabel acuan HET (storage/het_reference.json).
                Jika melebihi toleransi (default +15%), transaksi TETAP dicatat
                sebagai bukti audit dengan status_flag = 'ANOMALY_PRICE'.
  2. RECEIVED : cocokkan prev_tx_id dengan transaksi SHIPPED sebelumnya.
                Jika quantity berbeda, tandai status_flag = 'DISCREPANCY:<selisih><unit>'.
"""
import json
import os

DEFAULT_HET_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "storage",
    "het_reference.json",
)


def muat_het(path=None):
    """Muat tabel acuan HET dari file JSON."""
    target = path or DEFAULT_HET_PATH
    if not os.path.exists(target):
        return {}
    with open(target, "r", encoding="utf-8") as f:
        return json.load(f)


def cari_transaksi(tx_id, chain, pool=()):
    """Cari transaksi berdasarkan tx_id di dalam chain maupun pool."""
    if not tx_id:
        return None
    for blok in chain:
        for tx in blok.get("transactions", []):
            if tx.get("tx_id") == tx_id:
                return tx
    for tx in pool:
        if tx.get("tx_id") == tx_id:
            return tx
    return None


class DomainValidator:
    """Evaluasi aturan pengadaan bahan pangan MBG (HET & selisih pengiriman)."""

    def __init__(self, het_path=None):
        self.het_table = muat_het(het_path)

    def batas_harga(self, item_name):
        """Kembalikan (het_price, max_allowed_price) atau (None, None) jika item belum terdaftar."""
        info = self.het_table.get(item_name)
        if not info:
            return None, None
        het = float(info["het_price"])
        toleransi = float(info.get("max_tolerance_percent", 15))
        return het, round(het * (1.0 + toleransi / 100.0), 2)

    def validasi_role(self, tx):
        """Pastikan peran pengirim sesuai jenis transaksi (SHIPPED=SUPPLIER, RECEIVED=SPPG)."""
        tx_type = tx.get("tx_type")
        role = tx.get("sender_role")
        if tx_type == "SHIPPED" and role != "SUPPLIER":
            return False, "transaksi SHIPPED hanya boleh dibuat oleh role SUPPLIER"
        if tx_type == "RECEIVED" and role != "SPPG":
            return False, "transaksi RECEIVED hanya boleh dibuat oleh role SPPG"
        return True, "role sesuai"

    def evaluasi(self, tx, chain, pool=()):
        """Hitung status_flag deterministik transaksi -> (ok, alasan, status_flag)."""
        ok_role, alasan_role = self.validasi_role(tx)
        if not ok_role:
            return False, alasan_role, "INVALID"

        tx_type = tx.get("tx_type")
        if tx_type == "SHIPPED":
            het, batas = self.batas_harga(tx.get("item_name", ""))
            harga = float(tx.get("unit_price", 0))
            if batas is not None and harga > batas:
                return (
                    True,
                    f"peringatan mark-up harga Rp{harga:,.0f} > batas HET Rp{batas:,.0f} (HET Rp{het:,.0f})",
                    "ANOMALY_PRICE",
                )
            return True, "harga sesuai acuan HET", "NORMAL"

        if tx_type == "RECEIVED":
            prev_id = tx.get("prev_tx_id")
            shipped = cari_transaksi(prev_id, chain, pool)
            if shipped is None:
                return False, f"prev_tx_id '{prev_id}' tidak ditemukan pada transaksi SHIPPED", "INVALID"
            if shipped.get("tx_type") != "SHIPPED":
                return False, f"prev_tx_id '{prev_id}' bukan transaksi SHIPPED", "INVALID"

            qty_kirim = float(shipped.get("quantity", 0))
            qty_terima = float(tx.get("quantity", 0))
            selisih = round(qty_terima - qty_kirim, 2)
            if selisih != 0:
                unit = tx.get("unit", shipped.get("unit", ""))
                flag = f"DISCREPANCY:{selisih:+.1f}{unit}"
                return (
                    True,
                    f"selisih kuantitas terdeteksi (kirim {qty_kirim}{unit}, terima {qty_terima}{unit})",
                    flag,
                )
            return True, "jumlah penerimaan cocok dengan pengiriman", "NORMAL"

        return False, f"tx_type tidak dikenal: {tx_type}", "INVALID"
