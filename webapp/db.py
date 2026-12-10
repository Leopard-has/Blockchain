"""
webapp/db.py - Lapisan basis data SQLite sebagai state cache / indeks pembacaan cepat.

Prinsip arsitektur Final Project:
  - SQLite menyimpan kondisi terkini data agar halaman web cepat dibaca.
  - Sumber kebenaran (source of truth) tetap berada di rantai blockchain.
  - Basis data boleh dikosongkan (clear_db) dan dibangun ulang 100% dari rantai
    melalui fungsi rebuild_from_chain(db_path, chain).
"""
import os
import sqlite3

from core.smart_contract import ContractEngine

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_DB_PATH = os.path.join(BASE_DIR, "storage", "mbg_state.db")


def _koneksi(db_path):
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(db_path=DEFAULT_DB_PATH):
    """Buat tabel state SQLite jika belum ada."""
    with _koneksi(db_path) as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS contract_meta (
                contract_address TEXT PRIMARY KEY,
                contract_name TEXT NOT NULL,
                owner_address TEXT NOT NULL,
                deploy_block INTEGER NOT NULL,
                deploy_tx_id TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS pengadaan (
                batch_id TEXT PRIMARY KEY,
                sppg_id TEXT NOT NULL,
                item_name TEXT NOT NULL,
                quantity REAL NOT NULL,
                received_qty REAL,
                unit TEXT NOT NULL,
                unit_price REAL NOT NULL,
                status TEXT NOT NULL,
                status_flag TEXT NOT NULL,
                doc_hash TEXT NOT NULL,
                notes TEXT NOT NULL,
                contract_address TEXT NOT NULL,
                created_by TEXT NOT NULL,
                updated_by TEXT NOT NULL,
                last_block_index INTEGER NOT NULL,
                last_tx_id TEXT NOT NULL,
                created_at REAL NOT NULL,
                updated_at REAL NOT NULL
            );
            """
        )


def clear_db(db_path=DEFAULT_DB_PATH):
    """Kosongkan seluruh tabel state SQLite (untuk simulasi hapus DB sebelum replay)."""
    init_db(db_path)
    with _koneksi(db_path) as conn:
        conn.execute("DELETE FROM pengadaan")
        conn.execute("DELETE FROM contract_meta")


def rebuild_from_chain(db_path, chain, het_table=None):
    """Kosongkan SQLite lalu bangun ulang seluruh state 100% dari rantai blok (replay)."""
    init_db(db_path)
    engine = ContractEngine(het_table=het_table).replay_from_chain(chain)

    with _koneksi(db_path) as conn:
        conn.execute("DELETE FROM pengadaan")
        conn.execute("DELETE FROM contract_meta")

        total_rec = 0
        for addr, contract in engine.contracts.items():
            summary = contract.get_summary()
            conn.execute(
                """
                INSERT INTO contract_meta
                    (contract_address, contract_name, owner_address, deploy_block, deploy_tx_id)
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    summary["contract_address"],
                    summary["contract_name"],
                    summary["owner_address"],
                    summary["deploy_block"],
                    summary["deploy_tx_id"],
                ),
            )
            for r in contract.list_pengadaan(include_deleted=True):
                conn.execute(
                    """
                    INSERT INTO pengadaan (
                        batch_id, sppg_id, item_name, quantity, received_qty, unit,
                        unit_price, status, status_flag, doc_hash, notes, contract_address,
                        created_by, updated_by, last_block_index, last_tx_id, created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        r["batch_id"],
                        r["sppg_id"],
                        r["item_name"],
                        r["quantity"],
                        r["received_qty"],
                        r["unit"],
                        r["unit_price"],
                        r["status"],
                        r["status_flag"],
                        r["doc_hash"],
                        r["notes"],
                        addr,
                        r["created_by"],
                        r["updated_by"],
                        r["last_block_index"] or 0,
                        r["last_tx_id"],
                        r["created_at"],
                        r["updated_at"],
                    ),
                )
                total_rec += 1

    return {
        "contracts_rebuilt": len(engine.contracts),
        "records_rebuilt": total_rec,
        "blocks_replayed": len(chain),
    }


def get_active_contract(db_path=DEFAULT_DB_PATH):
    """Ambil metadata contract terbaru yang tersimpan di SQLite."""
    init_db(db_path)
    with _koneksi(db_path) as conn:
        row = conn.execute(
            "SELECT * FROM contract_meta ORDER BY deploy_block DESC LIMIT 1"
        ).fetchone()
        return dict(row) if row else None


def list_records(db_path=DEFAULT_DB_PATH, status="ACTIVE"):
    """Baca daftar data pengadaan dari SQLite (status: 'ACTIVE', 'DELETED', atau None untuk semua)."""
    init_db(db_path)
    with _koneksi(db_path) as conn:
        if status:
            rows = conn.execute(
                "SELECT * FROM pengadaan WHERE status = ? ORDER BY last_block_index DESC, batch_id ASC",
                (status,),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM pengadaan ORDER BY last_block_index DESC, batch_id ASC"
            ).fetchall()
        return [dict(r) for r in rows]


def get_record(db_path, batch_id):
    """Ambil satu record pengadaan berdasarkan batch_id dari SQLite."""
    init_db(db_path)
    with _koneksi(db_path) as conn:
        row = conn.execute("SELECT * FROM pengadaan WHERE batch_id = ?", (batch_id,)).fetchone()
        return dict(row) if row else None
