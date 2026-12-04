"""Unit test kriptografi: SHA-256, Avalanche Effect, ECDSA keygen & verifikasi signature."""
import copy

from core.crypto import (
    alamat_dari_public_key,
    buat_keypair,
    sha256_obj,
    verifikasi_signature_transaksi,
)
from core.wallet import Wallet


def test_hashing_deterministik_dan_avalanche():
    tx_a = {"tx_id": "tx1", "item_name": "Beras Medium", "unit_price": 13500}
    tx_b = {"tx_id": "tx1", "item_name": "Beras Medium", "unit_price": 13501}

    h1 = sha256_obj(tx_a)
    h2 = sha256_obj(tx_a)
    h_beda = sha256_obj(tx_b)

    assert h1 == h2
    assert len(h1) == 64
    assert h1 != h_beda

    bin_a = bin(int(h1, 16))[2:].zfill(256)
    bin_b = bin(int(h_beda, 16))[2:].zfill(256)
    beda_bit = sum(1 for a, b in zip(bin_a, bin_b) if a != b)
    assert beda_bit > 80


def test_keygen_dan_alamat_mbg():
    priv, pub = buat_keypair()
    addr = alamat_dari_public_key(pub)
    assert len(priv) == 64
    assert len(pub) == 128
    assert addr.startswith("MBG-")
    assert len(addr) == 20


def test_signature_transaksi_valid_dan_palsu():
    w = Wallet("SUP-TEST", role="SUPPLIER", simpan_file=False)
    tx = w.buat_transaksi(
        tx_id="tx_sig_1",
        tx_type="SHIPPED",
        batch_id="BATCH-01",
        sppg_id="SPPG-01",
        item_name="Beras Medium",
        quantity=100.0,
        unit="kg",
        unit_price=13500,
        doc_hash="a" * 64,
    )
    ok, _ = verifikasi_signature_transaksi(tx)
    assert ok is True

    # Ubah status_flag TIDAK merusak signature (dievaluasi deterministik validator)
    tx_flag = copy.deepcopy(tx)
    tx_flag["status_flag"] = "ANOMALY_PRICE"
    assert verifikasi_signature_transaksi(tx_flag)[0] is True

    # Ubah unit_price TANPA sign ulang WAJIB ditolak
    tx_palsu = copy.deepcopy(tx)
    tx_palsu["unit_price"] = 18000
    ok_bad, alasan = verifikasi_signature_transaksi(tx_palsu)
    assert ok_bad is False
    assert "INVALID SIGNATURE" in alasan
