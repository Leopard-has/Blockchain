# Panduan Lengkap Tugas di Luar Kode & Pemahaman Menyeluruh Isi Proyek Blockchain MBG

Dokumen ini disusun secara **utuh tanpa pemangkasan informasi** sebagai pegangan lengkap bagi seluruh anggota kelompok (4–5 orang) mata kuliah **Teknologi Blockchain (F09252025), S1 Teknik Informatika UNTAD** untuk domain **Transparansi Pengadaan Bahan Pangan Program MBG (Makan Bergizi Gratis)**.

Dokumen ini dibagi menjadi dua bagian besar:
1. **BAGIAN 1 — Seluruh Pekerjaan di Luar Kode** (administrasi LMS, laporan PDF, slide, diagram orisinal, screenshot, 6 kursus Codecademy, pembagian peran, ketentuan demo & presentasi, rubrik penilaian, dan item LMS yang perlu dicek ulang).
2. **BAGIAN 2 — Pemahaman Menyeluruh Isi Proyek** (struktur 4 branch Git, bedah tuntas setiap file & fungsi, skema data, alur kerja end-to-end, jawaban untuk sesi tanya jawab individu 10 menit, pembagian materi tiap anggota, dan daftar keterbatasan sistem).

---

# BAGIAN 1: PEKERJAAN YANG HARUS DILAKUKAN DI LUAR KODE

Bagian pemrograman di repositori sudah mencakup seluruh kode untuk Checkpoint 1 (`cp1`), Checkpoint 2 (`cp2`), dan Checkpoint 3 (`cp3`). Namun, **kode saja tidak cukup untuk mendapatkan nilai penuh**, karena bobot penilaian sangat bergantung pada **dokumen PDF, diagram orisinal, screenshot bukti eksekusi, sertifikat Codecademy, push ke repositori online, presentasi kelompok, dan tanya jawab individu**.

## 1.1 Catatan Penting Lintas Semua Tugas
1. **Satu Domain dari Awal sampai Akhir:** Domain **Pengadaan Bahan Pangan Program MBG** wajib konsisten dipakai di CM1, CM2, CM3, Praktikum 3, hingga Final Project.
2. **Deklarasi Penggunaan AI (WAJIB):** Penggunaan bantuan AI diperbolehkan, namun **wajib dicantumkan secara transparan** di laporan CM2, CM3, dan Final Project. Gunakan dan lengkapi isi [AI_USAGE_LOG.md](../AI_USAGE_LOG.md) (isi tanggal aktual, nama anggota yang memverifikasi, dan bagian yang dikerjakan sendiri).
3. **Push Repositori ke GitHub/GitLab & Riwayat Commit Kelompok:**
   - Penilaian individu **Kontribusi & Partisipasi (35%)** melihat **riwayat commit** dan pembagian peran di laporan.
   - Jangan biarkan semua commit hanya dari 1 akun! Setiap anggota sebaiknya ikut melakukan pull, mencoba menjalankan node/skrip di laptopnya sendiri, dan membuat commit kontribusi nyata (misal dokumen, pengujian, screenshot, perbaikan kecil, atau bagian kode yang menjadi tanggung jawabnya).
   - Pastikan semua 4 branch (`main`, `cp1`, `cp2`, `cp3`) sudah di-`git push` ke repositori kelompok sebelum link dikumpulkan di LMS.
4. **Konfirmasi Jadwal ke Dosen:**
   - Cek **jadwal presentasi CM2** (di dokumen timeline tertulis Pertemuan ke-6 di satu bagian dan Pertemuan ke-7 di bagian lain).
   - Cek **status perpanjangan deadline Final Project di LMS** (tertulis Kamis, 3 Desember 2026, 00.00; diizinkan 2 attempt).
   - Cek **teks lengkap bukti Checkpoint #12 Final Project di LMS** (di screenshot timeline sebagian teks tertutup).
5. **Item Sidebar LMS yang Belum Masuk File Timeline (WAJIB DICEK LANGSUNG DI LMS):**
   - Modul resmi **Praktikum 3 (Smart Contract Mock-Up)** dan materi **Pertemuan LC9 Smart Contract** (cek apakah ada detail format khusus tambahan dari dosen).
   - Tugas **Perbandingan (Hyperledger Fabric, Ethereum Whitepaper)** dan **Materi Pertemuan 9**.
   - **Form Evaluasi** untuk Case Method 2, Project Based 1, dan Case Method 3 (jangan sampai lupa mengisi form evaluasi di LMS!).

---

## 1.2 Checkpoint 1 — Bagian A: Case Method 1 (Sub-CPMK 1, Bobot 12%)
- **Deadline LMS:** Selasa, 22 September, 23.00.
- **Format Presentasi:** Pertemuan ke-5 — **10 menit presentasi + 5 menit tanya jawab** (seluruh anggota WAJIB berbicara).
- **Yang harus dikerjakan di luar kode:**
  1. **Sepakati Kasus & Organisasi Nyata:** Program MBG (Badan Gizi Nasional / BGN, SPPG penerima di daerah misal Palu, Pemasok bahan pangan, dan Auditor BPKP).
  2. **Susun Dokumen Desain Teknis PDF (maksimal 10 halaman**, di luar daftar pustaka dan lampiran):
     - Deskripsi kasus nyata & alasan mengapa butuh blockchain.
     - Rancangan struktur block (`index`, `timestamp`, `previous_hash`, `nonce`, `hash`, `metadata`) dan payload transaksi dua tahap (`SHIPPED` dan `RECEIVED`).
     - Sistem kriptografi & manajemen kunci (SHA-256 + ECDSA `SECP256k1`, penyimpanan private key lokal di `keys/`, alamat `MBG-...`).
     - Justifikasi mekanisme konsensus **Authority-Gated PoW + Longest-Chain Rule**.
     - Topologi 3 node konsorsium (`NODE-BGN`, `NODE-AUDITOR`, `NODE-DAERAH`) dan alur transaksi dari pembuatan sampai masuk blok.
     - **Analisis minimal 3 ancaman keamanan & mitigasinya:**
       - *Ancaman 1 — Pemalsuan/Modifikasi Transaksi di Jalan (Man-in-the-Middle / Repudiation):* Mitigasi dengan tanda tangan digital ECDSA (`SECP256k1`); perubahan 1 karakter membuat `verifikasi_signature_transaksi()` menolak dengan `400 INVALID SIGNATURE`.
       - *Ancaman 2 — Manipulasi Data Historis (Tampering Blok Lama oleh Oknum):* Mitigasi dengan rantai hash SHA-256 (`previous_hash` + Avalanche Effect) dan validasi lintas 3 node (`NODE-BGN`, `NODE-AUDITOR`, `NODE-DAERAH`) serta pemulihan lewat `/nodes/resolve`.
       - *Ancaman 3 — Penyusupan Node Liar / Blok Palsu Tanpa Kerja Komputasi (Sybil / Fake Block Injection):* Mitigasi dengan lapisan *Permissioned Whitelist* (`authority_signature` hanya 3 validator terdaftar) + syarat Proof of Work (`0000`/`00000`), sehingga blok non-PoW atau non-validator langsung ditolak (`400 INVALID POW` / `INVALID AUTHORITY`).
       - *(Opsional Ancaman 4 — Mark-up Harga & Manipulasi Nota Off-Chain):* Mitigasi dengan evaluasi otomatis HET (`ANOMALY_PRICE`), pencocokan selisih terima (`DISCREPANCY`), dan pencatatan `doc_hash` SHA-256 bukti off-chain.
     - **Perbandingan desain kelompok vs arsitektur industri Marchesi et al. (2022):** WAJIB membaca, mengutip, dan membuat tabel/uraian perbandingan orisinal (draf awal ada di [CM1_OUTLINE_NOTES.md](CM1_OUTLINE_NOTES.md)).
     - **Roadmap implementasi bertahap hingga Tugas Besar** (CM1 -> CM2 -> CM3 -> Praktikum 3 -> Final Project Web CRUD + SQLite).
     - **Daftar Pustaka APA Style: minimal 5 referensi jurnal internasional**, wajib menyertakan **Marchesi et al. (2022)**.
  3. **Buat Diagram Arsitektur Blockchain Orisinal** (gunakan draw.io / Excalidraw / Figma — jangan copy-paste gambar dari internet).
  4. **Buat Slide Presentasi Kelompok** (sinkron dengan kasus di dokumen dan demo).
  5. **Siapkan Demo Praktikum 1:** checkout branch `cp1`, jalankan `python praktikum1/demo_cm1_mbg.py`, pastikan kasus di dokumen = kasus di demo.
  6. **Pengumpulan:** Tunjuk **1 anggota** mengunggah PDF dokumen desain dan slide ke LMS sebelum deadline.

