"""
storage/persistence.py - Simpan dan muat ledger blockchain ke file JSON lokal per node.

Fondasi kesiapan Tugas Besar (Sub-CPMK 6) agar data rantai dapat bertahan saat node restart.
"""
import json
import os

BASE_STORAGE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_LEDGER_DIR = os.path.join(BASE_STORAGE, "ledgers")


def path_ledger_node(node_id, ledger_dir=None):
    folder = ledger_dir or DEFAULT_LEDGER_DIR
    return os.path.join(folder, f"{node_id.lower()}.json")


def simpan_ledger(path, chain):
    """Simpan daftar blok ke file JSON secara atomik (tulis file sementara lalu rename)."""
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    tmp = f"{path}.tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(chain, f, indent=2, ensure_ascii=False)
    os.replace(tmp, path)


def muat_ledger(path):
    """Muat daftar blok dari file JSON jika tersedia, atau None jika belum ada."""
    if not os.path.exists(path):
        return None
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, list) and len(data) > 0 else None
    except (OSError, ValueError):
        return None
