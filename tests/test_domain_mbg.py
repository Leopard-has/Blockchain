"""Unit test aturan domain MBG: SHIPPED/RECEIVED, ANOMALY_PRICE, DISCREPANCY, & doc_hash."""
from core.blockchain import Blockchain
from core.wallet import Wallet
from storage.offchain_store import simpan_dan_replikasi, verify_doc


def test_anomaly_price_dan_discrepancy():
    bc = Blockchain(node_id="NODE-BGN", difficulty=2)
    sup = Wallet("SUP-DOM", role="SUPPLIER", simpan_file=False)
    sppg = Wallet("SPPG-DOM", role="SPPG", simpan_file=False)

    # 1. SHIPPED normal (Beras Medium HET 13500)
    tx_normal = sup.buat_transaksi(
        "tx_dom_1", "SHIPPED", "BATCH-1", "SPPG-01",
        "Beras Medium", 100.0, "kg", 13500, "1" * 64,
    )
    ok1, _, res1 = bc.tambah_transaksi(tx_normal)
    assert ok1 is True
    assert res1["status_flag"] == "NORMAL"

    # 2. SHIPPED mark-up harga > +15% HET (13500 * 1.15 = 15525 -> 16500 ANOMALY_PRICE)
    tx_markup = sup.buat_transaksi(
        "tx_dom_2", "SHIPPED", "BATCH-2", "SPPG-01",
        "Beras Medium", 50.0, "kg", 16500, "2" * 64,
    )
    ok2, _, res2 = bc.tambah_transaksi(tx_markup)
    assert ok2 is True
    assert res2["status_flag"] == "ANOMALY_PRICE"

    blok1, _ = bc.mine_block()
    assert blok1 is not None

    # 3. RECEIVED 92 kg vs SHIPPED 100 kg -> DISCREPANCY:-8.0kg
    tx_recv = sppg.buat_transaksi(
        "tx_dom_3", "RECEIVED", "BATCH-1", "SPPG-01",
        "Beras Medium", 92.0, "kg", 13500, "3" * 64, prev_tx_id="tx_dom_1",
    )
    ok3, _, res3 = bc.tambah_transaksi(tx_recv)
    assert ok3 is True
    assert res3["status_flag"] == "DISCREPANCY:-8.0kg"

    blok2, _ = bc.mine_block()
    assert blok2 is not None

    anomali = bc.daftar_anomali()
    flags = {a["status_flag"] for a in anomali}
    assert flags == {"ANOMALY_PRICE", "DISCREPANCY:-8.0kg"}


def test_validasi_role_dan_prev_tx_id():
    bc = Blockchain(node_id="NODE-BGN", difficulty=2)
    sup = Wallet("SUP-ROLE", role="SUPPLIER", simpan_file=False)
    sppg = Wallet("SPPG-ROLE", role="SPPG", simpan_file=False)

    # SPPG tidak boleh kirim SHIPPED
    tx_salah_role = sppg.buat_transaksi(
        "tx_bad_role", "SHIPPED", "B1", "SPPG-01",
        "Beras Medium", 10.0, "kg", 13500, "a" * 64,
    )
    ok, alasan, _ = bc.tambah_transaksi(tx_salah_role)
    assert ok is False
    assert "SUPPLIER" in alasan

    # RECEIVED tanpa prev_tx_id yang valid ditolak
    tx_tanpa_ref = sppg.buat_transaksi(
        "tx_no_ref", "RECEIVED", "B1", "SPPG-01",
        "Beras Medium", 10.0, "kg", 13500, "a" * 64, prev_tx_id="tx_tidak_ada",
    )
    ok2, alasan2, _ = bc.tambah_transaksi(tx_tanpa_ref)
    assert ok2 is False
    assert "prev_tx_id" in alasan2


def test_offchain_replikasi_dan_verifikasi_doc(tmp_path):
    dok = tmp_path / "nota.txt"
    dok.write_text("Nota MBG 100kg Beras Rp13500", encoding="utf-8")

    rep = simpan_dan_replikasi(str(dok), replica_root=str(tmp_path / "replicas"))
    assert "NODE-BGN" in rep["replicas"]
    assert "NODE-AUDITOR" in rep["replicas"]

    # File asli cocok
    hasil_ok = verify_doc(str(dok), rep["doc_hash"])
    assert hasil_ok["match"] is True

    # File dimodifikasi -> hash tidak cocok
    dok.write_text("Nota MBG 100kg Beras Rp18500", encoding="utf-8")
    hasil_bad = verify_doc(str(dok), rep["doc_hash"])
    assert hasil_bad["match"] is False
