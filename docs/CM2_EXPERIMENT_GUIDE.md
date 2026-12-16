# Panduan Eksperimen Case Method 2 (CM2) & 8 Checkpoint Praktikum 2

## 1. Menjalankan Jaringan 3 Node dengan Docker Compose

```bash
docker compose up --build -d
docker compose ps
```

Port yang aktif di host:
- `NODE-BGN` -> `http://127.0.0.1:5001`
- `NODE-AUDITOR` -> `http://127.0.0.1:5002`
- `NODE-DAERAH` -> `http://127.0.0.1:5003`

## 2. Checklist 8 Checkpoint Praktikum 2 (untuk Screenshot)

| # | Checkpoint | Perintah Uji (`curl` / Python) |
| :--- | :--- | :--- |
| 1 | Boot 3 node konsorsium | `curl http://127.0.0.1:5001/health` (ulangi untuk `5002`, `5003`) |
| 2 | Verifikasi Genesis Block identik | `curl http://127.0.0.1:5001/chain` & bandingkan hash blok `#0` di `5002`, `5003` |
| 3 | Registrasi peer antar-node | `curl -X POST http://127.0.0.1:5001/nodes/register -H "Content-Type: application/json" -d '{"nodes":["http://node-auditor:5002","http://node-daerah:5003"]}'` |
| 4 | Tambah transaksi MBG bertanda tangan | Jalankan `python experiments/exp1_mbg_transactions.py --nodes http://127.0.0.1:5001 http://127.0.0.1:5002 http://127.0.0.1:5003` |
| 5 | Mine blok dengan PoW | Tercakup otomatis pada `exp1` (`POST /mine`) |
| 6 | Sinkronisasi 3 node (`/nodes/resolve`) | Tercakup otomatis pada `exp1` (`GET /nodes/resolve`) |
| 7 | Simulasi Fork & Longest-Chain | `python experiments/exp2_fork_longest_chain.py --nodes http://127.0.0.1:5001 http://127.0.0.1:5002 http://127.0.0.1:5003` |
| 8 | Cek validitas rantai | `curl http://127.0.0.1:5001/validate` (ulangi untuk `5002`, `5003`) |

## 3. Menjalankan Seluruh Eksperimen CM2 (Mode Mandiri / Tanpa Docker)

Jika tidak menjalankan Docker, seluruh skrip eksperimen dapat dijalankan langsung dengan Python (skrip `exp1` dan `exp2` otomatis menyalakan 3 node lokal di background):

```bash
python experiments/exp0_hashing_avalanche.py
python experiments/exp1_mbg_transactions.py
python experiments/exp2_fork_longest_chain.py
python experiments/exp3_difficulty_bench.py
```

## 4. Menghentikan Container Docker

```bash
docker compose down
```
