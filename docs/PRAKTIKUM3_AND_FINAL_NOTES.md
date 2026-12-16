# Catatan Teknis Laporan Praktikum 3 (Bagian A) & Final Project (Bagian B)

Dokumen ini menjadi panduan tim untuk menyusun **satu berkas PDF gabungan** pengumpulan Checkpoint 3 (Sub-CPMK 6):
- **Bagian A:** Laporan Praktikum 3 (Smart Contract Mock-Up, tabel perbandingan EVM, uji ketahanan integritas).
- **Bagian B:** Laporan Final Project (maksimal 15 halaman di luar lampiran).

---

## BAGIAN A: PRAKTIKUM 3 — SMART CONTRACT MOCK-UP MBG

### 1. Ringkasan Implementasi (`core/smart_contract.py`)
Smart contract `MBGProcurementContract` dibangun **from scratch** dengan Python tanpa Solidity, EVM, maupun gas fee:
- **Deploy:** Transaksi bertanda tangan `CONTRACT_DEPLOY` menghasilkan alamat deterministik `SC-MBG-<12 hex>` dan tercatat di blok.
- **Fungsi Pengubah State (3 fungsi):**
  1. `create_pengadaan(args, meta)` — validasi komoditas HET, tolak duplikat `batch_id`, tolak harga ekstrem `> +50% HET`, beri flag `ANOMALY_PRICE` bila `> +15% HET`.
  2. `update_pengadaan(args, meta)` — tolak jika status `DELETED`, validasi harga & `received_qty <= 120% quantity`, hitung `DISCREPANCY`, simpan riwayat nilai lama vs baru.
  3. `delete_pengadaan(args, meta)` — *soft delete* (mengubah status menjadi `DELETED` tanpa menghapus blok lama).
- **Fungsi Pembaca State (3 fungsi read-only):** `get_pengadaan(batch_id)`, `list_pengadaan(include_deleted)`, dan `get_summary()`.
- **Determinisme State:** Seluruh state contract dapat dibangun ulang 100% dari Block #0 melalui `ContractEngine.replay_from_chain(chain)`.

### 2. Tabel Perbandingan Elemen EVM vs Smart Contract Mock-Up Python (MBG)

| Elemen | Ethereum / EVM | Smart Contract Mock-Up MBG (Python From-Scratch) |
| :--- | :--- | :--- |
| Bahasa Kontrak | Solidity / Vyper (dikompilasi ke EVM bytecode) | Python 3 murni (`MBGProcurementContract` di `core/smart_contract.py`) |
| Alamat Kontrak | 20 byte hex dari hash `(sender, nonce)` | `SC-MBG-<12 hex>` dari SHA-256 `(contract_name, owner_address, tx_id)` |
| Eksekusi & Lingkungan | Virtual Machine (EVM) deterministik per opcode | `ContractEngine.apply_tx()` & `replay_from_chain()` deterministik di tiap node |
| Biaya Eksekusi (Gas) | Memerlukan Gas & ETH untuk mencegah *infinite loop* | **Tanpa gas fee** (jaringan konsorsium lokal/permissioned terbatas 3 instansi) |
| Penyimpanan State | Merkle Patricia Trie (LevelDB / RocksDB) | Dict Python on-chain hasil replay + indeks cache SQLite (`webapp/db.py`) |
| Tanda Tangan Transaksi | ECDSA (`secp256k1`) | ECDSA (`SECP256k1`) via pustaka `ecdsa` pada payload kanonik JSON |
| Konsensus | Proof of Stake (dulunya PoW) | Authority-Gated PoW (3 validator konsorsium + `nonce` + *longest-chain rule*) |
| Penolakan Aturan Bisnis | `require()` / `revert` membatalkan perubahan state | `CONTRACT REJECT` menolak transaksi sebelum masuk pool/blok (HTTP `400`) |

### 3. Perintah Demo & Uji Ketahanan Integritas (Screenshot Bagian A)
```bash
python praktikum3/demo_praktikum3_contract.py
```
Bukti yang muncul di console:
1. Alamat contract hasil deploy (`SC-MBG-...`).
2. Pemanggilan `create_pengadaan`, `update_pengadaan`, `delete_pengadaan`, dan `get_summary`/`get_pengadaan`.
3. Penolakan aturan bisnis (`CONTRACT REJECT` harga > +50% HET dan update pasca-delete) tanpa menambah panjang rantai.
4. Uji ketahanan integritas: manipulasi Blok #2 langsung terdeteksi oleh `validasi_rantai()`.