---

## 1.3 Checkpoint 1 — Bagian B: Case Method 2 (Sub-CPMK 2, Bobot 12%)
- **Deadline LMS:** Selasa, 29 September, 23.00.
- **Format Presentasi:** Pertemuan ke-7 (atau ke-6 — konfirmasi dosen) — **10 menit presentasi + 5 menit tanya jawab**.
- **Yang harus dikerjakan di luar kode:**
  1. **Setiap Anggota Menjalankan Node di Komputernya Sendiri:** Ketentuan wajib B.3 — jangan hanya 1 orang yang mencoba Docker / 3 node!
  2. **Susun Laporan Kelompok PDF (maksimal 10 halaman):**
     - Penjelasan fungsi hash SHA-256 beserta **4 sifat wajib**: (1) Deterministik, (2) One-Way, (3) Avalanche Effect, (4) Collision Resistance.
     - **Analisis perbandingan minimal 2 mekanisme konsensus:** **Proof of Work (PoW) wajib** + minimal 1 pembanding (misal **PoA** / **PBFT** / **PoS** / **DPoS**) lengkap dengan tabel kelebihan, kekurangan, konsumsi energi, latensi, dan kecocokan dengan kasus MBG.
     - Dokumentasi output console simulasi `hashlib` & bukti **Avalanche Effect** (2 hash berdampingan dari beda 1 karakter `13500` vs `13501` beserta % bit berubah dari `experiments/exp0_hashing_avalanche.py`).
     - **Screenshot 8 Checkpoint Praktikum 2** (boot 3 node Docker Compose, cek Genesis identik, registrasi peer, tambah transaksi, mine blok, sinkronisasi, uji fork, cek validitas — lihat panduan perintah di [CM2_EXPERIMENT_GUIDE.md](CM2_EXPERIMENT_GUIDE.md)).
     - Dokumentasi & analisis **3 eksperimen wajib**:
       - Eksperimen 1: Transaksi domain MBG (`NORMAL`, `ANOMALY_PRICE`, `DISCREPANCY`) di 3 node (`exp1_mbg_transactions.py`).
       - Eksperimen 2: Simulasi fork & resolusi *longest-chain rule* (`exp2_fork_longest_chain.py`).
       - Eksperimen 3: Tabel & grafik benchmark difficulty `0000` vs `00000` (`exp3_difficulty_bench.py`, bandingkan rasio empiris terhadap rasio teoritis $16\times$).
     - **Deklarasi Penggunaan AI** di dalam laporan.
     - **Minimal 5 referensi jurnal/whitepaper (APA Style)** (misal Nakamoto 2008 Bitcoin Whitepaper, NIST FIPS 180-4 SHA-256, Marchesi et al. 2022, dll.).
  3. **Buat 2 Diagram Orisinal:** (1) Diagram alur hashing + avalanche, (2) Diagram mekanisme konsensus PoW + longest-chain.
  4. **Buat Slide Presentasi (PDF/PPTX)** dan siapkan **demo langsung jaringan 3 node** (Docker Compose atau 3 terminal lokal).
  5. **Pengumpulan:** Unggah laporan PDF dan slide ke LMS sebelum 29 Sep, 23.00.

---

