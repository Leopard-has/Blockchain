# Blockchain Transparansi Pengadaan Bahan Pangan Program MBG

Versi final siap jalan dari sistem **Blockchain Transparansi Pengadaan Bahan Pangan Program Makan Bergizi Gratis (MBG)** — dibangun **100% from scratch** menggunakan Python 3 (`hashlib`, `json`, `sqlite3`, `ecdsa`, `flask`, `requests`, `pytest`) tanpa Ethereum, EVM, Solidity, gas fee, Web3.py, maupun pustaka blockchain pihak ketiga.

## Fitur Utama (Versi Final Lengkap)

- **Kriptografi & Identitas (`core/crypto.py`, `core/wallet.py`):** SHA-256 dengan JSON kanonik (`sort_keys=True, separators=(",",":")`), tanda tangan ECDSA `SECP256k1`, alamat pseudonim `MBG-...`, dan penyimpanan private key lokal (`keys/`).
- **Authority-Gated PoW + Longest-Chain (`core/block.py`, `core/mempool.py`, `core/blockchain.py`):** 3 node konsorsium terdaftar (`NODE-BGN`, `NODE-AUDITOR`, `NODE-DAERAH`) dengan `authority_signature`, *Proof of Work* (`0000`/`00000`), deteksi manipulasi blok lama, penolakan blok non-PoW (`HTTP 400 INVALID POW`), dan resolusi konflik *longest-chain rule*.
- **Aturan Domain MBG & Bukti Off-Chain (`core/domain_rules.py`, `storage/`):** Transaksi dua tahap *append-only* (`SHIPPED` → `RECEIVED`), deteksi otomatis mark-up HET (`ANOMALY_PRICE`), selisih volume (`DISCREPANCY`), serta replikasi dokumen off-chain + verifikasi `doc_hash`.
- **Smart Contract Mock-Up (`core/smart_contract.py`):** `MBGProcurementContract` (`SC-MBG-...`) dengan 3 fungsi pengubah state (`create_pengadaan`, `update_pengadaan`, `delete_pengadaan` soft delete) dan 3 fungsi pembaca state (`get_pengadaan`, `list_pengadaan`, `get_summary`). Aturan bisnis (batas keras `+50% HET`, anti-duplikat batch, larangan ubah data `DELETED`) ditegakkan di node sebelum masuk pool/blok.
- **Aplikasi Web CRUD Flask + SQLite Replay (`webapp/`):** Antarmuka web lengkap (Create, Read + Riwayat On-Chain, Update, Soft Delete, Verifikasi Chain, Simulasi Tamper, Kosongkan SQLite & Rebuild/Replay dari Chain, Sinkronisasi Multi-Node, dan Uji Blok Non-PoW), ditambah Web Explorer read-only di `/explorer`.

## Peta Branch Repositori

- `main` *(branch ini)* — **Versi final bersih siap jalan** dari keseluruhan proyek.
- `cp1` — Tahap Case Method 1 & Case Method 2 (Praktikum 1 & 2).
- `cp2` — Tahap Case Method 3 / Project Based 1 (11+1 Checkpoint).
- `cp3` — Tahap Praktikum 3 & Final Project lengkap beserta catatan dokumentasi.

## Instalasi & Verifikasi Cepat

```bash
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
pytest -v                        # Memastikan seluruh 11 pengujian otomatis lulus
```

## Menjalankan Sistem

### 1. Mode 4 Terminal (3 Node Konsorsium + Web CRUD)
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
Buka browser di **`http://127.0.0.1:5000`** (Web CRUD) dan **`http://127.0.0.1:5001/explorer`** (Blockchain Explorer).

### 2. Mode Docker Compose (Sekali Perintah)
```bash
docker compose up --build -d
```

### 3. Skrip Demo & Eksperimen Per Tahap
```bash
python praktikum1/demo_cm1_mbg.py              # Demo CM1 (Praktikum 1)
python experiments/exp0_hashing_avalanche.py   # CM2: SHA-256 & Avalanche Effect
python experiments/exp1_mbg_transactions.py    # CM2: Transaksi MBG 3 Node
python experiments/exp2_fork_longest_chain.py  # CM2: Fork & Longest-Chain Rule
python experiments/exp3_difficulty_bench.py    # CM2: Benchmark 0000 vs 00000
python cli/demo_cli.py --run-all               # CM3: 11 Checkpoint Otomatis
python cli/audit_cli.py --demo                 # CM3: CLI Auditor & doc_hash
python praktikum3/demo_praktikum3_contract.py  # Praktikum 3: Smart Contract Mock-Up
python cli/demo_cp3.py                         # Final Project: 12 Checkpoint Otomatis
```
