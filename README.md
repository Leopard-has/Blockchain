# Blockchain Transparansi Pengadaan MBG — Branch `cp1` (CM1 & CM2)

Branch `cp1` berisi seluruh deliverables **Checkpoint 1** untuk **Case Method 1** (desain & demo Praktikum 1 domain MBG) dan **Case Method 2** (simulasi SHA-256/Avalanche, jaringan 3 node Docker Compose, dan 3 eksperimen wajib).

Dibangun **100% from scratch** menggunakan Python 3 + `ecdsa` + `flask` + `requests` (tanpa Ethereum, EVM, Solidity, Web3.py, atau pustaka blockchain pihak ketiga).

## Struktur Direktori (`cp1`)

```text
.
├── core/
│   ├── crypto.py              # SHA-256 string/obj/file & ECDSA keygen/sign/verify
│   ├── block.py               # Struktur Block, Genesis, hashing header, authority signature
│   └── blockchain.py          # Blockchain MBG, evaluasi HET & selisih, PoW, validasi, longest-chain
├── network/
│   └── node_server.py         # REST API Flask untuk 3 node konsorsium
├── storage/
│   ├── het_reference.json     # Referensi HET 6 komoditas bahan pangan MBG
│   └── sample_docs/           # File sampel nota untuk uji doc_hash off-chain
├── praktikum1/
│   └── demo_cm1_mbg.py        # Demo Praktikum 1 (CM1): SHIPPED/RECEIVED & deteksi manipulasi
├── experiments/
│   ├── exp0_hashing_avalanche.py  # Simulasi deterministik, one-way, avalanche 1 karakter
│   ├── exp1_mbg_transactions.py   # Eksperimen 1 CM2: transaksi normal, ANOMALY_PRICE, DISCREPANCY
│   ├── exp2_fork_longest_chain.py # Eksperimen 2 CM2: fork & resolusi longest-chain pada 3 node
│   └── exp3_difficulty_bench.py   # Eksperimen 3 CM2: benchmark difficulty 0000 vs 00000
├── docs/
│   ├── CM1_OUTLINE_NOTES.md
│   └── CM2_EXPERIMENT_GUIDE.md
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
└── AI_USAGE_LOG.md
```

## Instalasi

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## Cara Menjalankan

### 1. Demo Praktikum 1 (CM1)
```bash
python praktikum1/demo_cm1_mbg.py
```

### 2. Eksperimen CM2 (Mode Lokal Langsung)
```bash
python experiments/exp0_hashing_avalanche.py
python experiments/exp1_mbg_transactions.py
python experiments/exp2_fork_longest_chain.py
python experiments/exp3_difficulty_bench.py
```

### 3. Jaringan 3 Node dengan Docker Compose
```bash
docker compose up --build -d
curl http://127.0.0.1:5001/health
curl http://127.0.0.1:5002/health
curl http://127.0.0.1:5003/health
```

Jalankan eksperimen 1 & 2 terhadap container Docker:
```bash
python experiments/exp1_mbg_transactions.py --nodes http://127.0.0.1:5001 http://127.0.0.1:5002 http://127.0.0.1:5003
python experiments/exp2_fork_longest_chain.py --nodes http://127.0.0.1:5001 http://127.0.0.1:5002 http://127.0.0.1:5003
```

### 4. Endpoint REST API (`network/node_server.py`)
- `GET /health` — status node, jumlah blok, pool, peers
- `GET /chain` — seluruh rantai blok
- `GET /pool` — transaksi pending di pool
- `POST /transactions/new` — kirim transaksi MBG bertanda tangan
- `POST /mine` — tambang blok baru dengan PoW
- `POST /nodes/register` — daftarkan URL peer
- `GET /nodes/resolve` — sinkronisasi rantai dengan *longest-chain rule*
- `GET /validate` — validasi integritas seluruh rantai
- `POST /config/difficulty` — ubah tingkat kesulitan PoW