## 1.4 Checkpoint 2 — Project Based 1 / Case Method 3 (Sub-CPMK 5, Bobot 16%)
- **Deadline LMS:** Rabu, 21 Oktober 2026, 23.59.
- **Format Presentasi:** Pertemuan ke-8 — **15 menit demo & pemaparan + 10 menit tanya jawab individu**.
- **Yang harus dikerjakan di luar kode:**
  1. **WAJIB INDIVIDU — Selesaikan 6 Kursus Codecademy (untuk SETIAP mahasiswa!):**
     1. *Python for Programmers*
     2. *Python 3: Object-Oriented Programming*
     3. *Python 3: Iterators & Generators*
     4. *Python 3: Functions, Namespaces & Scope*
     5. *Python 3: Resource Management*
     6. *Basic Blockchain with Python*
     - **Format Bukti:** Screenshot sertifikat atau progres penyelesaian ke-6 kursus **digabung menjadi 1 berkas PDF per mahasiswa** dan **ditunjukkan saat demo**.
  2. **Ambil Screenshot Bukti 11 Checkpoint (+ #12 Bonus Lintas 2 Laptop):**
     - Checkout branch `cp2`, jalankan `python cli/demo_cli.py --run-all` (atau mode interaktif `python cli/demo_cli.py`) dan ambil screenshot console yang jelas menunjukkan tag `[CP1]`–`[CP11]` serta status `PASS`.
     - Untuk **nilai tambahan Checkpoint #12:** siapkan **2 laptop** pada satu Wi-Fi/hotspot, jalankan `NODE-BGN` di Laptop A dan `NODE-DAERAH` di Laptop B, lalu jalankan `python cli/demo_cli.py --local-node http://<IP_A>:5001 --lan-peer http://<IP_B>:5003` dan ambil screenshot kedua layar laptop!
  3. **Susun Laporan Kelompok PDF (maksimal 12 halaman):**
     - Penjelasan arsitektur & 8 fitur wajib prototipe Python.
     - **Diagram arsitektur** dan **diagram alur kerja** (orisinal).
     - Bukti screenshot seluruh 11 checkpoint (+ #12 jika dikerjakan).
     - Link repositori kode program.
     - Deklarasi penggunaan AI.
  4. **Pengumpulan di LMS:** Unggah laporan PDF + **pastikan kode Praktikum 1 & 2 ikut dikumpulkan** (sudah tersedia utuh di folder `praktikum1/` dan `experiments/` pada branch `cp2`).
  5. **Persiapan Tanya Jawab Individu 10 Menit:** Setiap anggota wajib memahami kode bagiannya sendiri (lihat Bagian 2 dokumen ini!).

---

## 1.5 Checkpoint 3 — Project Based 2 / Final Project + Praktikum 3 (Sub-CPMK 6, Bobot 16%)
- **Deadline LMS:** Tertulis Kamis, 3 Desember 2026, 00.00 (**cek segera apakah ada perpanjangan di LMS; tersedia 2 attempt**).
- **Format Demo:** Pertemuan ke-15 — **15 menit demo & pemaparan + 10 menit tanya jawab individu**.
- **Aturan Keras:** **Berkas yang terkumpul tanpa demo tidak dapat dinilai**, dan **ketidakhadiran saat demo berdampak langsung pada nilai individu** meskipun laporan kelompok sudah dikumpulkan.
- **Yang harus dikerjakan di luar kode:**
  1. **Susun SATU Berkas PDF Gabungan (dengan pemisah & penanda halaman jelas):**
     - **BAGIAN A — Laporan Praktikum 3 (Smart Contract Mock-Up):**
       - Narasi rancangan & hasil pengerjaan `MBGProcurementContract` (`core/smart_contract.py`).
       - Screenshot output console `python praktikum3/demo_praktikum3_contract.py` beserta penjelasannya (deploy + alamat `SC-MBG-...`, create/update/soft-delete, penolakan aturan bisnis `CONTRACT REJECT`, replay state).
       - **Tabel Perbandingan Elemen EVM vs Smart Contract Mock-Up Python** (sudah disiapkan rangkumannya di [PRAKTIKUM3_AND_FINAL_NOTES.md](PRAKTIKUM3_AND_FINAL_NOTES.md)).
       - **Uji Ketahanan Integritas** (manipulasi blok lama -> `validasi_rantai()` mendeteksi blok rusak).
     - **BAGIAN B — Laporan Final Project (maksimal 15 halaman di luar lampiran), wajib memuat 9 bab berurutan:**
       1. *Deskripsi sistem:* latar belakang kasus MBG, aktor, data yang dicatat, dan alasan mengapa jejak *immutable* bernilai.
       2. *Arsitektur sistem:* diagram orisinal integrasi 4 layer (Web Flask -> SQLite -> Smart Contract -> Jaringan Multi-Node Blockchain).
       3. *Diagram alur operasi CRUD:* alur Create, Read, Update, Soft Delete sampai tercatat di rantai & tervalidasi.
       4. *Penjelasan kode utama:* struktur block, penambahan block, validasi rantai, fungsi smart contract, dan replay SQLite.
       5. *Hasil pengujian:* **screenshot berdampingan (Browser + Log Terminal Node)** untuk **seluruh 12 checkpoint demo** (D.4 #1 sampai #12).
       6. *Dokumentasi pengguna:* cara instalasi, menjalankan 3 node & web app, serta panduan pemakaian fitur.
       7. *Pembagian peran & kontribusi tiap anggota:* tabel peran jelas (sesuaikan dengan riwayat commit Git).
       8. *Analisis & refleksi:* kekuatan sistem, keterbatasan sistem secara jujur, dan potensi pengembangan lanjutan.
       9. *Daftar referensi & deklarasi penggunaan bantuan AI.*
  2. **Siapkan Demo Live Berdampingan (Browser + Terminal Node) Sebelum Jam Kuliah Dimulai:**
     - Jangan habiskan waktu demo untuk `pip install` atau setup! Nyalakan 3 node + aplikasi web (`http://127.0.0.1:5000`) sebelum giliran presentasi.
     - **Untuk meraih kategori SANGAT BAIK (nilai maksimal):** jalankan jaringan **lintas mesin (2 laptop berbeda)** saat demo Pertemuan ke-15!
  3. **Ketentuan Submit di LMS:**
     - Cukup **1 orang perwakilan kelompok** yang mengunggah 1 file PDF gabungan (Bagian A + Bagian B).
     - Pada kolom ***online text* LMS**, WAJIB menuliskan:
       1. **Nama lengkap dan stambuk seluruh anggota kelompok.**
       2. **Tautan repositori Git kelompok** (pastikan repositori bersifat *Public* atau dosen diberi akses).

### Ringkasan Rubrik Penilaian Final Project (Agar Tim Fokus pada Bobot Tertinggi)
- **Nilai Kelompok:**
  - **40% Fungsionalitas Blockchain:** block, hash, PoW, validasi, smart contract menegakkan aturan domain, sinkronisasi node, penolakan blok tidak sah (CP #1–#2, #6–#12).
  - **40% Fungsionalitas CRUD:** Create, Read + riwayat, Update, Soft Delete via web benar-benar terhubung ke rantai + replay DB (CP #2–#5, #10).
  - **20% Dokumentasi Proyek:** PDF sistematis mencakup Bagian A & Bagian B, diagram, bukti 12 checkpoint, dan dokumentasi pengguna.
  - *Kategori Fungsionalitas:* **Sangat Baik** = 12 checkpoint berjalan tanpa error **+ jaringan lintas mesin**.
- **Nilai Individu:**
  - **35% Penguasaan Materi:** mampu menjelaskan bagian tanggung jawabnya, alasan rancangan, dan kaitannya dengan konsep blockchain.
  - **35% Kontribusi & Partisipasi:** aktif dalam tim, terlihat dari **riwayat commit Git** dan pembagian peran.
  - **30% Komunikasi & Sikap:** presentasi jelas, percaya diri, menghargai audiens, jujur bila ada bagian gagal/terbatas.

---

# BAGIAN 2: PEMAHAMAN MENYELURUH ISI PROYEK

Bagian ini membedah tuntas seluruh arsitektur, branch Git, file, fungsi, skema data, dan alur sistem agar kamu dan seluruh anggota tim benar-benar menguasai setiap baris kode saat presentasi maupun tanya jawab individu 10 menit.

## 2.1 Peta 4 Branch Git & Evolusi Kode

```text
main (7900e0d)
  │  Setup awal: .gitignore, requirements.txt, AI_USAGE_LOG.md, README.md
  ▼
cp1  (7cfbbec -> 67fc5c5)
  │  Case Method 1 & 2:
  │  core dasar (crypto, block, blockchain), server 3 node Docker Compose,
  │  data HET, praktikum1/demo_cm1_mbg.py, experiments/exp0..exp3, docs CM1 & CM2
  ▼
cp2  (5b24667)
  │  Case Method 3 / Project Based 1 (11+1 Checkpoint):
  │  Upgrade modular (wallet, transaction, domain_rules, mempool, sync_client,
  │  offchain_store, persistence), full REST API + broadcast + /blocks/receive,
  │  cli/demo_cli.py (menu 1-12 & --run-all & --lan-peer), cli/audit_cli.py,
  │  web/explorer.html, tests/ (10 unit & integration tests)
  ▼
cp3  (c83ee7b) [HEAD saat ini]
     Praktikum 3 & Final Project (Sub-CPMK 6):
     Smart Contract Mock-Up (core/smart_contract.py), endpoint /contracts/*,
     praktikum3/demo_praktikum3_contract.py, SQLite state & replay (webapp/db.py),
     Web CRUD Flask (webapp/app.py + 5 templates), cli/demo_cp3.py,
     tests/test_final_project.py (total 11 tests), docker-compose + webapp (:5000)
```

**Catatan penting:** Pindah branch cukup dengan `git checkout cp1`, `git checkout cp2`, atau `git checkout cp3`. Setiap branch berdiri sendiri, bebas error, dan memiliki `README.md` masing-masing.

---

## 2.2 Arsitektur 4 Layer Sistem Final Project (Branch `cp3`)

```text
+-----------------------------------------------------------------------+
|  LAYER 1: APLIKASI WEB CRUD FLASK (webapp/app.py, port 5000)          |
|  Form Create, Read+Riwayat, Update, Soft Delete, Menu Integritas      |
|  - TIDAK menyimpan aturan bisnis sebagai 'if' biasa di controller     |
|  - Menandatangani transaksi dengan Wallet ECDSA -> kirim ke Node API  |
+-----------------------------+-----------------------------------------+
                              | HTTP REST API (/contracts/*, /mine, /chain, /validate)
                              v
+-----------------------------------------------------------------------+
|  LAYER 2: SQLITE STATE CACHE / INDEKS (webapp/db.py)                  |
|  Tabel: contract_meta, pengadaan                                      |
|  - Pembacaan cepat daftar aktif & arsip soft-delete                   |
|  - BOLEH DIHAPUS (clear_db) & DIBANGUN ULANG 100% dari Chain (replay) |
+-----------------------------------------------------------------------+
                              ^ (rebuild_from_chain dari GET /chain)
                              |
+-----------------------------------------------------------------------+
|  LAYER 3: SMART CONTRACT MOCK-UP (core/smart_contract.py)             |
|  MBGProcurementContract + ContractEngine                              |
|  - Deploy -> alamat SC-MBG-<12 hex>                                   |
|  - State mutators: create_pengadaan, update_pengadaan, delete_pengadaan|
|  - State readers : get_pengadaan, list_pengadaan, get_summary         |
|  - Menegakkan aturan HET (+50% tolak keras, +15% flag), anti-duplikat,|
|    larangan ubah data DELETED, & hitung selisih DISCREPANCY           |
+-----------------------------+-----------------------------------------+
                              | Dieksekusi & direplay di setiap Node
                              v
+-----------------------------------------------------------------------+
|  LAYER 4: JARINGAN KONSORSIUM 3 NODE BLOCKCHAIN (network/node_server) |
|  NODE-BGN (:5001) <---> NODE-AUDITOR (:5002) <---> NODE-DAERAH (:5003)|
|  - Core: ECDSA, SHA-256 kanonik, TransactionPool, Authority-Gated PoW |
|  - Broadcast transaksi & blok, validasi blok peer (tolak Non-PoW),    |
|    deteksi tampering (/validate), sinkronisasi longest-chain (/resolve)|
+-----------------------------------------------------------------------+
```

---

## 2.3 Bedah Tuntas Setiap File & Fungsinya

### A. Modul Inti Blockchain (`core/`)

1. **[core/crypto.py](../core/crypto.py)** — Kriptografi & Determinisme
   - `canonical(obj)`: mengubah dict/list Python menjadi bytes JSON terurut tanpa spasi (`json.dumps(obj, sort_keys=True, separators=(",", ":")).encode("utf-8")`). **Krusial** agar urutan key dict yang berbeda tetap menghasilkan hash SHA-256 yang 100% identik di semua mesin/OS.
   - `sha256_str(teks)`, `sha256_obj(obj)`, `sha256_file(path)`: menghitung hash SHA-256 64 karakter hex untuk teks, objek JSON, maupun file bukti off-chain (membaca per 64 KB).
   - `buat_keypair()` & `buat_keypair_dari_seed(seed_teks)`: membuat pasangan kunci ECDSA kurva `SECP256k1` (`private_hex` 64 hex, `public_hex` 128 hex). Fungsi berbasis seed dipakai khusus untuk 3 node konsorsium demo agar antar-container Docker dan lintas 2 laptop langsung saling mengenal public key whitelist tanpa salin file kunci manual.
   - `alamat_dari_public_key(public_hex)`: menghasilkan alamat pseudonim format `"MBG-" + SHA256(public_hex)[:16]`.
   - `sign_data(private_hex, data_bytes)` & `verify_signature(public_hex, data_bytes, signature_hex)`: menandatangani secara deterministik (`sign_deterministic` + SHA-256) dan memverifikasi tanda tangan ECDSA.
   - `payload_transaksi(tx)`: mengambil seluruh isi transaksi **kecuali** field `"signature"` dan `"status_flag"`. Alasan: `status_flag` (`NORMAL`, `ANOMALY_PRICE`, `DISCREPANCY:...`) dievaluasi secara deterministik oleh validator/contract sehingga tidak boleh merusak tanda tangan digital pengirim.
   - `verifikasi_signature_transaksi(tx)`: memastikan `alamat_dari_public_key(public_key) == sender_address` dan signature ECDSA valid atas `canonical(payload_transaksi(tx))`.

2. **[core/wallet.py](../core/wallet.py)** — Identitas Aktor & Registri Konsorsium
   - `VALIDATOR_NODES = ("NODE-BGN", "NODE-AUDITOR", "NODE-DAERAH")`.
   - `daftar_validator_default()`: membuat keypair konsorsium deterministik untuk ketiga node validator.
   - `class Wallet(nama, role, folder="keys", simpan_file=True)`:
     - Menyimpan/memuat private key secara **lokal** di `keys/<nama>.key` (`chmod 600`); private key **tidak pernah dikirim ke node**.
     - `info_publik()`: mengembalikan `name`, `role`, `address`, `public_key` untuk didaftarkan via `POST /identities/register`.
     - `buat_transaksi(...)`: membentuk & menandatangani transaksi `SHIPPED` / `RECEIVED`.
     - `buat_tx_deploy_contract(tx_id)`: membentuk & menandatangani transaksi `CONTRACT_DEPLOY`.
     - `buat_tx_call_contract(tx_id, contract_address, function_name, args)`: membentuk & menandatangani transaksi `CONTRACT_CALL`.
   - `class IdentityRegistry`: menyimpan whitelist 3 validator dan daftar identitas `SUPPLIER`/`SPPG` yang didaftarkan.

3. **[core/transaction.py](../core/transaction.py)** — Skema & Validasi Struktur Transaksi
   - Mendukung 4 tipe transaksi: `SHIPPED`, `RECEIVED`, `CONTRACT_DEPLOY`, `CONTRACT_CALL`.
   - `validasi_struktur_transaksi(tx)`: mengecek semua field wajib sesuai tipe, mewajibkan `prev_tx_id` pada `RECEIVED`, mengecek `quantity > 0` dan `unit_price >= 0`.
   - `class Transaction`: wrapper tipis dengan `.to_dict()`, `.canonical_bytes()`, `.compute_hash()`, `.sign()`, `.verify_signature()`.

4. **[core/domain_rules.py](../core/domain_rules.py)** — Aturan Bisnis MBG Dua Tahap (CM1–CM3)
   - `muat_het()`: memuat 6 komoditas acuan dari [storage/het_reference.json](../storage/het_reference.json) (`Beras Medium` Rp13.500/kg, `Telur Ayam Ras` Rp29.000/kg, `Daging Ayam Ras` Rp38.000/kg, `Minyak Goreng Kemasan` Rp17.500/liter, `Susu UHT` Rp6.000/kotak, `Sayur Bayam/Wortel` Rp12.000/kg — masing-masing toleransi +15%).
   - `class DomainValidator`:
     - Memvalidasi role: `SHIPPED` hanya boleh `SUPPLIER`, `RECEIVED` hanya boleh `SPPG`.
     - Jika `SHIPPED` dengan `unit_price > HET * 1.15`: **tetap diterima** sebagai bukti audit dengan `status_flag = "ANOMALY_PRICE"`.
     - Jika `RECEIVED`: mencari transaksi `SHIPPED` berdasarkan `prev_tx_id` di chain atau pool. Jika `quantity` berbeda, memberi `status_flag = f"DISCREPANCY:{selisih:+.1f}{unit}"` (contoh `DISCREPANCY:-8.0kg`).

5. **[core/smart_contract.py](../core/smart_contract.py)** — Smart Contract Mock-Up (Praktikum 3 & Final Project)
   - `alamat_contract(contract_name, owner_address, tx_id)`: menghasilkan alamat deterministik `SC-MBG-<12 hex>`.
   - `class MBGProcurementContract`:
     - Menyimpan `self.records` (state terkini per `batch_id`) dan `self.history` (riwayat lengkap setiap perubahan: `action`, `block_index`, `tx_id`, `timestamp`, `actor`, `old_value`, `new_value`, `status_flag`).
     - `_cek_harga_contract(item_name, unit_price)`:
       - Komoditas tidak ada di HET -> **DITOLAK** (`CONTRACT REJECT`).
       - `unit_price <= 0` -> **DITOLAK**.
       - `unit_price > HET * 1.50` (+50% HET) -> **DITOLAK KERAS** (`CONTRACT REJECT`), transaksi tidak masuk pool dan tidak membentuk blok!
       - `HET * 1.15 < unit_price <= HET * 1.50` -> diterima dengan flag `ANOMALY_PRICE`.
       - `unit_price <= HET * 1.15` -> diterima dengan flag `NORMAL`.
     - `create_pengadaan(args, meta)`: menolak jika field kosong, `batch_id` duplikat, `quantity <= 0`, atau gagal `_cek_harga_contract`.
     - `update_pengadaan(args, meta)`: menolak jika `batch_id` tidak ada, status sudah `DELETED`, harga > +50% HET, atau `received_qty > 1.2 * quantity`. Jika `received_qty != quantity`, otomatis menghitung `DISCREPANCY:<selisih><unit>`. Mencatat `old_value` & `new_value` ke `history`.
     - `delete_pengadaan(args, meta)`: *soft delete* — mengubah `status` menjadi `"DELETED"`, menolak jika sudah `DELETED`, mencatat riwayat `DELETE`. Tidak pernah menghapus blok lama.
     - Fungsi pembaca state (read-only): `get_pengadaan(batch_id)`, `list_pengadaan(include_deleted)`, `get_summary()`.
   - `class ContractEngine`:
     - `apply_tx(tx, block_index)`: menerapkan 1 transaksi `CONTRACT_DEPLOY` atau `CONTRACT_CALL`.
     - `replay_from_chain(chain, extra_pool=())`: membangun ulang seluruh state contract 100% dari Block #0 sampai ujung rantai.
     - `simulasi_tx(tx, chain, pool=())`: mensimulasikan eksekusi transaksi baru pada salinan engine sementara sebelum transaksi diterima ke pool. Jika gagal, node langsung menolak dengan HTTP `400`.

6. **[core/block.py](../core/block.py)** — Struktur Block, Genesis, Hashing & Authority
   - `buat_genesis()`: Genesis Block deterministik (`index: 0`, `timestamp: 1758500000.0`, `previous_hash: "0"*64`, `nonce: 0`, `validator_node: "GENESIS"`). Identik di seluruh node!
   - `core_metadata_blok(blok)`: data inti blok yang ditandatangani validator (`authority_signature`).
   - `header_block(blok)`: header kanonik yang di-hash saat PoW. **Perhatikan:** field `mining_time_sec` sengaja **tidak dimasukkan** ke `header_block` karena durasi mining baru diketahui *setelah* nonce ditemukan — dengan cara ini `hitung_hash(blok)` selalu konsisten sebelum maupun sesudah mining!
   - `hitung_hash(blok, nonce)`: `SHA-256(header_block(blok) + b":" + str(nonce))`.
   - `verifikasi_authority_blok(blok, whitelist)`: mengecek `validator_node` ada di whitelist, `validator_public_key` cocok, dan `authority_signature` valid.
   - `verifikasi_pow_blok(blok, min_difficulty)`: mengecek `hitung_hash(blok) == blok["hash"]`, `difficulty >= min_difficulty`, dan hash diawali `"0" * difficulty`.

7. **[core/mempool.py](../core/mempool.py)** — Transaction Pool (Thread-Safe)
   - `class TransactionPool`: membungkus antrean transaksi pending dengan `threading.RLock()` (`add`, `has`, `count`, `list_all`, `take_batch`, `clear_mined`, `clear`).

8. **[core/blockchain.py](../core/blockchain.py)** — Orkestrator Inti Blockchain
   - Menggabungkan `IdentityRegistry`, `DomainValidator`, `ContractEngine`, `TransactionPool`, daftar `chain`, `peers`, dan `threading.RLock()`.
   - `tambah_transaksi(tx)`: urutan validasi ketat -> (1) struktur transaksi -> (2) ECDSA signature -> (3) cek duplikat di pool & chain -> (4) simulasi Smart Contract (untuk `CONTRACT_*`) atau `DomainValidator` (untuk `SHIPPED`/`RECEIVED`) -> masukkan ke mempool.
   - `siapkan_kandidat()`: cek node ada di whitelist validator -> ambil maksimal 20 tx dari pool -> susun kandidat blok -> tandatangani `authority_signature`.
   - `proof_of_work(kandidat)`: optimasi pre-hash `dasar = hashlib.sha256(header_block(kandidat) + b":")`, lalu loop `nonce = 0, 1, 2, ...` menggunakan `dasar.copy()` sampai `hexdigest().startswith("0" * difficulty)`. Mencatat `mining_time_sec`, `nonce`, dan `hash`.
   - `mine_block()`: siapkan kandidat -> jalankan PoW -> pastikan tip chain belum berubah -> append ke `self.chain` -> hapus tx dari mempool -> replay state contract -> simpan JSON (jika persistensi aktif).
   - `terima_blok_peer(blok)`: urutan validasi blok dari peer -> (1) struktur lengkap -> (2) **PoW valid** (kalau gagal -> kode `"invalid_pow"` -> HTTP `400 INVALID POW`) -> (3) **Authority validator & signature valid** -> (4) seluruh signature transaksi valid -> (5) posisi indeks (`ahead` / `stale` / `prev_mismatch`) -> (6) tidak ada tx duplikat -> (7) simulasi eksekusi smart contract valid -> append blok & bersihkan mempool!
   - `validasi_rantai(rantai)` & `is_chain_valid()`: memeriksa seluruh rantai dari blok #0 sampai ujung: Genesis identik, urutan `index`, kecocokan `hitung_hash(blok) == blok["hash"]`, kecocokan `previous_hash == prev["hash"]`, PoW, authority signature validator, dan ECDSA signature setiap transaksi. Jika ada kerusakan, melaporkan `index_rusak` (indeks blok pertama yang rusak), `alasan`, dan `detail`.
   - `replace_chain(kandidat_rantai_list)`: menerapkan **longest-chain rule**. Hanya mengadopsi rantai peer yang **valid penuh** dan **lebih panjang** dari rantai lokal (atau walau panjang sama bila rantai lokal sendiri rusak/tertamper!). Transaksi sah yang ada di blok terbuang (*orphaned*) dikembalikan ke mempool agar tidak hilang.
   - `daftar_anomali()`: mengumpulkan semua transaksi on-chain dengan `status_flag` bermasalah (`ANOMALY_PRICE` atau `DISCREPANCY:...`).

---

### B. Jaringan & REST API (`network/`)

9. **[network/sync_client.py](../network/sync_client.py)** — Helper HTTP Client
   - Wrapper `requests` yang aman terhadap timeout/peer offline: `kirim_post`, `kirim_get`, `daftarkan_identitas`, `daftarkan_peer`, `kirim_transaksi`, `broadcast_transaksi_ke_peers` (mengirim dengan `broadcast=False` agar tidak terjadi broadcast loop tak berujung!), `broadcast_blok_ke_peers`, `ambil_rantai_peers`.

10. **[network/node_server.py](../network/node_server.py)** — REST API Server Node (Flask, `0.0.0.0`)
    - Daftar seluruh 19 endpoint yang tersedia pada `cp3`:
      - `GET /health` — status node, role, difficulty, panjang chain, jumlah pool, peers, jumlah identitas.
      - `POST /identities/register` — daftarkan identitas aktor ke `IdentityRegistry`.
      - `POST /transactions/new` — terima transaksi bertanda tangan + opsional relay ke peers.
      - `GET /pool` — lihat jumlah & isi `TransactionPool`.
      - `POST /mine` — bentuk block candidate, jalankan PoW, append, kosongkan pool, broadcast blok ke semua peer (dengan log `[CP5]`, `[CP6]`, `[CP7]`, `[CP10]`).
      - `POST /blocks/receive` — terima & validasi blok peer; tolak `400 INVALID POW` dengan log `[CP11]` jika PoW tidak sah; otomatis jalankan `/nodes/resolve` jika kode `ahead` atau `prev_mismatch`.
      - `GET /chain` — ambil seluruh blok.
      - `GET /validate` — validasi seluruh rantai (log `[CP8]` valid / `[CP9]` rusak).
      - `POST /debug/tamper` — ubah paksa 1 field di blok lama tanpa hitung ulang hash (untuk demo deteksi manipulasi).
      - `POST /nodes/register` — daftarkan URL peer baru (termasuk IP LAN laptop lain).
      - `GET /nodes/resolve` — jalankan *longest-chain rule* terhadap seluruh peer.
      - `POST /config/difficulty` — ubah target difficulty PoW.
      - `GET /audit/anomalies` — daftar transaksi `ANOMALY_PRICE` & `DISCREPANCY`.
      - `POST /audit/verify-doc` — bandingkan SHA-256 file off-chain terhadap `doc_hash` on-chain.
      - `POST /contracts/deploy` — terima transaksi `CONTRACT_DEPLOY`.
      - `POST /contracts/call` — terima & validasi transaksi `CONTRACT_CALL` di Smart Contract.
      - `GET /contracts` — daftar semua smart contract terdeploy beserta ringkasannya.
      - `GET /contracts/<address>/state` — fungsi baca state on-chain contract (dukung query `?batch_id=...` dan `?include_deleted=true`).
      - `GET /explorer` — sajikan halaman [web/explorer.html](../web/explorer.html).

---

### C. Penyimpanan & Bukti Off-Chain (`storage/`)

11. **[storage/het_reference.json](../storage/het_reference.json)** — Tabel HET 6 komoditas MBG + batas toleransi 15%.
12. **[storage/offchain_store.py](../storage/offchain_store.py)** — `simpan_dan_replikasi()` menyalin nota/foto ke folder replika `NODE-BGN` & `NODE-AUDITOR` dan mengembalikan `doc_hash` SHA-256; `verify_doc(file_path, expected_doc_hash)` memeriksa apakah dokumen masih asli atau sudah diubah.
13. **[storage/persistence.py](../storage/persistence.py)** — `simpan_ledger()` (tulis atomik via file `.tmp` + `os.replace`) dan `muat_ledger()` ke `storage/ledgers/<node_id>.json` bila node dijalankan dengan `--persist`.

---

### D. Aplikasi Web CRUD & SQLite (`webapp/` dan `web/`)

14. **[webapp/db.py](../webapp/db.py)** — State Cache SQLite & Replay
    - `init_db(db_path)`: membuat tabel `contract_meta` dan `pengadaan`.
    - `clear_db(db_path)`: menghapus seluruh isi tabel SQLite (dipakai di Checkpoint #10 untuk membuktikan DB boleh dikosongkan).
    - `rebuild_from_chain(db_path, chain)`: mengosongkan SQLite, menjalankan `ContractEngine.replay_from_chain(chain)` dari Block #0, lalu mengisi ulang seluruh tabel SQLite.
    - `list_records(db_path, status)` & `get_record(db_path, batch_id)`: query cepat untuk halaman web.

15. **[webapp/app.py](../webapp/app.py)** & **[webapp/templates/](../webapp/templates/)** — Web CRUD Flask (port `5000`)
    - `GET /` (`index.html`): status koneksi node, alamat smart contract, ringkasan state on-chain, daftar pengadaan aktif (dari SQLite + nomor blok), dan arsip soft-delete.
    - `POST /contract/deploy`: menandatangani & mengirim `CONTRACT_DEPLOY` -> mine blok -> sync SQLite.
    - `GET/POST /create` (`form.html`): menandatangani & mengirim `CONTRACT_CALL` (`create_pengadaan`) ke node -> jika contract menolak (`400 CONTRACT REJECT`), tampilkan error & **tidak mine blok**; jika diterima (`201`), mine blok & broadcast -> sync SQLite.
    - `GET /detail/<batch_id>` (`detail.html`): tampilkan kondisi terkini + **tabel riwayat perubahan lengkap** (Blok #, Aksi, Waktu, Nilai Lama, Nilai Baru, Flag, TX ID) hasil telusur langsung dari rantai blockchain.
    - `GET/POST /edit/<batch_id>` (`form.html`): mengirim `CONTRACT_CALL` (`update_pengadaan`) -> membentuk blok baru tanpa menghapus nilai lama.
    - `POST /delete/<batch_id>`: mengirim `CONTRACT_CALL` (`delete_pengadaan`) -> *soft delete* pada blok baru.
    - `GET /integrity` (`integrity.html`) + aksi `/integrity/tamper`, `/integrity/clear-db`, `/integrity/rebuild`, `/integrity/resolve`, `/integrity/test-invalid-block`: panel lengkap untuk memperagakan Checkpoint #8 sampai #12 langsung dari browser!

16. **[web/explorer.html](../web/explorer.html)** — Web Explorer Read-Only (HTML/CSS/JS murni) yang dilayani di `http://127.0.0.1:5001/explorer`.

---

### E. Skrip Demo, Eksperimen, CLI, Pengujian & Docker

17. **[praktikum1/demo_cm1_mbg.py](../praktikum1/demo_cm1_mbg.py)** — Demo Praktikum 1 (CM1): identitas ECDSA, `doc_hash`, `SHIPPED` -> `RECEIVED` (`DISCREPANCY:-8.0kg`), struktur header blok, `is_chain_valid() == True` vs `False` setelah manipulasi.
18. **[experiments/exp0_hashing_avalanche.py](../experiments/exp0_hashing_avalanche.py)** — Bukti deterministik, one-way, avalanche effect 1 karakter (`13500` vs `13501`), dan `doc_hash`.
19. **[experiments/exp1_mbg_transactions.py](../experiments/exp1_mbg_transactions.py)** — Transaksi `NORMAL`, `ANOMALY_PRICE`, `DISCREPANCY` di 3 node + verifikasi konsistensi.
20. **[experiments/exp2_fork_longest_chain.py](../experiments/exp2_fork_longest_chain.py)** — Simulasi fork (1 blok di BGN vs 2 blok di AUDITOR) lalu resolusi lewat `/nodes/resolve`.
21. **[experiments/exp3_difficulty_bench.py](../experiments/exp3_difficulty_bench.py)** — Benchmark PoW `0000` vs `00000` (3 iterasi per level + rasio waktu).
22. **[praktikum3/demo_praktikum3_contract.py](../praktikum3/demo_praktikum3_contract.py)** — Demo Praktikum 3 (deploy contract, call create/update/delete, tolak aturan bisnis, replay state, tamper detection).
23. **[cli/demo_cli.py](../cli/demo_cli.py)** — Demo CM3 11+1 Checkpoint (mode interaktif menu `[1]`–`[12]`, mode otomatis `--run-all`, dan mode lintas 2 laptop `--lan-peer`).
24. **[cli/audit_cli.py](../cli/audit_cli.py)** — CLI Auditor MBG untuk melihat tabel anomali & uji `doc_hash` dokumen asli vs diubah.
25. **[cli/demo_cp3.py](../cli/demo_cp3.py)** — Verifikasi otomatis 12 Checkpoint Final Project.
26. **[tests/](../tests/)** — 11 automated tests (`test_crypto_tx.py`, `test_domain_mbg.py`, `test_blockchain_pow.py`, `test_network_sync.py`, `test_final_project.py`).
27. **[Dockerfile](../Dockerfile)** & **[docker-compose.yml](../docker-compose.yml)** — Menjalankan 3 container node (`5001–5003`) + 1 container `webapp` (`5000`) pada bridge network `mbg-net`.

---

## 2.4 Bank Pertanyaan & Jawaban Kunci untuk Tanya Jawab Individu (10 Menit)

Pelajari 11 pertanyaan berikut — ini adalah pertanyaan teknis yang paling sering ditanyakan dosen saat sesi tanya jawab individu:

1. **Mengapa sebelum di-hash SHA-256 harus memakai `json.dumps(..., sort_keys=True, separators=(",", ":"))`?**
   - Karena di Python/JSON, dictionary dengan isi sama bisa memiliki urutan key atau spasi berbeda saat dikirim antar-node. Jika urutan/spasi berbeda 1 byte saja, SHA-256 akan menghasilkan hash yang sama sekali berbeda (*Avalanche Effect*), sehingga validasi signature dan hash blok akan gagal. Serialisasi kanonik menjamin hasil hash **100% deterministik** di semua mesin.

2. **Mengapa field `signature` dan `status_flag` tidak ikut dihitung dalam payload yang ditandatangani transaksi?**
   - `signature` jelas belum ada sebelum proses signing. Sedangkan `status_flag` (`NORMAL`, `ANOMALY_PRICE`, `DISCREPANCY:...`) dievaluasi secara deterministik oleh node validator / smart contract saat transaksi diverifikasi. Jika `status_flag` ikut ditandatangani pengirim, maka begitu validator menempelkan flag anomali, tanda tangan pengirim akan rusak. Dengan mengecualikan `status_flag`, pengirim tidak bisa memalsukan flag-nya sendiri sekaligus tanda tangannya tetap valid.

3. **Mengapa `mining_time_sec` tidak dimasukkan ke `header_block()` saat menghitung hash PoW?**
   - Karena waktu penambangan (`mining_time_sec`) baru diketahui **setelah** loop Proof of Work menemukan `nonce` yang valid. Jika `mining_time_sec` dimasukkan ke hash blok, hash blok akan langsung berubah begitu waktu mining dicatat. Maka `header_block()` hanya memasukkan field tetap (`index`, `timestamp`, `transactions`, `previous_hash`, `validator_node`, `validator_public_key`, `authority_signature`, `difficulty`).

4. **Mengapa memakai Authority-Gated PoW + Longest-Chain Rule, bukan Quorum 2-dari-3 Instant Finality?**
   - Lapisan *Authority* (*Permissioned Whitelist* 3 instansi: BGN, Auditor, Daerah) memastikan hanya instansi berwenang yang boleh membuat blok (mencegah node liar). Sementara lapisan *PoW + Longest-Chain* tetap memungkinkan simulasi **fork & resolusi longest-chain** serta **penolakan blok non-PoW**, yang menjadi kompetensi wajib mata kuliah (CM2, CM3, Final Project).

5. **Bagaimana cara kerja Model Transaksi Dua Tahap Append-Only (`SHIPPED` -> `RECEIVED`)?**
   - Di blockchain, data tidak boleh ditimpa (*immutable*). Jadi saat pemasok mengirim barang, tercatat transaksi `SHIPPED` bertanda tangan `SUPPLIER`. Saat SPPG menerima barang, tidak mengubah transaksi pertama, melainkan membuat transaksi baru `RECEIVED` bertanda tangan `SPPG` yang merujuk ke `prev_tx_id` milik `SHIPPED`. Dari dua catatan permanen ini, node otomatis mendeteksi selisih (misal kirim 100 kg, terima 92 kg -> `DISCREPANCY:-8.0kg`).

6. **Mengapa nota / foto timbangan tidak disimpan langsung di dalam blok?**
   - Menyimpan file biner/gambar besar langsung di dalam blockchain membuat ukuran rantai membengkak dan lambat disinkronkan antar-node. Solusinya: file asli disimpan *off-chain* (direplikasi ke storage BGN & Auditor oleh `storage/offchain_store.py`), sementara **sidik jari SHA-256 (`doc_hash`)** dicatat *on-chain*. Jika isi nota diubah 1 karakter saja, hash file tidak lagi cocok dengan `doc_hash` di blockchain (`/audit/verify-doc`).

7. **Apa bedanya validasi di Smart Contract Mock-Up (`core/smart_contract.py`) dengan `if` biasa di controller Flask (`webapp/app.py`)?**
   - Controller web (`webapp/app.py`) **tidak memutuskan sah/tidaknya aturan bisnis**; ia hanya membungkus input menjadi transaksi `CONTRACT_CALL` bertanda tangan lalu mengirimnya ke node. Node lah yang mengeksekusi simulasi `MBGProcurementContract` sebelum menerima transaksi ke pool (dan peer juga memvalidasi ulang saat menerima blok!). Artinya, meskipun seseorang mencoba *bypass* antarmuka web dan mengirim `curl` langsung ke node, aturan bisnis (seperti harga > +50% HET atau mengubah batch `DELETED`) **tetap ditolak oleh contract** dan **tidak pernah menghasilkan blok**.

8. **Mengapa aplikasi web memakai SQLite kalau sudah ada Blockchain? Bukankah datanya ganda?**
   - Blockchain adalah struktur rantai *append-only* yang lambat jika harus dipindai dari Blok #0 setiap kali halaman web dibuka. SQLite berperan sebagai **indeks / cache state terkini** agar halaman Read cepat. Kunci arsitekturnya: **SQLite boleh dikosongkan (`clear_db`) dan dibangun ulang 100% dari rantai blok (`rebuild_from_chain` / replay)** — tetapi rantai blok **tidak pernah** dibangun ulang dari SQLite.

9. **Bagaimana operasi Update dan Delete bekerja di sistem yang sifatnya *immutable*?**
   - **Update** tidak menimpa blok lama, melainkan menambahkan blok baru berisi transaksi `update_pengadaan`. SQLite memperbarui baris terkini, sementara halaman **Riwayat** membaca seluruh blok sehingga nilai lama dan nilai baru beserta waktunya tetap terlihat.
   - **Delete** dilakukan sebagai **Soft Delete** (`delete_pengadaan`): menambahkan blok baru yang mengubah status menjadi `DELETED`. Data hilang dari daftar aktif di web, tetapi seluruh jejak historisnya tetap tersimpan permanen di rantai dan tampil di arsip soft delete.

10. **Apa yang terjadi jika seorang oknum mengubah harga pada Blok #1 secara paksa di memori/file satu node?**
    - Ada 3 efek berantai: (1) Hash ulang Blok #1 berubah dan tidak lagi sama dengan `blok["hash"]` tersimpan (dan tidak lagi diawali `0000`), (2) Tanda tangan ECDSA transaksi di Blok #1 menjadi tidak valid, (3) Tautan `previous_hash` pada Blok #2 putus jika hash Blok #1 diubah. Saat `/validate` dipanggil, sistem langsung melaporkan `valid = False` beserta `index_rusak = 1`. Selanjutnya node tersebut dapat dipulihkan dari 2 peer yang masih sehat melalui `/nodes/resolve`.

11. **Apa keterbatasan sistem prototipe ini secara jujur? (Penting untuk Bab 8 Laporan & Tanya Jawab!)**
    - Kunci validator konsorsium pada mode demo diturunkan dari seed deterministik agar mudah dijalankan lintas Docker/2 laptop; pada produksi nyata, tiap instansi harus memakai HSM/keypair rahasia terpisah dan pertukaran sertifikat PKI.
    - Private key wallet aktor disimpan tanpa passphrase di folder lokal `keys/`.
    - Komunikasi antar-node memakai HTTP biasa (belum HTTPS/TLS) dan belum ada autentikasi login user / RBAC pada antarmuka web.
    - `difficulty` PoW bersifat statis (belum *auto-adjust* seperti Bitcoin), dan tidak ada insentif/reward mining karena sifatnya jaringan konsorsium instansi pemerintah.
    - Endpoint `/debug/tamper` hanya disediakan untuk demonstrasi perkuliahan dan harus dinonaktifkan pada lingkungan produksi.

---

## 2.5 Saran Pembagian Peran untuk 4–5 Anggota Kelompok

Agar setiap anggota punya bagian jelas di laporan (Bab 7), riwayat commit Git, dan siap menghadapi tanya jawab individu 10 menit:

| Anggota | Peran Utama | Modul yang Dikuasai & Dijelaskan |
| :--- | :--- | :--- |
| **Anggota 1** | Kriptografi, Wallet & Model Data MBG | `core/crypto.py`, `core/wallet.py`, `core/transaction.py`, `core/domain_rules.py`, `storage/het_reference.json`, `storage/offchain_store.py`, `exp0_hashing_avalanche.py` |
| **Anggota 2** | Inti Blockchain, PoW & Validasi Integritas | `core/block.py`, `core/mempool.py`, `core/blockchain.py`, `storage/persistence.py`, `praktikum1/demo_cm1_mbg.py`, `exp3_difficulty_bench.py` |
| **Anggota 3** | Jaringan Multi-Node, Broadcast, Fork & Docker | `network/node_server.py`, `network/sync_client.py`, `Dockerfile`, `docker-compose.yml`, `exp1`, `exp2`, `cli/demo_cli.py`, `cli/audit_cli.py`, setup lintas 2 laptop |
| **Anggota 4** | Smart Contract Mock-Up (Praktikum 3) | `core/smart_contract.py`, endpoint `/contracts/*` di `node_server.py`, `praktikum3/demo_praktikum3_contract.py`, perbandingan EVM vs Python |
| **Anggota 5** *(atau dibagi ke Anggota 1–4 jika berempat)* | Aplikasi Web CRUD Flask, SQLite Replay & Pengujian | `webapp/db.py`, `webapp/app.py`, `webapp/templates/*`, `web/explorer.html`, `cli/demo_cp3.py`, `tests/` |

---

## 2.6 Checklist Persiapan Hari-H Demo (Pertemuan ke-15)

1. [ ] Seluruh laptop yang dipakai demo sudah mengaktifkan `.venv` dan lulus `pytest -v` (11/11 passed).
2. [ ] Jika demo **lintas 2 laptop** (target kategori **Sangat Baik**):
   - Hubungkan Laptop A dan Laptop B ke **1 hotspot HP yang sama** (hindari Wi-Fi kampus yang memblokir komunikasi antar-client / *AP isolation*).
   - Cek IP masing-masing (`ip addr` / `ipconfig`) dan buka firewall port `5000–5003`.
   - Uji `curl http://<IP_LAWAN>:5002/health` sebelum masuk sesi demo.
3. [ ] Buka 2 jendela berdampingan di layar proyektor:
   - **Kiri:** Browser membuka `http://127.0.0.1:5000` (Web CRUD MBG) + tab kedua `http://127.0.0.1:5001/explorer`.
   - **Kanan:** Terminal node `NODE-BGN` (`5001`) dan `NODE-AUDITOR` (`5002`) sehingga log `[SC]`, `[CP5]`, `[CP6]`, `[CP7]`, `[CP9]`, `[CP10]`, `[CP11]` terlihat jelas bersamaan saat tombol di browser diklik.
4. [ ] Hapus file `storage/mbg_state.db` lama sebelum mulai agar demo dimulai dari kondisi bersih (Genesis Block), sehingga Deploy Smart Contract tercatat rapi di Blok #1, Create di Blok #2, Update di Blok #3, dan Soft Delete di Blok #4.
5. [ ] Pastikan seluruh anggota hadir, sudah membaca bagian masing-masing di dokumen ini, dan siap menjawab jujur jika ada pertanyaan kritis dari dosen.
