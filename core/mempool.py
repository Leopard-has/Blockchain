"""
core/mempool.py - TransactionPool (mempool) untuk menampung transaksi pending sebelum mining.
"""
import copy
import threading


class TransactionPool:
    """Antrean transaksi MBG terverifikasi yang menunggu dimasukkan ke blok baru."""

    def __init__(self):
        self._items = []
        self._lock = threading.RLock()

    def count(self):
        with self._lock:
            return len(self._items)

    def has(self, tx_id):
        with self._lock:
            return any(t.get("tx_id") == tx_id for t in self._items)

    def add(self, tx):
        """Tambahkan transaksi ke pool jika belum ada. -> True jika baru ditambahkan."""
        with self._lock:
            tid = tx.get("tx_id")
            if self.has(tid):
                return False
            self._items.append(copy.deepcopy(tx))
            return True

    def list_all(self):
        """Kembalikan salinan seluruh transaksi pending di pool."""
        with self._lock:
            return copy.deepcopy(self._items)

    def take_batch(self, max_count=None):
        """Ambil daftar transaksi untuk dijadikan kandidat blok (tanpa menghapus dulu)."""
        with self._lock:
            if max_count is None:
                return copy.deepcopy(self._items)
            return copy.deepcopy(self._items[:max_count])

    def clear_mined(self, tx_ids):
        """Hapus transaksi yang sudah masuk ke blok dari pool."""
        ids = set(tx_ids)
        with self._lock:
            sebelum = len(self._items)
            self._items = [t for t in self._items if t.get("tx_id") not in ids]
            return sebelum - len(self._items)

    def clear(self):
        with self._lock:
            self._items.clear()
