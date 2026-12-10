# Blockchain Transparansi Pengadaan MBG — Branch `cp3` (Praktikum 3 & Final Project / Sub-CPMK 6)

Branch `cp3` merupakan muara seluruh praktikum (**Praktikum 1, 2, 3, Proyek Sub-CPMK 5, hingga Final Project Sub-CPMK 6**) pada domain **Transparansi Pengadaan Bahan Pangan Program MBG (Makan Bergizi Gratis)**.

Seluruh logika blockchain dan smart contract mock-up dibangun **100% from scratch** menggunakan Python 3 (`hashlib`, `json`, `sqlite3`, `ecdsa`, `flask`, `requests`, `pytest`) — tanpa Ethereum, EVM, Solidity, gas fee, Web3.py, maupun pustaka blockchain pihak ketiga.

## Arsitektur 4 Layer Final Project

1. **Aplikasi Web CRUD (`webapp/app.py` + `webapp/templates/`):** Antarmuka Flask untuk Create, Read + Riwayat Perubahan on-chain, Update, Soft Delete, Deploy Smart Contract, Verifikasi Chain, Replay SQLite, Sinkronisasi Multi-Node, dan Uji Tolak Blok Non-PoW.
2. **Basis Data State SQLite (`webapp/db.py`):** Menyimpan state terkini untuk pembacaan cepat; **dapat dikosongkan dan dibangun ulang 100% dari rantai blok (`rebuild_from_chain`)**.
3. **Smart Contract Mock-Up (`core/smart_contract.py`):** `MBGProcurementContract` dengan 3 fungsi pengubah state (`create_pengadaan`, `update_pengadaan`, `delete_pengadaan`) dan 3 fungsi pembaca state (`get_pengadaan`, `list_pengadaan`, `get_summary`). Aturan bisnis (batas maksimal harga +50% HET, duplikat batch, larangan update data `DELETED`) ditegakkan langsung oleh contract di node.
4. **Jaringan Multi-Node Blockchain (`core/` + `network/node_server.py`):** 3 node konsorsium (`NODE-BGN`, `NODE-AUDITOR`, `NODE-DAERAH`) dengan Authority-Gated PoW, broadcast blok/transaksi, dan *longest-chain rule*.

## Struktur Tambahan pada Branch `cp3`

```text
.
├── core/
│   └── smart_contract.py              # Smart Contract Mock-Up MBG + ContractEngine replay
├── praktikum3/
│   └── demo_praktikum3_contract.py    # Demo Praktikum 3 (deploy, call, reject, tamper)
├── webapp/
│   ├── db.py                          # SQLite state cache + clear_db() + rebuild_from_chain()
│   ├── app.py                         # Aplikasi Web CRUD Flask terhubung ke 3 node via REST API
│   └── templates/                     # base.html, index.html, form.html, detail.html, integrity.html
├── cli/
│   └── demo_cp3.py                    # Runner otomatis 12 checkpoint Final Project
├── tests/
│   └── test_final_project.py          # Integration test penuh 12 checkpoint Final Project
└── docs/
    └── PRAKTIKUM3_AND_FINAL_NOTES.md  # Panduan Bagian A (Praktikum 3 + tabel EVM) & Bagian B (Laporan Final)
```

*(Seluruh modul & skrip dari branch `cp1` dan `cp2` — `praktikum1/`, `experiments/`, `cli/demo_cli.py`, `cli/audit_cli.py`, `web/explorer.html`, dan suite `tests/` — tetap dipertahankan dan berjalan penuh.)*

## Cara Menjalankan Final Project (Demo Pertemuan ke-15)

### Opsi A — Lokal (4 Terminal: 3 Node + 1 Web Flask)
Aktifkan virtual environment (`source .venv/bin/activate`):

```bash
# Terminal 1 - NODE-BGN
python -m network.node_server --node-id NODE-BGN --port 5001 --peers http://127.0.0.1:5002,http://127.0.0.1:5003

# Terminal 2 - NODE-AUDITOR
python -m network.node_server --node-id NODE-AUDITOR --port 5002 --peers http://127.0.0.1:5001,http://127.0.0.1:5003

# Terminal 3 - NODE-DAERAH
python -m network.node_server --node-id NODE-DAERAH --port 5003 --peers http://127.0.0.1:5001,http://127.0.0.1:5002

# Terminal 4 - Aplikasi Web CRUD Flask + SQLite
python -m webapp.app --port 5000 --node http://127.0.0.1:5001 --peers http://127.0.0.1:5002,http://127.0.0.1:5003
```

Buka browser di **`http://127.0.0.1:5000`** berdampingan dengan terminal node untuk memperagakan **12 Checkpoint Demo** secara berurutan (panduan lengkap di [docs/PRAKTIKUM3_AND_FINAL_NOTES.md](docs/PRAKTIKUM3_AND_FINAL_NOTES.md)).

### Opsi B — Docker Compose (3 Node + WebApp sekaligus)
```bash
docker compose up --build -d
# Web CRUD MBG : http://127.0.0.1:5000
# Explorer     : http://127.0.0.1:5001/explorer
```

### Opsi C — Menjalankan Demo & Pengujian Otomatis
```bash
# Demo Praktikum 3 (Smart Contract Mock-Up)
python praktikum3/demo_praktikum3_contract.py

# Verifikasi otomatis 12 Checkpoint Final Project
python cli/demo_cp3.py

# Jalankan seluruh suite pengujian (CP1 + CP2 + CP3)
pytest -v
```

### Mode Lintas Mesin (Nilai Plus Kategori Sangat Baik)
Jalankan `NODE-BGN` & `webapp` di **Laptop A** (mis. `192.168.1.10`) dan `NODE-AUDITOR` di **Laptop B** (mis. `192.168.1.15`):
```bash
# Laptop A
python -m network.node_server --node-id NODE-BGN --host 0.0.0.0 --port 5001 \
  --self-url http://192.168.1.10:5001 --peers http://192.168.1.15:5002
python -m webapp.app --port 5000 --node http://192.168.1.10:5001 --peers http://192.168.1.15:5002

# Laptop B
python -m network.node_server --node-id NODE-AUDITOR --host 0.0.0.0 --port 5002 \
  --self-url http://192.168.1.15:5002 --peers http://192.168.1.10:5001
```
