# Panduan CLI Web Plan

CLI memvalidasi dan memeriksa folder proyek. `validate`, `status`, `changes`, `privacy`, `traceability`, dan `impact` bersifat **read-only**. `approve`, `acknowledge`, dan `approve-conditional` dapat menulis hanya setelah konfirmasi eksplisit.

## Perintah

Dari root repository:

```powershell
python -B scripts\web-plan.py validate projects\nama-proyek
python -B scripts\web-plan.py status projects\nama-proyek
python -B scripts\web-plan.py changes projects\nama-proyek --format json
python -B scripts\web-plan.py privacy projects\nama-proyek
python -B scripts\web-plan.py traceability projects\nama-proyek --format json
python -B scripts\web-plan.py impact projects\nama-proyek REQ-01
python -B scripts\web-plan.py approve projects\nama-proyek
python -B scripts\web-plan.py acknowledge projects\nama-proyek PRIV-REMOTE-UNKNOWN
python -B scripts\web-plan.py approve-conditional projects\nama-proyek DEC-012
python -B scripts\web-plan.py migrate projects\nama-proyek
```

`migrate` selalu menampilkan preview terlebih dahulu. Tambahkan `--apply` untuk meminta frasa konfirmasi yang terikat pada preview. Migrasi yang tersedia saat ini hanya mengubah metadata v1 menjadi v2; migrasi dokumen proyek lain belum didukung.

`validate` mendukung opsi:

```text
--stage draft|handoff       Default: handoff
--format text|json          Default: text
--tier Lite|Standard|Full   Override tier untuk proyek legacy tanpa metadata
--privacy-mode MODE         Override mode privasi untuk satu kali pemeriksaan
```

Exit code:

- `0`: tidak ada blocker. Warning mungkin tetap ada, misalnya Git tidak tersedia.
- `1`: ada finding berstatus `ERROR` pada pemeriksaan proyek.
- `2`: metadata, schema, versi, atau argumen konfigurasi tidak dapat dipakai.
- `3`: kegagalan operasional validator yang dilaporkan eksplisit.

`status`, `changes`, `privacy`, `traceability`, dan `impact` menerima `--format text|json`. `status` menampilkan readiness gabungan dan status approval; `changes` hanya membandingkan manifest yang disetujui.

`approve` hanya berlaku pada metadata schema v2. CLI menampilkan fingerprint dan jumlah file, lalu meminta pengguna mengetik fingerprint yang sama. Bila input tidak cocok atau project berubah setelah preview, approval dibatalkan tanpa menulis approval baru. `approved_by` adalah label opsional, bukan bukti identitas. Proyek schema v1/legacy memerlukan migration eksplisit.

`approve-conditional` meminta fingerprint dan frasa persetujuan yang memuat Decision ID. Perintah ini mengubah hanya baris deklarasi yang dipilih di `15-decision-log.md`; perubahan tersebut membuat approval proyek lama stale. Setelah itu, jalankan `approve` lagi untuk mengikat approval pada fingerprint baru.

`acknowledge` hanya menerima finding privasi yang didukung dan hanya jika approval proyek `CURRENT`. Perintah ini meminta fingerprint serta frasa konfirmasi, lalu menyimpan acknowledgment di metadata approval. Acknowledgment berarti pengguna menerima finding, bukan bahwa evidence menjadi terverifikasi. Perubahan file proyek membuat approval stale dan acknowledgment tidak lagi berlaku.

`privacy` hanya membaca bukti lokal. Ia dapat melaporkan file tracked, tetapi tidak mengubah Git index, `.gitignore`, remote, atau file proyek. Visibilitas remote selalu `UNKNOWN` tanpa bukti yang memadai.

## Metadata v1 dan v2

Schema v1 tetap didukung untuk validasi proyek Phase 1. Schema v2 dipisah di `schemas/web-plan-metadata-v2.schema.json`. `schema_version` adalah versi struktur metadata; `framework_version` adalah versi framework yang bersumber dari root `VERSION`.

Contoh metadata v2 tanpa approval:

```json
{
  "schema_version": 2,
  "framework_version": "0.1.0-dev.1",
  "tier": "Standard",
  "privacy": {
    "mode": "local-only"
  },
  "extensions": {}
}
```

Field root yang tidak dikenal ditolak. Ekstensi kustom hanya boleh berada di dalam `extensions`. Schema v1 tidak dimigrasi otomatis. Metadata malformed atau schema lebih baru yang belum didukung menghasilkan error.

