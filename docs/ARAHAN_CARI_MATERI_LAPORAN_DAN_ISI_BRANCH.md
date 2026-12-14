# Arahan Mencari Materi Penyusunan Laporan & Penjelasan Lengkap Isi Tiap Branch

Dokumen ini menjawab dua hal sekaligus:
1. **Penjelasan tuntas isi, perbedaan, dan cara pakai setiap branch Git (`main`, `cp1`, `cp2`, `cp3`).**
2. **Arahan praktis mencari materi, jurnal/referensi (APA Style), kata kunci pencarian, serta pemetaan bahan ke setiap bab laporan** untuk CM1, CM2, CM3, Praktikum 3 (Bagian A), Final Project (Bagian B), dan tugas perbandingan di LMS.

---

# BAGIAN 1: PENJELASAN LENGKAP ISI & CARA PAKAI TIAP BRANCH

Repositori proyek ini disusun bertahap mengikuti alur perkuliahan (*cumulative branching*): setiap branch baru dibangun di atas branch sebelumnya, sehingga **tidak ada kode praktikum lama yang hilang** dan **setiap branch bisa langsung di-checkout dan dijalankan mandiri**.

## 1.1 Ringkasan Perbandingan 4 Branch

| Branch | Commit Terakhir | Jumlah File | Fokus Tugas / Sub-CPMK | Fitur Inti yang Ditambahkan | Perintah Utama Menjalankan |
| :--- | :---: | :---: | :--- | :--- | :--- |
| **`main`** | `7900e0d` | 4 file | Setup awal repositori | `.gitignore`, `requirements.txt`, `AI_USAGE_LOG.md`, `README.md` | *(hanya setup dasar, belum ada kode blockchain)* |
| **`cp1`** | `67fc5c5` | 22 file | **CM1 (Sub-CPMK 1) & CM2 (Sub-CPMK 2)** — Praktikum 1 & 2 | Core dasar (`crypto`, `block`, `blockchain`), 3 node Flask + Docker Compose, HET MBG, demo CM1, 4 eksperimen CM2 (`exp0`–`exp3`) | `python praktikum1/demo_cm1_mbg.py` · `python experiments/exp0..exp3` · `docker compose up -d` |
| **`cp2`** | `5b24667` | 41 file | **CM3 / Project Based 1 (Sub-CPMK 5)** — 11+1 Checkpoint | Modul penuh (`wallet`, `transaction`, `domain_rules`, `mempool`, `sync_client`, `offchain_store`, `persistence`), full REST API + broadcast + tolak Non-PoW, `demo_cli.py`, `audit_cli.py`, `web/explorer.html`, 10 pytest | `python cli/demo_cli.py --run-all` · `python cli/demo_cli.py` · `python cli/audit_cli.py --demo` · `pytest -v` |
| **`cp3`** *(HEAD)* | `c83ee7b` | 55+ file | **Praktikum 3 & Final Project (Sub-CPMK 6)** — Web CRUD + SQLite + 12 Checkpoint | Smart Contract Mock-Up (`core/smart_contract.py`), endpoint `/contracts/*`, demo Praktikum 3, SQLite state & replay (`webapp/db.py`), Web CRUD Flask (`webapp/app.py` + 5 template), `demo_cp3.py`, 11 pytest, Docker + `webapp` (:5000) | `python praktikum3/demo_praktikum3_contract.py` · `python cli/demo_cp3.py` · `python -m webapp.app` · `pytest -v` |

---

## 1.2 Rincian File & Perbedaan Konkret Setiap Branch

### 1) Branch `main` (4 file — Fondasi Repositori)
Isi:
- `.gitignore` — mengabaikan `__pycache__/`, `.venv/`, `keys/`, file runtime, serta folder/file rujukan lokal.
- `requirements.txt` — daftar pustaka yang diizinkan (`flask`, `requests`, `ecdsa`, `pytest`).
- `AI_USAGE_LOG.md` — template transparansi penggunaan AI.
- `README.md` — gambaran singkat arsitektur dan peta branch.

**Kapan dipakai:** Sebagai titik awal bersih repositori sebelum masuk ke kode Checkpoint 1.

---

