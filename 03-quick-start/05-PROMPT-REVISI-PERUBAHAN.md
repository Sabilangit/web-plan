# Prompt Revisi / Perubahan di Tengah Jalan (Change Request)

Gunakan prompt ini ketika kamu ingin **menambah, mengubah, atau menghapus** fitur, halaman, desain, atau arsitektur pada proyek yang dokumennya sebagian atau seluruhnya sudah berstatus `DISETUJUI`.

---

```markdown
Saya ingin melakukan perubahan rencana pada proyek aktif (`projects/<nama-proyek>/`).

Perubahan yang saya inginkan:
> [Jelaskan perubahan dengan bahasa sehari-hari di sini]

Sebelum mengubah dokumen apa pun:
1. Analisis dampak perubahan ini terhadap seluruh dokumen terkait (`01`–`17`) — termasuk fitur, user flow, halaman, desain, database, API, keamanan, roadmap, dan acceptance criteria.
2. Jelaskan dengan bahasa sederhana:
   - Apa saja dokumen yang harus diperbarui.
   - Apakah perubahan ini mengubah tier proyek, menambah risiko, atau memperpanjang estimasi pengerjaan.
   - Apakah ada alternatif yang lebih sederhana untuk MVP.
3. Minta persetujuan eksplisit dari saya terlebih dahulu.

Setelah saya menyetujui perubahan tersebut:
- Perbarui semua dokumen terdampak secara konsisten.
- Catat keputusan barunya di `15-decision-log.md` dan riwayat revisinya di `16-change-log.md` (naikkan nomor versi, misal `1.0` -> `1.1`).
- Sinkronkan ulang `17-coding-handoff.md` dan `progress/PROGRESS.md`.

Jangan menulis kode aplikasi di repository ini.
```
