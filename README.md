# Blockchain Transparansi Pengadaan MBG — Branch `cp2` (CM3 Lengkap & Siap Tugas Besar)

Prototipe lengkap **Blockchain Transparansi Pengadaan Bahan Pangan Program MBG (Makan Bergizi Gratis)** yang dibangun **100% from scratch** dengan Python 3 (`hashlib`, `json`, `ecdsa`, `flask`, `requests`, `pytest`) — tanpa Ethereum, EVM, Solidity, Web3.py, Hyperledger, atau pustaka blockchain pihak ketiga.

Branch `cp2` mempertahankan seluruh skrip Praktikum 1 (`praktikum1/`) dan eksperimen CM2 (`experiments/`) dari `cp1`, sekaligus melengkapi seluruh 8 fitur inti CM3, 11+1 Checkpoint demo, CLI Auditor, penyimpanan off-chain & persistensi ledger, suite pengujian `pytest`, serta Web Explorer read-only (`/explorer`).

## Struktur Direktori (`cp2`)

```text
.
├── core/
│   ├── crypto.py              # SHA-256 string/obj/file, ECDSA keygen, sign/verify, alamat MBG-...
│   ├── wallet.py              # Wallet aktor (SUPPLIER/SPPG) & IdentityRegistry konsorsium
│   ├── transaction.py         # Struktur & validasi transaksi dua tahap (SHIPPED / RECEIVED)
│   ├── domain_rules.py        # DomainValidator MBG: cek HET (ANOMALY_PRICE) & selisih (DISCREPANCY)
│   ├── block.py               # Struktur Block, Genesis, hashing header, PoW & authority check
│   ├── mempool.py             # TransactionPool (add, list, clear mined tx)
│   └── blockchain.py          # Blockchain lengkap: Authority-Gated PoW, tamper detection, longest-chain
├── network/
│   ├── node_server.py         # Full REST API Flask (0.0.0.0) + broadcast + /explorer
│   └── sync_client.py         # Helper HTTP client untuk broadcast, sync & uji lintas laptop
├── storage/
│   ├── het_reference.json     # Referensi HET 6 komoditas pangan MBG
│   ├── offchain_store.py      # Replikasi bukti off-chain ke BGN & Auditor + verify_doc()
│   ├── persistence.py         # Simpan/muat ledger JSON lokal per node
│   ├── offchain_docs/         # Dokumen nota pengiriman & berita acara terima
│   └── sample_docs/           # Dokumen sampel dari CP1
├── cli/
│   ├── demo_cli.py            # CLI Interaktif (menu 1-12) & Otomatis (--run-all) + LAN (--lan-peer)
│   └── audit_cli.py           # CLI Auditor: cek ANOMALY_PRICE, DISCREPANCY & verifikasi doc_hash
├── web/
│   └── explorer.html          # Read-only Web Explorer ringan (dilayani di GET /explorer)
├── tests/
│   ├── test_crypto_tx.py
│   ├── test_domain_mbg.py
│   ├── test_blockchain_pow.py
│   └── test_network_sync.py
├── praktikum1/                # Dipertahankan dari cp1 (CM1)
├── experiments/               # Dipertahankan dari cp1 (CM2)
├── docs/                      # Catatan outline CM1 & panduan CM2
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

### 1. Jalankan Pengujian Otomatis (`pytest`)
```bash
pytest -v
```

### 2. Demo 11+1 Checkpoint CM3 (`cli/demo_cli.py`)
- **Mode Otomatis (paling cepat, langsung menyalakan 3 node lokal):**
  ```bash
  python cli/demo_cli.py --run-all
  ```
- **Mode Interaktif (menu `[1]`–`[12]` untuk demo satu per satu di depan dosen):**
  ```bash
  python cli/demo_cli.py
  ```
- **Terhadap 3 node yang sudah berjalan (terminal terpisah atau Docker Compose):**
  ```bash
  python cli/demo_cli.py --run-all --nodes http://127.0.0.1:5001 http://127.0.0.1:5002 http://127.0.0.1:5003
  ```

### 3. Menjalankan 3 Node Lokal di Terminal Terpisah
```bash
# Terminal 1 - NODE-BGN
python -m network.node_server --node-id NODE-BGN --port 5001 --peers http://127.0.0.1:5002,http://127.0.0.1:5003

# Terminal 2 - NODE-AUDITOR
python -m network.node_server --node-id NODE-AUDITOR --port 5002 --peers http://127.0.0.1:5001,http://127.0.0.1:5003

