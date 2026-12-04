# AI Usage Log — Proyek Blockchain Transparansi Pengadaan MBG

Dokumen ini mencatat penggunaan asisten AI secara transparan selama pengerjaan proyek **Blockchain Transparansi Pengadaan Bahan Pangan Program MBG (Makan Bergizi Gratis)** untuk keperluan laporan Case Method 1, Case Method 2, dan Case Method 3.

## Prinsip Penggunaan
- Seluruh logika inti blockchain ditulis **from scratch** menggunakan Python 3 (tanpa Ethereum, EVM, Web3.py, Solidity, atau pustaka blockchain pihak ketiga).
- Setiap anggota tim memahami dan memverifikasi ulang kode yang dihasilkan serta menjalankan eksperimen secara langsung.

## Catatan Aktivitas

| Tanggal | Tahap / Branch | Bagian yang Dibantu AI | Verifikasi oleh Tim |
| :--- | :--- | :--- | :--- |
| 2026-09-xx | `main` | Inisialisasi struktur repositori, `.gitignore`, dan dokumentasi awal | Dicek struktur branch & file |
| 2026-09-xx | `cp1` (CM1 & CM2) | Implementasi modul dasar kriptografi, blok, rantai PoW, server 3 node Docker, dan 4 skrip eksperimen | Menjalankan `demo_cm1_mbg.py`, `exp0`–`exp3`, dan `docker compose` |
| 2026-10-xx | `cp2` (CM3) | Pengembangan penuh wallet, transaksi 2 tahap, validasi domain MBG (HET & selisih), mempool, Authority-Gated PoW, CLI 12 checkpoint, Web Explorer, dan unit/integration tests | Menjalankan `pytest -v`, `cli/demo_cli.py --run-all`, dan `cli/audit_cli.py` |