## Fingerprint dan approval

Fingerprint SHA-256 mencakup file reguler di root proyek, termasuk custom files dan `.web-plan.json` tanpa objek `approval`. Text UTF-8 dinormalisasi ke LF; binary di-hash sebagai bytes. Path canonical memakai separator `/`, Unicode NFC, dan urutan deterministik. Approval menyimpan manifest per-file agar file yang berubah dapat dilaporkan. Setiap perubahan pada file scoped membuat approval lama `STALE`.

Policy inventory versi 1 mengecualikan `.git`, folder root `__pycache__`, `.pytest_cache`, `.mypy_cache`, `.ruff_cache`, `.venv`, `venv`, `node_modules`, serta `.web-plan/cache`, `.web-plan/reports`, `.web-plan/tmp`, dan `.web-plan/backups`. File tidak dikecualikan hanya karena ekstensi. Symlink, junction, reparse point, path collision yang tidak portabel, file unreadable, atau perubahan file selama hashing menghentikan fingerprint; file tidak dilewati diam-diam.

Status approval yang ditampilkan:

- `MISSING`: belum ada approval.
- `CURRENT`: fingerprint dan manifest sama dengan kondisi proyek sekarang.
- `STALE`: terdapat file added, deleted, atau modified.
- `INVALID`: metadata approval rusak atau tidak konsisten.
- `LEGACY_UNVERIFIABLE`: schema v1 atau metadata legacy tidak punya manifest per-file yang dapat diverifikasi.

Fingerprint bukan identitas pengguna, autentikasi, atau tanda tangan digital.

## Conditional API untuk Standard

Pada metadata v2, deklarasi conditional canonical berada di tabel `Conditional Requirements` pada `15-decision-log.md`. API Specification Standard hanya menjadi Required bila baris yang valid menyatakan `triggered`; `not-triggered` juga harus dinyatakan eksplisit. Evidence dan reason wajib, dan status deklarasi harus disetujui pengguna. Validator tidak menyimpulkan trigger dari prosa.

Metadata schema v1 dapat memiliki deklarasi JSON legacy:

```json
{
  "extensions": {
    "web_plan": {
      "conditional_requirements": [
        {
          "document": "11-api-specification.md",
          "trigger": "external_api_or_integration",
          "evidence": "DEC-001",
          "reason": "Integrasi penyedia pembayaran telah disetujui.",
          "owner_approved": true
        }
      ]
    }
  }
}
```

Deklarasi harus mencantumkan dokumen, trigger yang dikenali, evidence, alasan, dan `owner_approved: true`. Field ini adalah pernyataan terstruktur, bukan approval workflow atau bukti identitas. Hanya pemilik proyek yang boleh menyatakan approval; AI tidak boleh mengaktifkannya berdasarkan interpretasi teks.

Jika Markdown dan deklarasi legacy berbeda, hasilnya BLOCKED; validator tidak memilih salah satunya. Jika hanya ada deklarasi legacy, API diperlakukan sebagai terpicu untuk mencegah kewajiban hilang, tetapi readiness tetap memerlukan deklarasi Markdown yang disetujui. Tanpa deklarasi apa pun, state conditional adalah NEEDS REVIEW, bukan `not-triggered`.

## Migrasi metadata eksplisit

`migrate <project>` hanya membuat preview dan tidak menulis file. `migrate <project> --apply` meminta pengguna mengetik frasa `MIGRATE <fingerprint>` yang tampil pada preview. Migrasi hanya mendukung schema v1 ke v2; metadata malformed, schema yang tidak didukung, atau konflik extension menghentikan proses.

Jika metadata v1 memiliki `approval.fingerprint`, nilainya dipindahkan ke `extensions.web_plan.legacy_approval_v1` sebagai arsip nonaktif. Itu bukan approval v2 dan tidak membuat proyek siap; approval perlu dibuat ulang secara eksplisit setelah pengguna meninjau proyek. Sebelum menulis, migrasi menyimpan salinan persis `.web-plan.json` di `.web-plan/backups/migrations/`, memeriksa ulang fingerprint dan isi metadata, lalu mengganti metadata secara atomik. Kegagalan verifikasi memulihkan backup jika metadata belum diubah pihak lain. Backup berada dalam area yang dikecualikan dari fingerprint.

Migrasi tidak mengubah dokumen, tier, privacy mode, Git, atau framework version, dan tidak berjalan otomatis.