### 2) Branch `cp1` (22 file — Case Method 1 & Case Method 2)
Dibuat dari `main`. Menambahkan **18 file baru**:
- **`core/` (3 modul inti sederhana):**
  - `core/crypto.py` — `canonical()`, SHA-256 string/objek/file, ECDSA keygen/sign/verify, alamat `MBG-...`.
  - `core/block.py` — Genesis Block deterministik, `header_block()`, `hitung_hash()`, `authority_signature`.
  - `core/blockchain.py` — rantai blok dasar, evaluasi HET (`ANOMALY_PRICE`) & selisih (`DISCREPANCY`), PoW configurable difficulty, `is_chain_valid()`, `replace_chain()`.
- **`network/node_server.py` (versi CP1 — 10 endpoint):** `/health`, `/chain`, `/pool`, `/transactions/new`, `/mine`, `/nodes/register`, `/nodes/resolve`, `/validate`, `/config/difficulty`, `/debug/tamper`.
- **`storage/`:** `het_reference.json` (6 komoditas MBG) dan `sample_docs/` (2 file nota dummy untuk `doc_hash`).
- **`praktikum1/demo_cm1_mbg.py`:** Demo CM1 (identitas Pemasok & SPPG, `SHIPPED` 100 kg -> `RECEIVED` 92 kg, header blok, validasi normal vs manipulasi blok lama).
- **`experiments/` (4 skrip eksperimen CM2):**
  - `exp0_hashing_avalanche.py` — deterministik, one-way, avalanche 1 karakter (`13500` vs `13501`), `doc_hash`.
  - `exp1_mbg_transactions.py` — transaksi `NORMAL`, `ANOMALY_PRICE`, `DISCREPANCY` di 3 node.
  - `exp2_fork_longest_chain.py` — simulasi fork (1 blok di BGN vs 2 blok di AUDITOR) + resolusi `/nodes/resolve`.
  - `exp3_difficulty_bench.py` — benchmark waktu & nonce difficulty `0000` vs `00000`.
- **Docker & Docs:** `Dockerfile`, `docker-compose.yml` (3 node: `5001`, `5002`, `5003`), `docs/CM1_OUTLINE_NOTES.md`, `docs/CM2_EXPERIMENT_GUIDE.md`.

**Kapan dipakai:** Saat demo/pengumpulan CM1 dan CM2, atau saat ingin melihat versi paling ringkas sebelum modularisasi penuh.

---

### 3) Branch `cp2` (41 file — Case Method 3 / Project Based 1)
Dibuat dari `cp1`. **Seluruh file `praktikum1/` dan `experiments/` dari `cp1` dipertahankan**, ditambah **19 file baru** dan peningkatan arsitektur:
- **Modularisasi penuh `core/` (+4 modul baru):**
  - `core/wallet.py` — `Wallet` (simpan private key lokal di `keys/*.key`) & `IdentityRegistry`.
  - `core/transaction.py` — `Transaction` & validasi struktur ketat `SHIPPED`/`RECEIVED`.
  - `core/domain_rules.py` — `DomainValidator` terpisah (validasi role `SUPPLIER`/`SPPG`, HET, selisih).
  - `core/mempool.py` — `TransactionPool` thread-safe terpisah.
  - Upgrade `core/block.py` & `core/blockchain.py` — tambah `terima_blok_peer()` (menolak blok non-PoW dengan `invalid_pow` dan non-validator), pengembalian tx blok orphan ke pool saat `replace_chain()`, serta `daftar_anomali()`.
- **Upgrade `network/` (+1 modul baru):**
  - `network/sync_client.py` — helper HTTP broadcast transaksi, broadcast blok, & sinkronisasi lintas 2 laptop.
  - `network/node_server.py` naik menjadi **15 endpoint** (tambah `/identities/register`, `/blocks/receive`, `/audit/anomalies`, `/audit/verify-doc`, `/explorer`, plus broadcast otomatis saat `/mine` dan log bertag `[CP1]`–`[CP11]`).
