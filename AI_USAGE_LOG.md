# AI Usage Log — Proyek Blockchain Transparansi Pengadaan MBG

Dokumen ini mencatat penggunaan asisten AI secara transparan selama pengerjaan proyek **Blockchain Transparansi Pengadaan Bahan Pangan Program MBG (Makan Bergizi Gratis)** untuk laporan Case Method 1, Case Method 2, Case Method 3, Praktikum 3, dan Final Project (Sub-CPMK 6).

## Prinsip & Batasan
- Seluruh logika inti blockchain dan smart contract mock-up ditulis **100% from scratch** menggunakan Python 3 (`hashlib`, `json`, `sqlite3`, `ecdsa`, `flask`, `requests`, `pytest`) tanpa Ethereum, EVM, Solidity, gas fee, Web3.py, Hyperledger, atau pustaka blockchain pihak ketiga.
- Gaya penulisan kode dijaga tetap modular, ringkas, dan mudah dipahami setiap anggota kelompok untuk sesi tanya jawab individu.
- Seluruh kode diuji dengan eksekusi langsung pada setiap checkpoint.

## Catatan Aktivitas

| Tahap / Branch | Ruang Lingkup Bantuan AI | Verifikasi yang Dilakukan |
| :--- | :--- | :--- |
| `main` | Setup awal repositori, `.gitignore`, `requirements.txt`, template log AI, dan `README.md` | Cek struktur Git & branch awal |
| `cp1` (CM1 & CM2) | Pembuatan `core/` dasar, `network/node_server.py`, `storage/het_reference.json`, Docker Compose 3 node, `praktikum1/demo_cm1_mbg.py`, `experiments/exp0`–`exp3`, dan `docs/` | Lulus eksekusi `demo_cm1_mbg.py`, `exp0`–`exp3`, dan `docker compose config` |
| `cp2` (CM3) | Upgrade modul penuh (`wallet`, `transaction`, `domain_rules`, `mempool`, `sync_client`, `offchain_store`, `persistence`), full REST API + `/explorer`, `cli/demo_cli.py`, `cli/audit_cli.py`, dan `tests/` | Lulus `pytest -v`, `cli/demo_cli.py --run-all`, dan `cli/audit_cli.py --demo` |
| `cp3` (Praktikum 3 & Final Project) | Pembuatan Smart Contract Mock-Up (`core/smart_contract.py`), endpoint `/contracts/*`, demo Praktikum 3 (`praktikum3/demo_praktikum3_contract.py`), lapisan SQLite state & replay (`webapp/db.py`), Web CRUD Flask (`webapp/app.py` + templates), `cli/demo_cp3.py`, `tests/test_final_project.py`, serta panduan Bagian A & B (`docs/PRAKTIKUM3_AND_FINAL_NOTES.md`) | Lulus 100% `pytest -v` (CP1–CP3), `praktikum3/demo_praktikum3_contract.py`, `cli/demo_cp3.py` (12 Checkpoint Final Project), `docker compose config`, dan cek zero forbidden imports |