## Tier requirement

| Tier | Required | Optional | Conditional | N/A |
|---|---:|---:|---:|---:|
| Lite | 8 | 6 | 0 | 3 |
| Standard | 16 | 0 | 1 | 0 |
| Full | 17 | 0 | 0 | 0 |

Optional yang tidak ada tidak menjadi blocker. Dokumen N/A tidak diwajibkan dan, jika tetap ada, sebaiknya berstatus `DILEWATI (TIDAK RELEVAN)`.

## Traceability dan change impact

Stable ID dideklarasikan di dokumen sumber dengan format `REQ-n`, `FEAT-n`, `FLOW-n`, `PAGE-n`, `DATA-n`, `API-n`, dan `AC-n`. ID lama dipertahankan; validator tidak membuat atau mengganti nomor.

Hubungan eksplisit disimpan di `.web-plan/traceability.json` dengan schema [web-plan-traceability.schema.json](../schemas/web-plan-traceability.schema.json). Setiap edge memiliki `from`, `to`, `relation`, dan `reason`. Relation yang didukung:

```json
{
  "schema_version": 1,
  "edges": [
    {
      "from": "REQ-01",
      "to": "FEAT-01",
      "relation": "implemented_by",
      "reason": "Fitur ini memenuhi kebutuhan masuk akun."
    }
  ]
}
```

| Relation | Dari → Ke |
|---|---|
| `implemented_by` | REQ → FEAT |
| `realized_in` | FEAT → FLOW |
| `navigates_to` | FLOW → PAGE |
| `appears_on` | FEAT → PAGE |
| `uses_data` | FEAT → DATA |
| `exposed_by` | DATA → API |
| `verified_by` | REQ → AC |

`traceability` membaca deklarasi ID dan memeriksa graph, termasuk duplikasi, referensi yang tidak dikenal, relation yang tidak cocok, serta ID tanpa edge. `impact <ID>` menelusuri edge ke hilir dan menyertakan alasan tiap hubungan. Hasilnya hanya laporan; perintah tidak mengubah dokumen atau menomori ulang ID. Graph yang hilang ketika dokumen memuat ID perlu ditinjau. ID tanpa hubungan atau hubungan tidak valid mencegah readiness menjadi `READY`.

## Readiness, legacy, privasi, dan batas pemeriksaan

Readiness menghasilkan `BLOCKED`, `NEEDS REVIEW`, atau `READY`. Error validasi, metadata invalid, secret berkeyakinan tinggi, atau fingerprint yang tidak dapat diverifikasi menjadi blocker. Finding yang memerlukan penilaian manusia menjadi review; finding informasional tidak menahan kesiapan. AI tidak menyetujui dokumen atau mengganti status dokumen atas nama pengguna.

- Metadata yang tidak ada diperlakukan sebagai proyek legacy; validator tidak membuat metadata atau menjalankan migrasi. Gunakan `--tier` untuk memeriksa kelengkapan dokumennya.
- Metadata malformed bukan legacy dan menghasilkan error.
- Bila Git tidak tersedia atau folder bukan repository Git, tracked state ditandai sebagai tidak dapat diverifikasi.
- File tracked pada mode `local-only` menghasilkan warning privasi yang jelas. Validator tidak mengubah Git index maupun ignore.
- Secret high-confidence menjadi blocker pada handoff. Header kunci privat tanpa material kunci dan AWS access-key ID saja hanya menjadi warning indikator; nilai credential tidak ditampilkan dalam laporan.
- Binary dan file teks lebih besar dari 2 MiB dilewati oleh secret scanner; file teks yang tidak dapat dibaca dilaporkan sebagai keterbatasan.
- Placeholder detection deterministik dan terbatas pada pola template yang dikenal. Temuan semantik contoh yang telah diketahui dicatat sebagai deferred di regression fixture, bukan diklaim terdeteksi validator. AI semantic review tetap di luar kemampuan validator.
- Tanpa deklarasi conditional Standard yang valid dan disetujui, readiness tetap memerlukan review; prosa tidak pernah menjadi trigger.
- Jika graph traceability belum dibuat atau masih memiliki orphan ID, `status` menunjukkan finding review terkait.
- Pemeriksaan canonicalization lintas Linux dan Windows harus dijalankan pada kedua platform. Hasil pengujian platform yang belum dijalankan tidak boleh dianggap lulus.
