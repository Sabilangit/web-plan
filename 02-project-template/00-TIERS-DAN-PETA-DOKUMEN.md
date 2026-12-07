# Peta Dokumen & 3 Tier Proyek

Tidak semua website membutuhkan 17 dokumen penuh. Pilih **Tier Proyek** yang paling sesuai di awal wawancara agar perencanaan tetap cepat, relevan, dan tidak *over-engineering*.

## Rekomendasi Tier Otomatis (3–4 Pertanyaan Sederhana)

Jawab 4 pertanyaan ini di awal untuk langsung menemukan tier yang pas:
1. Apakah pengunjung perlu **login / akun**? *(Tidak → cenderung `Lite`; Ya → `Standard`/`Full`)*
2. Apakah website perlu **menyimpan & mengolah data secara dinamis**? *(Tidak → cenderung `Lite`; Ya → `Standard`/`Full`)*
3. Apakah ada **pembayaran online, multi-role kompleks, atau integrasi API eksternal penting**? *(Ya → `Full`; Tidak → `Standard` jika #1/#2 Ya)*
4. *(Jika #1–#3 Tidak)* Apakah ini **landing page / profil usaha / portofolio** yang ingin direncanakan cepat? *(Ya → pilih **`Lite` + Mode Cepat (maks. 10 pertanyaan)**)*

## Pilih Tier Proyek

| Tier | Cocok untuk | Jumlah Dokumen Wajib |
|---|---|---|
| **Lite** | Landing page, company profile, portofolio, microsite statis *(tersedia Mode Cepat ≤10 pertanyaan)* | 8 dokumen |
| **Standard** | Web app dengan login & database, dashboard, portal internal, aplikasi CRUD | 16 dokumen (`11` kondisional — deklarasikan di `15-decision-log.md`) |
| **Full** | SaaS berlangganan, e-commerce, marketplace, multi-role & integrasi kompleks | 17 dokumen lengkap |

## Matriks Dokumen per Tier

| No | File | Fase | Lite | Standard | Full |
|---|---|---|---|---|---|
| 01 | `01-project-brief.md` | Discovery | Wajib | Wajib | Wajib |
| 02 | `02-product-requirements.md` | Produk | Opsional | Wajib | Wajib |
| 03 | `03-user-personas.md` | Discovery | Wajib | Wajib | Wajib |
| 04 | `04-user-flow.md` | Produk | Opsional | Wajib | Wajib |
| 05 | `05-feature-specification.md` | Produk | Opsional | Wajib | Wajib |
| 06 | `06-visual-direction.md` | Desain | Wajib | Wajib | Wajib |
| 07 | `07-page-specification.md` | Desain | Wajib | Wajib | Wajib |
| 08 | `08-design-system.md` | Desain | Wajib | Wajib | Wajib |
| 09 | `09-technical-architecture.md` | Teknis | Opsional | Wajib | Wajib |
| 10 | `10-database-schema.md` | Teknis | Lewati | Wajib | Wajib |
| 11 | `11-api-specification.md` | Teknis | Lewati | Kondisional | Wajib |
| 12 | `12-security-specification.md` | Teknis | Lewati | Wajib | Wajib |
| 13 | `13-project-roadmap.md` | Eksekusi | Opsional | Wajib | Wajib |
| 14 | `14-acceptance-criteria.md` | Kualitas | Wajib | Wajib | Wajib |
| 15 | `15-decision-log.md` | Tata Kelola | Wajib | Wajib | Wajib |
| 16 | `16-change-log.md` | Tata Kelola | Opsional | Wajib | Wajib |
| 17 | `17-coding-handoff.md` | Handoff Final | Wajib | Wajib | Wajib |

> **Catatan untuk AI:** Untuk dokumen yang tidak dipakai pada tier terpilih, ubah statusnya menjadi `DILEWATI (TIDAK RELEVAN)` di `progress/PROGRESS.md` beserta alasan singkatnya.
