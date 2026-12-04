# AI Usage Log — Proyek Blockchain Transparansi Pengadaan MBG

Dokumen ini mencatat penggunaan asisten AI secara transparan selama pengerjaan proyek **Blockchain Transparansi Pengadaan Bahan Pangan Program MBG (Makan Bergizi Gratis)** untuk keperluan laporan Case Method 1, Case Method 2, dan Case Method 3.

## Prinsip & Batasan
- Seluruh logika inti blockchain ditulis **100% from scratch** menggunakan Python 3 (`hashlib`, `json`, `ecdsa`, `flask`, `requests`, `pytest`) tanpa Ethereum, EVM, Solidity, Web3.py, Hyperledger, atau pustaka blockchain pihak ketiga.
- Gaya penulisan kode dijaga tetap modular, ringkas, dan mudah dipahami setiap anggota kelompok untuk sesi tanya jawab individu.
- Seluruh kode diuji dengan eksekusi langsung (`demo_cm1_mbg.py`, `exp0`–`exp3`, `cli/demo_cli.py --run-all`, `cli/audit_cli.py --demo`, dan `pytest -v`).

## Catatan Aktivitas

| Tahap / Branch | Ruang Lingkup Bantuan AI | Verifikasi yang Dilakukan |
| :--- | :--- | :--- |
| `main` | Setup awal repositori, `.gitignore`, `requirements.txt`, template log AI, dan `README.md` | Cek struktur Git & branch awal |
| `cp1` (CM1 & CM2) | Pembuatan `core/crypto.py`, `core/block.py`, `core/blockchain.py`, `network/node_server.py`, `storage/het_reference.json`, `Dockerfile`, `docker-compose.yml`, `praktikum1/demo_cm1_mbg.py`, `experiments/exp0`–`exp3`, dan catatan `docs/` | Lulus eksekusi `demo_cm1_mbg.py`, `exp0`–`exp3` (termasuk 3 node lokal & fork longest-chain), serta `docker compose config` |
| `cp2` (CM3 & Sub-CPMK 6) | Upgrade modul penuh (`wallet`, `transaction`, `domain_rules`, `mempool`, `sync_client`, `offchain_store`, `persistence`), full REST API + `/explorer`, `cli/demo_cli.py` (11+1 checkpoint + mode LAN), `cli/audit_cli.py`, dan suite `tests/` | Lulus 100% `pytest -v`, `cli/demo_cli.py --run-all` (Checkpoint #1–#11 PASS), `cli/audit_cli.py --demo`, dan pemeriksaan tidak ada impor pustaka blockchain terlarang |
