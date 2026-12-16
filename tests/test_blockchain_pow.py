"""Unit test mempool, PoW, authority signature, tamper detection, reject non-PoW & persistence."""
import time

from core.block import hitung_hash
from core.blockchain import Blockchain
from core.wallet import Wallet


def _buat_tx(wallet, tx_id, price=13500):
    return wallet.buat_transaksi(
        tx_id=tx_id,
        tx_type="SHIPPED",
        batch_id=f"BATCH-{tx_id}",
        sppg_id="SPPG-01",
        item_name="Beras Medium",
        quantity=50.0,
        unit="kg",
        unit_price=price,
        doc_hash="e" * 64,
    )


def test_mempool_pow_dan_tamper_detection():
    bc = Blockchain(node_id="NODE-BGN", difficulty=3)
    sup = Wallet("SUP-POW", role="SUPPLIER", simpan_file=False)

    bc.tambah_transaksi(_buat_tx(sup, "tx_p1"))
    assert bc.mempool.count() == 1

    blok1, _ = bc.mine_block()
    assert blok1 is not None
    assert blok1["hash"].startswith("000")
    assert bc.mempool.count() == 0
    assert len(bc.chain) == 2
    assert bc.is_chain_valid() is True

    # Tambah blok #2 lalu manipulasi blok #1
    bc.tambah_transaksi(_buat_tx(sup, "tx_p2"))
    bc.mine_block()
    assert bc.is_chain_valid() is True

    bc.chain[1]["transactions"][0]["unit_price"] = 999999
    hasil = bc.validasi_rantai()
    assert hasil["valid"] is False
    assert hasil["index_rusak"] == 1


def test_tolak_blok_non_pow_dan_non_validator():
    bc = Blockchain(node_id="NODE-DAERAH", difficulty=3)
    sup = Wallet("SUP-ATT", role="SUPPLIER", simpan_file=False)
    ujung = bc.chain[-1]

    # Blok buatan tanpa PoW (nonce=0)
    blok_non_pow = {
        "index": 1,
        "timestamp": round(time.time(), 3),
        "transactions": [_buat_tx(sup, "tx_att_1")],
        "metadata": {
            "validator_node": "NODE-BGN",
            "validator_public_key": bc.validator_whitelist["NODE-BGN"],
            "authority_signature": "00" * 32,
            "difficulty": 3,
            "mining_time_sec": 0.0,
        },
        "previous_hash": ujung["hash"],
        "nonce": 0,
    }
    blok_non_pow["hash"] = hitung_hash(blok_non_pow)

    ok, alasan, kode = bc.terima_blok_peer(blok_non_pow)
    assert ok is False
    assert kode == "invalid_pow"
    assert "INVALID POW" in alasan
    assert len(bc.chain) == 1

    # Node non-validator tidak boleh menambang
    bc_liar = Blockchain(node_id="NODE-LIAR", difficulty=2)
    bc_liar.tambah_transaksi(_buat_tx(sup, "tx_liar_1"))
    try:
        bc_liar.mine_block()
        assert False, "Node liar seharusnya gagal menambang"
    except PermissionError:
        pass


def test_persistence_simpan_dan_muat(tmp_path):
    path_json = str(tmp_path / "node_bgn.json")
    bc1 = Blockchain(node_id="NODE-BGN", difficulty=2, ledger_path=path_json)
    sup = Wallet("SUP-PERSIST", role="SUPPLIER", simpan_file=False)
    bc1.tambah_transaksi(_buat_tx(sup, "tx_pers_1"))
    bc1.mine_block()

    bc2 = Blockchain(node_id="NODE-BGN", difficulty=2, ledger_path=path_json)
    assert len(bc2.chain) == 2
    assert bc2.chain[-1]["hash"] == bc1.chain[-1]["hash"]
    assert bc2.is_chain_valid() is True
