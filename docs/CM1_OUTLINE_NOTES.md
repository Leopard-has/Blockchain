# Catatan Teknis Penyusunan Laporan Case Method 1 (CM1)

Dokumen ini merangkum poin-poin teknis untuk membantu tim menyusun dokumen desain arsitektur (~10 halaman) untuk **Blockchain Transparansi Pengadaan Bahan Pangan Program MBG**.

## 1. Masalah Bisnis Program MBG
- Rantai pasok bahan pangan MBG melibatkan **Pemasok (`SUPPLIER`)**, **Dapur/Satuan Pelayanan (`SPPG`)**, **Badan Gizi Nasional (`NODE-BGN`)**, **Auditor (`NODE-AUDITOR`)**, dan **Koordinator Daerah (`NODE-DAERAH`)**.
- Risiko utama di lapangan:
  1. **Mark-up harga satuan** melebihi Harga Eceran Tertinggi (HET).
  2. **Penyusutan / selisih kuantitas** antara jumlah yang diklaim dikirim pemasok vs jumlah aktual yang diterima SPPG.
  3. **Modifikasi nota / berita acara mundur** setelah barang diterima.

## 2. Evaluasi Kelayakan Blockchain — Kerangka Marchesi et al. (2022)

| Kriteria Evaluasi | Kondisi Domain Pengadaan MBG | Keputusan |
| :--- | :--- | :--- |
| Banyak pihak menulis data (*multiple writers*) | Pemasok menulis `SHIPPED`, SPPG menulis `RECEIVED`, 3 instansi memvalidasi blok | **Ya** |
| Kurangnya kepercayaan penuh antar pihak (*low trust*) | Potensi konflik kepentingan antara pemasok, pengelola daerah, dan auditor | **Ya** |
| Kebutuhan jejak audit tahan ubah (*immutability*) | Catatan pengadaan uang negara wajib *append-only* dan dapat diaudit BPKP | **Ya** |
| Transparansi terkendali (*permissioned consortium*) | Hanya node instansi berwenang yang menambang; publik/auditor bisa membaca | **Konsorsium** |
| Data ukuran besar (foto timbangan/nota) | Disimpan off-chain; hanya hash SHA-256 (`doc_hash`) dicatat on-chain | **Off-chain + Hash** |

## 3. Desain Arsitektur Sistem
- **Topologi 3 Node Konsorsium:**
  - `NODE-BGN` (port `5001`) — acuan HET & pengelola program.
  - `NODE-AUDITOR` (port `5002`) — pengawasan & replika dokumen off-chain.
  - `NODE-DAERAH` (port `5003`) — koordinator SPPG wilayah.
- **Model Transaksi Append-Only Dua Tahap:**
  - Tahap 1 `SHIPPED` -> ditandatangani ECDSA `SUPPLIER`, dicek terhadap `storage/het_reference.json` (+15% -> `ANOMALY_PRICE`).
  - Tahap 2 `RECEIVED` -> ditandatangani ECDSA `SPPG`, menautkan `prev_tx_id` ke `SHIPPED`, otomatis menandai `DISCREPANCY:<selisih><unit>` bila berat berbeda.
- **Mekanisme Konsensus (Authority-Gated PoW + Longest-Chain):**
  - Validator harus terdaftar pada *whitelist* dan menandatangani `authority_signature`.
  - Setiap blok wajib menyelesaikan teka-teki *Proof of Work* (`0000` / `00000`).
  - Konflik rantai (*fork*) diselesaikan lewat aturan *longest-chain rule*.

## 4. Bukti Demo Praktikum 1
Jalankan perintah berikut untuk mengambil screenshot bukti CM1:

```bash
python praktikum1/demo_cm1_mbg.py
```

Screenshot yang perlu diambil:
1. Alamat & public key `SUPPLIER` dan `SPPG` serta `doc_hash` file nota.
2. Output transaksi `SHIPPED` (100 kg) dan `RECEIVED` (92 kg -> `DISCREPANCY:-8.0kg`).
3. Struktur JSON header Blok #0, #1, #2 lengkap dengan `previous_hash`, `nonce`, `hash`, `metadata`.
4. Hasil `is_chain_valid() == True` sebelum manipulasi dan `is_chain_valid() == False` setelah manipulasi Blok #1.
