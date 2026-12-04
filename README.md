# Blockchain Transparansi Pengadaan Bahan Pangan Program MBG

Prototipe blockchain konsorsium **100% from scratch** menggunakan Python 3 untuk mencatat dan mengaudit rantai pengadaan bahan pangan **Program Makan Bergizi Gratis (MBG)** secara transparan, tahan manipulasi, dan mudah diverifikasi.

Proyek ini **tidak menggunakan** Ethereum, EVM, Solidity, Web3.py, Hyperledger, atau pustaka blockchain pihak ketiga. Pustaka yang dipakai hanya pustaka standar Python ditambah `ecdsa` (tanda tangan digital), `flask` (REST API node), `requests` (komunikasi antar-node), dan `pytest` (pengujian otomatis).

## Gambaran Arsitektur

- **Konsensus (Authority-Gated PoW + Longest-Chain):**
  - Hanya 3 node konsorsium terdaftar (`NODE-BGN`, `NODE-AUDITOR`, `NODE-DAERAH`) yang berhak menambang dan menandatangani metadata blok.
  - Setiap blok wajib melewati **Proof of Work** (`nonce` hingga hash diawali `0000` atau `00000`).
  - Konflik/fork antar-node diselesaikan dengan aturan **longest-chain rule** atas rantai yang valid.
- **Model Transaksi Dua Tahap (Append-Only):**
  1. `SHIPPED` — dikirim & ditandatangani oleh `SUPPLIER` (divalidasi terhadap harga HET -> flag `ANOMALY_PRICE` jika melebihi toleransi +15%).
  2. `RECEIVED` — dikirim & ditandatangani oleh `SPPG` dengan menautkan `prev_tx_id` ke transaksi `SHIPPED` (divalidasi selisih jumlah -> flag `DISCREPANCY:<selisih><unit>`).
- **Bukti Off-Chain:** Foto timbangan / surat jalan disimpan off-chain dan hash SHA-256-nya (`doc_hash`) dicatat di blockchain.

## Struktur Branch Git

```text
main  -> Setup awal repositori, arsitektur, dan dokumen log AI
  └── cp1  -> Checkpoint 1: Kode Praktikum 1 (CM1) + Jaringan 3 Node Docker & Eksperimen (CM2)
        └── cp2  -> Checkpoint 2: Prototipe Lengkap (CM3, 11+1 Checkpoint, Tests, Web Explorer)
```

Untuk melihat implementasi lengkap per tahap, pindah ke branch yang sesuai:

```bash
git checkout cp1   # Case Method 1 & 2
git checkout cp2   # Case Method 3 & kesiapan Tugas Besar
```

## Instalasi Dependensi

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```