---

## BAGIAN B: FINAL PROJECT — APLIKASI WEB CRUD + BLOCKCHAIN MBG

### 1. Pemetaan 12 Checkpoint Demo (Pertemuan ke-15)
Siapkan **dua jendela berdampingan**: **Browser** (`http://127.0.0.1:5000`) dan **Terminal 3 Node** (`5001`–`5003`).

| No | Checkpoint | Langkah Demo di Browser + Log Terminal |
| :---: | :--- | :--- |
| 1 | Jalankan jaringan node & web | Jalankan 3 node (`5001–5003`) & `webapp/app.py` (`5000`); buka `/integrity` tunjukkan Genesis identik |
| 2 | Create data lewat form web | Klik **Deploy Smart Contract** lalu **+ Tambah Pengadaan** -> lihat log `[SC]`, `[CP5]`, `[CP6]` PoW, `[CP7]` di terminal |
| 3 | Read data | Halaman `/` tampilkan data dari SQLite beserta kolom **Blok #n** |
| 4 | Update data | Klik **Update**, ubah harga/isi `received_qty=92` -> blok baru terbentuk; buka **Riwayat** tampilkan nilai lama & baru |
| 5 | Delete data | Klik **Soft Delete** -> hilang dari daftar aktif, tampil di arsip *Soft Delete* & jejak tetap di rantai |
| 6 | Contract deploy & eksekusi | Alamat `SC-MBG-...` tampil di dashboard; setiap CRUD tercatat sebagai `CONTRACT_CALL` di blok |
| 7 | Aturan bisnis diatur contract | Input harga Beras Rp25.000 (> +50% HET) -> web tampilkan `CONTRACT REJECT`, terminal log `DITOLAK`, panjang chain tidak berubah |
| 8 | Verifikasi chain di menu web | Buka menu **Integritas, Replay & Jaringan** -> status `CHAIN VALID` |
| 9 | Manipulasi data blok lama | Klik **Simulasi Tamper Blok #1** -> verifikasi laporkan `CHAIN TIDAK VALID — BLOK RUSAK #1` |
| 10 | Rebuild / Replay state dari chain | Klik **1) Kosongkan SQLite** (0 baris), lalu klik **2) Rebuild / Replay State dari Chain** -> data kembali utuh |
| 11 | Sinkronisasi antar-node | Klik **Jalankan /nodes/resolve Semua Node** -> node rusak pulih dan 3 node memiliki panjang & tip hash identik |
| 12 | Penolakan blok tidak sah | Klik **Uji Kirim Blok Non-PoW** -> tampil `HTTP 400 | code=INVALID POW` di browser & log `[CP11]` di terminal |

### 2. Struktur 9 Bab Laporan Bagian B (Maksimal 15 Halaman)
1. **Deskripsi Sistem:** Latar belakang pengadaan pangan Program MBG, aktor (`SUPPLIER`, `SPPG`, `NODE-BGN`, `NODE-AUDITOR`, `NODE-DAERAH`), dan mengapa jejak *immutable* bernilai (cegah mark-up harga & penyusutan pangan).
2. **Arsitektur Sistem:** Diagram 4 layer (Web Flask -> SQLite State Index -> Smart Contract Engine -> Jaringan 3 Node Blockchain).
3. **Diagram Alur CRUD -> Rantai:** Alur form web -> tanda tangan ECDSA -> validasi Smart Contract -> pool -> PoW -> broadcast -> replay SQLite.
4. **Penjelasan Kode Utama:** `core/block.py`, `core/blockchain.py`, `core/smart_contract.py`, `webapp/db.py`, `webapp/app.py`.
5. **Hasil Pengujian:** Screenshot berdampingan browser + log node untuk 12 checkpoint.
6. **Dokumentasi Pengguna:** Panduan instalasi & menjalankan 3 node + web lokal (atau lintas 2 laptop).
7. **Pembagian Peran Anggota:** Tabel kontribusi 4–5 anggota + bukti riwayat commit Git.
8. **Analisis & Refleksi:** Kekuatan (tahan manipulasi, audit otomatis, DB dapat di-replay) & keterbatasan (PoW lokal belum ada enkripsi TLS/autentikasi user penuh, private key lokal).
9. **Daftar Referensi & Deklarasi AI:** Referensi jurnal + ringkasan dari `AI_USAGE_LOG.md`.