# Terminal 3 - NODE-DAERAH
python -m network.node_server --node-id NODE-DAERAH --port 5003 --peers http://127.0.0.1:5001,http://127.0.0.1:5002
```
Tambahkan `--persist` bila ingin ledger otomatis tersimpan di `storage/ledgers/<node_id>.json`.

### 4. Menjalankan 3 Node dengan Docker Compose & Web Explorer
```bash
docker compose up --build -d
```
Buka Web Explorer read-only di browser:
- `http://127.0.0.1:5001/explorer` (`NODE-BGN`)
- `http://127.0.0.1:5002/explorer` (`NODE-AUDITOR`)
- `http://127.0.0.1:5003/explorer` (`NODE-DAERAH`)

### 5. CLI Auditor (`cli/audit_cli.py`)
```bash
# Mode simulasi mandiri (uji ANOMALY_PRICE, DISCREPANCY, & doc_hash asli vs diubah)
python cli/audit_cli.py --demo

# Audit terhadap node aktif
python cli/audit_cli.py --node http://127.0.0.1:5002
python cli/audit_cli.py --node http://127.0.0.1:5002 --verify-tx <TX_ID> --file storage/offchain_docs/nota_beras_batch001.txt
```

### 6. Bonus Checkpoint #12 — Setup Lintas 2 Laptop (LAN / Hotspot)
1. Hubungkan **Laptop A** dan **Laptop B** ke jaringan Wi-Fi / hotspot HP yang sama.
2. Cek IP LAN masing-masing (Linux/macOS: `ip addr` / `ifconfig`, Windows: `ipconfig`). Misal:
   - Laptop A: `192.168.1.10`
   - Laptop B: `192.168.1.15`
3. Pastikan firewall mengizinkan koneksi masuk pada port `5001`–`5003` (misal Linux `sudo ufw allow 5001:5003/tcp`, atau Windows Defender Firewall -> Allow Python / port TCP `5001-5003`).
4. Jalankan `NODE-BGN` di **Laptop A** (bind `0.0.0.0`):
   ```bash
   python -m network.node_server --node-id NODE-BGN --host 0.0.0.0 --port 5001 \
     --self-url http://192.168.1.10:5001 --peers http://192.168.1.15:5003
   ```
5. Jalankan `NODE-DAERAH` di **Laptop B** (bind `0.0.0.0`):
   ```bash
   python -m network.node_server --node-id NODE-DAERAH --host 0.0.0.0 --port 5003 \
     --self-url http://192.168.1.15:5003 --peers http://192.168.1.10:5001
   ```
6. Dari **Laptop A**, jalankan perintah pengujian Checkpoint #12:
   ```bash
   python cli/demo_cli.py --local-node http://192.168.1.10:5001 --lan-peer http://192.168.1.15:5003
   ```
   Perintah ini otomatis mendaftarkan peer, mengirim transaksi MBG, menambang blok di Laptop A, dan memverifikasi bahwa panjang rantai & hash blok terakhir di Laptop B identik secara real-time.

## Daftar Lengkap Endpoint REST API (`network/node_server.py`)

| Method | Endpoint | Fungsi |
| :--- | :--- | :--- |
| `GET` | `/health` | Status node, role, jumlah blok, jumlah pending tx, daftar peer |
| `POST` | `/identities/register` | Registrasi `public_key`, `address`, `role`, `name` aktor |
| `POST` | `/transactions/new` | Terima transaksi bertanda tangan, verifikasi ECDSA & HET/selisih, masuk pool, opsional broadcast |
| `GET` | `/pool` | Daftar transaksi pending di `TransactionPool` |
| `POST` | `/mine` | Bentuk kandidat, jalankan PoW, append ke chain, kosongkan pool, broadcast blok ke peer |
| `POST` | `/blocks/receive` | Validasi blok peer (PoW, authority, prev_hash, signature tx); tolak `400 INVALID POW` jika non-PoW |
| `GET` | `/chain` | Seluruh rantai blok dan panjangnya |
| `GET` | `/validate` | Validasi seluruh rantai dan laporkan indeks blok rusak bila dimanipulasi |
| `POST` | `/debug/tamper` | Simulasi manipulasi data blok lama untuk demo Checkpoint #9 |
| `POST` | `/nodes/register` | Daftarkan URL peer baru |
| `GET` | `/nodes/resolve` | Jalankan konsensus *longest-chain rule* |
| `POST` | `/config/difficulty` | Ubah tingkat kesulitan PoW |
| `GET` | `/audit/anomalies` | Daftar transaksi berstatus `ANOMALY_PRICE` atau `DISCREPANCY` |
| `POST` | `/audit/verify-doc` | Bandingkan SHA-256 dokumen off-chain terhadap `doc_hash` pada `tx_id` |
| `GET` | `/explorer` | Halaman Web Explorer read-only |