- **Penyimpanan `storage/` (+5 file):** `offchain_store.py` (replikasi bukti ke `NODE-BGN` & `NODE-AUDITOR` + `verify_doc`), `persistence.py` (simpan/muat ledger JSON per node), dan 3 dokumen sampel di `storage/offchain_docs/`.
- **Antarmuka CLI & Explorer (+3 file):**
  - `cli/demo_cli.py` — Mode interaktif (`[1]`–`[12]`), mode otomatis (`--run-all` CP #1–#11), dan mode lintas 2 laptop (`--lan-peer`).
  - `cli/audit_cli.py` — CLI khusus Auditor (daftar anomali + uji `doc_hash` asli vs diubah).
  - `web/explorer.html` — Web Explorer read-only di `/explorer`.
- **Automated Tests (`tests/` — 4 file, 10 test):** `test_crypto_tx.py`, `test_domain_mbg.py`, `test_blockchain_pow.py`, `test_network_sync.py`.

**Kapan dipakai:** Saat demo/pengumpulan Case Method 3 / Project Based 1 (11+1 Checkpoint).

---

### 4) Branch `cp3` (55+ file — Praktikum 3 & Final Project / Sub-CPMK 6) *[BRANCH AKTIF SAAT INI]*
Dibuat dari `cp2`. **Seluruh fitur `cp1` dan `cp2` tetap utuh dan lulus test**, ditambah **14+ file baru** untuk Praktikum 3 & Final Project:
- **Smart Contract Mock-Up (`core/smart_contract.py`):**
  - `MBGProcurementContract` (alamat `SC-MBG-<12 hex>`, 3 fungsi ubah state `create_pengadaan`, `update_pengadaan`, `delete_pengadaan`, 3 fungsi baca state `get_pengadaan`, `list_pengadaan`, `get_summary`).
  - `ContractEngine` (`apply_tx`, `simulasi_tx`, `replay_from_chain`).
  - Aturan bisnis ditegakkan di contract: tolak keras harga > +50% HET, tolak duplikat batch, tolak komoditas di luar HET, tolak ubah data `DELETED`.
  - Upgrade `core/transaction.py`, `core/wallet.py`, `core/blockchain.py`, dan `network/node_server.py` (naik menjadi **19 endpoint** dengan `/contracts/deploy`, `/contracts/call`, `/contracts`, `/contracts/<address>/state`).
- **Praktikum 3 (`praktikum3/demo_praktikum3_contract.py`):** Demo mandiri deploy, eksekusi, penolakan aturan bisnis, replay state, dan uji tampering.
- **Aplikasi Web CRUD Flask + SQLite (`webapp/` — 8 file):**
  - `webapp/db.py` — SQLite state cache (`init_db`, `clear_db`, `rebuild_from_chain`).
  - `webapp/app.py` — Web CRUD Flask (port `5000`) terhubung ke 3 node lewat REST API.
  - `webapp/templates/` — `base.html`, `index.html`, `form.html`, `detail.html`, `integrity.html`.
- **Demo, Test, Docker & Dokumentasi Final Project:**
  - `cli/demo_cp3.py` — runner otomatis 12 checkpoint Final Project.
  - `tests/test_final_project.py` — integration test penuh 12 checkpoint (total 11/11 test lulus).
  - `docker-compose.yml` — ditambah service `webapp` di port `5000` (berjalan bersama 3 node `5001–5003`).
  - `docs/PRAKTIKUM3_AND_FINAL_NOTES.md`, `docs/PANDUAN_LENGKAP_PROYEK_DAN_NON_KODE.md`, dan dokumen ini.

**Kapan dipakai:** Untuk Praktikum 3, Final Project (Pertemuan ke-15), dan sebagai **branch terlengkap** yang mencakup semua tahap dari awal sampai akhir.

### Cara Aman Berpindah Branch di Git
```bash
# 1. Cek branch aktif dan pastikan tidak ada perubahan belum di-commit
git status
git branch -a

# 2. Pindah ke branch yang diinginkan
git checkout cp1   # untuk demo CM1 / CM2
git checkout cp2   # untuk demo CM3 (11+1 checkpoint)
git checkout cp3   # untuk Praktikum 3 & Final Project (terlengkap)
```

---

# BAGIAN 2: ARAHAN MENCARI MATERI & REFERENSI UNTUK MENYUSUN LAPORAN

Dokumen catatan teknis yang sudah ada sebelumnya (`CM1_OUTLINE_NOTES.md`, `CM2_EXPERIMENT_GUIDE.md`, `PRAKTIKUM3_AND_FINAL_NOTES.md`, `PANDUAN_LENGKAP_PROYEK_DAN_NON_KODE.md`) fokus pada *isi teknis proyek & checklist*. Bagian di bawah ini secara khusus memandu **di mana mencari jurnal/referensi, kata kunci pencarian yang tepat, paper utama apa yang perlu diunduh/dibaca, dan bagaimana memetakannya ke tiap bab laporan**.

## 2.1 Daftar Portal Pencarian Jurnal & Sumber Tepercaya
Gunakan urutan portal berikut (gratis / open access / bisa dicari DOI-nya):
1. **Google Scholar** (`scholar.google.com`) — paling cepat untuk mencari judul paper, melihat jumlah sitasi, dan klik tombol tanda kutip (`"`) -> pilih **APA** untuk menyalin sitasi awal (tetap cek ulang huruf kapital & tahunnya!).
2. **MDPI Open Access** (`mdpi.com`, jurnal *Applied Sciences*, *Future Internet*, *Sensors*, *Foods*, *Sustainability*) — 100% gratis unduh PDF penuh, sangat kaya paper *blockchain agri-food supply chain* dan *permissioned blockchain*.
3. **IEEE Xplore** (`ieeexplore.ieee.org`) & **ScienceDirect / Elsevier** (`sciencedirect.com`) — jurnal bereputasi tinggi (Q1/Q2) untuk survei keamanan blockchain, konsensus, dan *software engineering for blockchain*.
4. **arXiv** (`arxiv.org`) & **NIST CSRC** (`csrc.nist.gov`) — gratis untuk standar resmi kriptografi (FIPS 180-4 SHA-256, FIPS 186-4 ECDSA) dan preprint paper blockchain.
5. **Sumber Resmi Domain MBG Indonesia (untuk Latar Belakang & Data HET):**
   - **Peraturan Presiden RI No. 83 Tahun 2024** tentang **Badan Gizi Nasional (BGN)** (dasar hukum aktor `NODE-BGN` dan Program Makan Bergizi Gratis).
   - **Badan Pangan Nasional (Bapanas)** — *Panel Harga Pangan* (`panelharga.badanpangan.go.id`) dan Peraturan Bapanas tentang HET Beras/Pangan Pokok (dasar angka referensi `storage/het_reference.json`).
   - **BPKP / LKPP** — publikasi tentang risiko kecurangan pengadaan (*procurement fraud*: mark-up harga & kekurangan volume pengiriman) sebagai latar belakang masalah audit.

---

## 2.2 Arahan Cari Materi per Laporan

### A. Laporan Case Method 1 (CM1 — Desain Arsitektur, Maks 10 Halaman, Min 5 Jurnal Internasional APA)

| Bagian Laporan CM1 | Materi yang Harus Dicari | Kata Kunci Pencarian (Google Scholar) | Referensi Utama yang Disarankan |
| :--- | :--- | :--- | :--- |
| **1. Latar Belakang & Masalah MBG** | Fakta Program MBG, peran BGN & SPPG, risiko mark-up harga HET & penyusutan volume bahan pangan | `"Badan Gizi Nasional" Perpres 83 2024`, `"food supply chain" blockchain traceability transparency` | Perpres No. 83 Tahun 2024; **Kamilaris, Fonts, & Prenafeta-Boldú (2019)** (*Trends in Food Science & Technology*); **Tian (2016/2017)** (*Agri-food supply chain traceability*) |
| **2. Evaluasi Kelayakan & Perbandingan Industri (WAJIB)** | Kerangka desain aplikasi blockchain **Marchesi et al. (2022)**: analisis kelayakan (*do you need a blockchain?*), pemisahan *on-chain* vs *off-chain*, pemodelan aktor, arsitektur sistem | `"Marchesi" 2022 blockchain "design" OR "architecture" OR "decentralized applications"` | **Marchesi, L., Marchesi, M., & Tonelli, R. (2022)** — *ABCDE—Agile Block Chain DApp Engineering* / *A design process for decentralized applications* (WAJIB baca abstrak, metodologi desain, dan bagian *decision criteria* / *architecture* untuk tabel perbandingan!) |
| **3. Struktur Block & Kriptografi** | Prinsip *hash-linked list*, SHA-256, tanda tangan digital ECDSA (`secp256k1`), pemisahan kunci publik/privat | `"FIPS 180-4" SHA-256`, `"ECDSA" blockchain digital signature security` | **Nakamoto (2008)** (*Bitcoin Whitepaper*); **NIST FIPS 180-4 (2015)** (*Secure Hash Standard*); **Johnson, Menezes, & Vanstone (2001)** (*The Elliptic Curve Digital Signature Algorithm (ECDSA)*) |
| **4. Konsensus & Topologi Konsorsium** | Perbedaan blockchain publik vs konsorsium (*permissioned*), alasan memilih *Authority-Gated PoW* | `"consortium blockchain" supply chain architecture`, `"permissioned blockchain" government procurement` | **Casino, Dasaklis, & Patsakis (2019)** (*A systematic literature review of blockchain-based applications*, Telematics and Informatics); **Zheng et al. (2018)** (*Blockchain challenges and opportunities*) |
| **5. Analisis Min. 3 Ancaman Keamanan & Mitigasi** | Serangan pada blockchain: *tampering/51% attack*, *Sybil attack*, *transaction malleability/forgery*, manipulasi data *off-chain* (*garbage-in garbage-out*) | `"security of blockchain systems" survey threats mitigation`, `blockchain "Sybil" "tampering" supply chain` | **Li, Jiang, Chen, Luo, & Wen (2020)** (*A survey on the security of blockchain systems*, Future Generation Computer Systems); **Conti et al. (2018)** (*A survey on security and privacy issues of Bitcoin*, IEEE) |
| **6. Roadmap & Demo Praktikum 1** | Tidak perlu cari jurnal — ambil langsung dari struktur proyek `cp1` -> `cp2` -> `cp3` dan hasil eksekusi `praktikum1/demo_cm1_mbg.py` | — | Data primer hasil eksekusi kode kelompok sendiri |

> **Tips Khusus Membaca Marchesi et al. (2022):** Saat membuka paper Marchesi et al. (2022), cukup fokus pada 4 bagian: (1) *Abstrak & Pendahuluan* (masalah rekayasa sistem blockchain), (2) *Kriteria Evaluasi / Kelayakan Blockchain* (apakah kasus butuh blockchain?), (3) *Pola Desain On-Chain vs Off-Chain* (kenapa dokumen besar disimpan off-chain dan hash-nya on-chain), dan (4) *Arsitektur Sistem*. Bandingkan keempat poin itu secara jujur dalam tabel dengan desain proyek MBG kita!

---

### B. Laporan Case Method 2 (CM2 — Kriptografi & Konsensus, Maks 10 Halaman, Min 5 Jurnal/Whitepaper APA)

| Bagian Laporan CM2 | Materi yang Harus Dicari | Kata Kunci Pencarian | Referensi Utama yang Disarankan |
| :--- | :--- | :--- | :--- |
| **1. Fungsi Hash & 4 Sifat Wajib** | Definisi formal: **Deterministik**, **One-Way (*Pre-image Resistance*)**, **Avalanche Effect** (ubah 1 bit/karakter -> ubah ~50% bit output), dan **Collision Resistance** ($2^{128}$ operasi pada SHA-256 via *birthday paradox*) | `"cryptographic hash function" "pre-image" "collision resistance" "avalanche effect" SHA-256` | **NIST FIPS 180-4 (2015)**; **Paar & Pelzl (2010)** (*Understanding Cryptography*, Bab 11: Hash Functions); **Katz & Lindell (2020)** (*Introduction to Modern Cryptography*) |
| **2. Perbandingan Min. 2 Mekanisme Konsensus** | Wajib bahas **Proof of Work (PoW)** + minimal 1 pembanding (**PoA**, **PBFT**, **PoS**, atau **DPoS**): cara kerja, toleransi kesalahan (*fault tolerance*), konsumsi energi, latensi/finalitas, dan kecocokan untuk jaringan konsorsium MBG | `"distributed consensus protocols" blockchain survey PoW PBFT PoA PoS`, `"consensus algorithms" blockchain comparison` | **Nakamoto (2008)** (PoW & longest-chain); **Xiao, Zhang, Lou, & Hou (2020)** (*A Survey of Distributed Consensus Protocols for Blockchain Networks*, IEEE Communications Surveys & Tutorials); **Castro & Liskov (1999)** (*Practical Byzantine Fault Tolerance / PBFT*); **Zheng et al. (2017/2018)** |
| **3. Fork & Longest-Chain Rule** | Mengapa *temporary fork* terjadi di jaringan terdistribusi (latensi propagasi/mining bersamaan) dan bagaimana *longest-chain rule* memulihkan konsistensi | `blockchain "fork" "longest chain rule" Nakamoto consensus` | **Nakamoto (2008)** (Section 5 & 11); **Decker & Wattenhofer (2013)** (*Information Propagation in the Bitcoin Network*, IEEE P2P) |
| **4. Analisis Difficulty PoW (`0000` vs `00000`)** | Penjelasan matematis mengapa menambah 1 nol heksadesimal memperberat komputasi rata-rata **$16\times$** (1 karakter hex = 4 bit -> probabilitas cocok per percobaan $1/16^d$: $d=4$ rata-rata $65.536$ percobaan, $d=5$ rata-rata $1.048.576$ percobaan) | `"Proof of Work" target difficulty hash probability 16` | **Antonopoulos (2017)** (*Mastering Bitcoin*, Bab 10: Mining and Consensus) + data tabel aktual dari `experiments/exp3_difficulty_bench.py` |
| **5. Praktikum 2 (8 Checkpoint & 3 Eksperimen)** | Ambil langsung dari screenshot Docker Compose + output `exp0`–`exp3` pada branch `cp1` | — | Data primer hasil eksperimen tim |

---

### C. Laporan Case Method 3 / Project Based 1 (CM3 — Prototipe Python, Maks 12 Halaman)

| Bagian Laporan CM3 | Materi yang Harus Dicari | Kata Kunci Pencarian | Referensi & Bahan Utama |
| :--- | :--- | :--- | :--- |
| **1. Arsitektur Node & Mempool** | Peran *Transaction Pool / Mempool* dalam menampung transaksi terverifikasi sebelum masuk kandidat blok, pencegahan *double entry* (`tx_id`) | `blockchain "mempool" OR "transaction pool" architecture`, `peer-to-peer blockchain node synchronization REST` | **Antonopoulos (2017)** (*Mastering Bitcoin*, Bab 6 & 8); **Nakamoto (2008)** |
| **2. Tanda Tangan Transaksi ECDSA** | Alur pembuatan kunci privat/publik, alamat pseudonim, verifikasi signature sebelum transaksi diterima node | `"ECDSA" transaction verification blockchain Python` | **Johnson et al. (2001)**; Dokumentasi resmi pustaka `ecdsa` & Python `hashlib` |
| **3. Penjelasan 8 Fitur & 11+1 Checkpoint** | Ambil dari kode branch `cp2` (`core/`, `network/`, `cli/demo_cli.py`, `cli/audit_cli.py`) dan screenshot output `python cli/demo_cli.py --run-all` + uji 2 laptop (`--lan-peer`) | — | Data primer kode & log `[CP1]`–`[CP11]` proyek sendiri |

---

### D. Laporan Gabungan Checkpoint 3 — Bagian A (Praktikum 3) & Bagian B (Final Project, Maks 15 Halaman)

| Bagian Laporan CP3 | Materi yang Harus Dicari | Kata Kunci Pencarian | Referensi Utama yang Disarankan |
| :--- | :--- | :--- | :--- |
| **Bagian A: Konsep Smart Contract & Perbandingan EVM** | Definisi smart contract (*self-executing code*), elemen EVM (bytecode, alamat kontrak, gas, Merkle Patricia Trie, `require`/`revert`, determinisme state) untuk dibandingkan dengan `MBGProcurementContract` Python kita | `"Ethereum Whitepaper" Buterin 2014`, `"Ethereum Yellow Paper" Wood 2014`, `Nick Szabo "Smart Contracts" 1997`, `smart contract architecture survey` | **Szabo (1997)** (*Formalizing and Securing Relationships on Public Networks*); **Buterin (2014)** (*Ethereum Whitepaper*); **Wood (2014)** (*Ethereum Yellow Paper*); **Zheng et al. (2020)** (*An overview on smart contracts: Challenges, advances and platforms*, Future Generation Computer Systems) |
| **Bagian B (Bab 1–3): Integrasi Web CRUD + SQLite + Blockchain** | Konsep arsitektur *hybrid on-chain/off-chain*, **Event Sourcing / CQRS / State Replay** (blockchain sebagai *immutable event log*, SQLite sebagai *read projection/index* yang bisa di-rebuild), serta pola *Soft Delete* pada ledger *append-only* | `"on-chain" "off-chain" hybrid blockchain database`, `blockchain "event sourcing" OR "state replay" SQLite`, `CRUD web application blockchain integration` | **Eberhardt & Tai (2017)** (*On or Off the Blockchain? Insights on Off-Chaining Computation and Data*, ESOCC); **Xu et al. (2019)** (*Architecture for Blockchain Applications*, Springer); dokumentasi Flask & SQLite |
| **Bagian B (Bab 4–5): Kode Utama & 12 Checkpoint** | Ambil langsung dari branch `cp3` (`core/smart_contract.py`, `webapp/db.py`, `webapp/app.py`, `network/node_server.py`) + screenshot berdampingan **Browser (`:5000`) + Terminal Node (`:5001–5003`)** | — | Data primer hasil demo live & `cli/demo_cp3.py` |
| **Bagian B (Bab 8): Analisis Keterbatasan & Pengembangan** | Bandingkan prototipe lokal kita dengan tantangan dunia nyata: skalabilitas, manajemen kunci (HSM/PKI), keamanan transport (HTTPS/TLS), autentikasi RBAC, dan *oracle problem* (validasi fakta fisik timbangan) | `blockchain supply chain limitations "oracle problem" scalability key management` | **Kamilaris et al. (2019)**; **Zheng et al. (2018)**; refleksi jujur dari `docs/PANDUAN_LENGKAP_PROYEK_DAN_NON_KODE.md` |

---

### E. Bonus — Arahan Materi untuk Tugas Perbandingan di Sidebar LMS (Hyperledger Fabric vs Ethereum Whitepaper)

Jika di sidebar LMS ada tugas terpisah **Perbandingan Hyperledger Fabric & Ethereum Whitepaper**, sumber primernya hanya 2 dokumen wajib ini:
1. **Ethereum Whitepaper:** Buterin, V. (2014). *A Next-Generation Smart Contract and Decentralized Application Platform*. (Cari: `"Ethereum whitepaper" Vitalik Buterin PDF` di `ethereum.org`).
   - Fokus baca: *Account-based model*, *State Transition Function*, *Gas & EVM*, *Permissionless Public Network*, *Smart Contract (Solidity)*.
2. **Hyperledger Fabric Paper:** Androulaki, E., Barger, A., Bortnikov, V., Cachin, C., Christidis, K., De Caro, A., ... & Yellick, J. (2018). *Hyperledger Fabric: A Distributed Operating System for Permissioned Blockchains*. Proceedings of the Thirteenth EuroSys Conference (EuroSys '18). (Cari judul persis di Google Scholar / ACM / arXiv `1801.10228`).
   - Fokus baca: *Permissioned Consortium Network*, arsitektur **Execute-Order-Validate** (berbeda dari *Order-Execute* di Ethereum), *Membership Service Provider (MSP)*, *Chaincode* (Go/Java/Node.js, tanpa gas), *Channels* (privasi antar organisasi), dan *Pluggable Consensus* (Raft/BFT).
3. **Aspek Wajib yang Dibandingkan di Tabel:** Sifat jaringan (Public vs Permissioned), Identitas peserta (Pseudonim vs MSP/CA), Konsensus (PoW/PoS vs Pluggable Raft/BFT), Smart Contract (Solidity/EVM vs Chaincode), Biaya/Kriptokurensi (ETH + Gas vs Tanpa koin/tanpa gas), Privasi data (Terbuka publik vs *Channels/Private Data*), dan *Throughput/Finality* (Probabilistik vs Deterministik cepat) — lalu kaitkan mengapa **untuk Program MBG di instansi pemerintah, pola konsorsium seperti Hyperledger Fabric lebih relevan secara konsep bisnis**, sementara prototipe perkuliahan kita menggabungkan lapisan otoritas konsorsium dengan PoW agar seluruh konsep inti blockchain dapat diuji dari nol.

---

## 2.3 Contoh Format Sitasi APA Edisi ke-7 (Siap Pakai & Verifikasi DOI)

Pastikan setiap referensi yang kamu tulis di Daftar Pustaka **benar-benar kamu buka/baca bagian relevannya** dan **dikutip di dalam isi paragraf** (misal: `Menurut Marchesi et al. (2022), ...` atau `... (Nakamoto, 2008).`):

- **Whitepaper:**
  > Nakamoto, S. (2008). *Bitcoin: A peer-to-peer electronic cash system*. https://bitcoin.org/bitcoin.pdf
  >
  > Buterin, V. (2014). *Ethereum: A next-generation smart contract and decentralized application platform*. https://ethereum.org/en/whitepaper/
- **Standar Teknis (NIST):**
  > National Institute of Standards and Technology. (2015). *Secure Hash Standard (SHS)* (FIPS PUB 180-4). U.S. Department of Commerce. https://doi.org/10.6028/NIST.FIPS.180-4
- **Artikel Jurnal Internasional:**
  > Casino, F., Dasaklis, T. K., & Patsakis, C. (2019). A systematic literature review of blockchain-based applications: Current status, classification and open issues. *Telematics and Informatics*, 36, 55–81. https://doi.org/10.1016/j.tele.2018.11.006
  >
  > Kamilaris, A., Fonts, A., & Prenafeta-Boldú, F. X. (2019). The rise of blockchain technology in agriculture and food supply chains. *Trends in Food Science & Technology*, 91, 640–652. https://doi.org/10.1016/j.tifs.2019.07.034
  >
  > Li, X., Jiang, P., Chen, T., Luo, X., & Wen, Q. (2020). A survey on the security of blockchain systems. *Future Generation Computer Systems*, 107, 841–853. https://doi.org/10.1016/j.future.2017.08.020
  >
  > Xiao, Y., Zhang, N., Lou, W., & Hou, Y. T. (2020). A survey of distributed consensus protocols for blockchain networks. *IEEE Communications Surveys & Tutorials*, 22(2), 1432–1465. https://doi.org/10.1109/COMST.2020.2969706
- **Prosiding Konferensi:**
  > Androulaki, E., Barger, A., Bortnikov, V., Cachin, C., Christidis, K., De Caro, A., ... & Yellick, J. (2018). Hyperledger Fabric: A distributed operating system for permissioned blockchains. In *Proceedings of the Thirteenth EuroSys Conference* (pp. 1–15). ACM. https://doi.org/10.1145/3190508.3190538
- **Catatan untuk Marchesi et al. (2022):** Buka Google Scholar dengan kata kunci `"Marchesi" "2022" blockchain` lalu pilih versi jurnal/publikasi persis yang dirujuk dosen pada modul CM1 (misal *Agile Block Chain DApp Engineering* / *Design Process for Decentralized Applications* di IEEE/Springer 2022) dan salin rincian volume, halaman, serta DOI-nya langsung dari halaman penerbit agar 100% akurat.

---

## 2.4 Daftar Diagram Orisinal yang Harus Dibuat Kelompok

Gunakan **draw.io (`app.diagrams.net`)** atau **Excalidraw (`excalidraw.com`)** agar seluruh diagram 100% orisinal (bukan ambil gambar dari internet):

1. **Untuk CM1:** Diagram Arsitektur Blockchain Konsorsium MBG (Aktor `SUPPLIER`/`SPPG` -> Wallet ECDSA -> 3 Node `NODE-BGN`, `NODE-AUDITOR`, `NODE-DAERAH` -> Off-chain Storage `doc_hash` + On-chain Ledger).
2. **Untuk CM2:**
   - Diagram Alur Hashing SHA-256 & Avalanche Effect (JSON kanonik -> SHA-256 -> beda 1 karakter -> >50% bit berubah).
   - Diagram Mekanisme Konsensus Authority-Gated PoW + Fork & Longest-Chain Rule.
3. **Untuk CM3:** Diagram Alur Kerja End-to-End 11 Checkpoint (Wallet -> Sign -> Verify -> Pool -> Block Candidate -> PoW -> Append -> Broadcast -> Validate / Reject Non-PoW).
4. **Untuk Final Project (CP3):**
   - Diagram Arsitektur 4 Layer (Web Flask -> SQLite State Index -> Smart Contract Mock-Up -> Jaringan 3 Node Blockchain).
   - Diagram Sequence / Flowchart Operasi CRUD (`Create`, `Read`, `Update`, `Soft Delete`) sampai masuk blok, broadcast antar-node, dan *Replay* SQLite.

---

## 2.5 Checklist Kualitas Sebelum Export PDF & Upload LMS
- [ ] Jumlah halaman tidak melebihi batas (CM1: maks 10 hlm, CM2: maks 10 hlm, CM3: maks 12 hlm, Final Project Bagian B: maks 15 hlm di luar lampiran).
- [ ] Setiap gambar/screenshot terbaca jelas (tidak buram, diberi nomor gambar & penjelasan 2–3 kalimat di bawahnya).
- [ ] Semua kutipan di teks ada di Daftar Pustaka (APA Style) dan sebaliknya.
- [ ] Deklarasi penggunaan AI sudah tercantum rapi (diambil & disesuaikan dari `AI_USAGE_LOG.md`).
- [ ] Khusus Final Project: PDF berisi **Bagian A (Praktikum 3)** + **Bagian B (Final Project)** dalam **1 file**, dan kolom *online text* LMS sudah diisi **nama lengkap + stambuk seluruh anggota + link repositori Git**.
