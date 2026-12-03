# Prompt Validasi Konsistensi Dokumen

Gunakan prompt ini setelah semua dokumen wajib untuk tier proyek kamu selesai disusun, **sebelum** membuat dokumen handoff coding.

---

```markdown
Lakukan audit dan pemeriksaan silang terhadap seluruh dokumen di folder proyek aktif (`projects/<nama-proyek>/`). Jelaskan hasilnya dengan bahasa sederhana.

Periksa hal-hal berikut:
1. **Kesesuaian tier & kelengkapan:** Apakah semua dokumen wajib untuk tier proyek sudah berstatus `DISETUJUI` dan tidak ada bagian penting yang masih berupa placeholder?
2. **Tujuan & pengguna:** Apakah masalah, target pengguna, dan ukuran keberhasilan sudah konsisten di `01` dan `03`?
3. **Fitur, alur & halaman:** Apakah setiap fitur prioritas `MUST` di `02`/`05` sudah punya alur di `04` dan halaman di `07`?
4. **Hak akses (role):** Apakah daftar role dan izinnya konsisten di `02`, `05`, `10`, dan `12`?
5. **Desain & anti-patterns:** Apakah `06`, `07`, dan `08` konsisten dengan `00-global-context/02-design-preferences.md` dan tidak melanggar `00-global-context/04-anti-patterns.md`?
6. **Teknis, data & API:** Apakah `09`, `10`, dan `11` mendukung semua fitur `MUST` tanpa over-engineering?
7. **Keamanan & privasi:** Apakah tidak ada rahasia/data sensitif nyata di dokumen, dan apakah risiko utama sudah punya mitigasi di `12`?
8. **Roadmap & pengujian:** Apakah urutan pengerjaan di `13` realistis dan setiap fitur `MUST` punya skenario uji di `14`?

Tampilkan laporan terstruktur berisi:
1. Ringkasan status dokumen (mana yang sudah beres, mana yang dilewati).
2. Temuan kontradiksi atau informasi yang hilang.
3. Daftar asumsi yang masih belum dikonfirmasi pengguna.
4. Risiko utama proyek.
5. Daftar blocker yang harus diselesaikan sebelum menyusun `17-coding-handoff.md`.
6. Maksimal 3 pertanyaan paling krusial untuk menyelesaikan blocker (jika ada).

Jangan menulis kode dan jangan mengubah keputusan yang sudah berstatus `DISETUJUI` tanpa izin saya.
```
