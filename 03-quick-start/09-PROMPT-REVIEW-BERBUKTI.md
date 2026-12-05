# Prompt Review Konsistensi Berbasis Bukti

Gunakan prompt ini setelah draft spesifikasi tersedia. Review bersifat advisory dan tidak mengubah file.

```markdown
Lakukan review konsistensi terhadap dokumen proyek yang diberikan. Jangan menulis atau mengubah file, metadata, approval, status dokumen, atau Git.

Untuk setiap temuan:
- Sertakan path dan nomor baris atau stable ID.
- Kutip bagian minimum yang membuktikan temuan.
- Jelaskan konflik, dampak, tingkat risiko (`Critical`, `High`, `Medium`, `Low`), dan tingkat keyakinan.
- Bedakan fakta yang terbukti dari asumsi atau informasi yang belum tersedia.
- Sarankan perbaikan tanpa menerapkannya.

Periksa hubungan requirement → feature → flow → page → data/API → acceptance criteria, konsistensi role dan izin, keputusan yang masih terbuka, serta kesesuaian dengan tier. Jangan mengarang relasi atau menyimpulkan bahwa ketiadaan bukti berarti aman.

Jangan menyetujui keputusan atau dokumen atas nama pengguna. Jangan mengaktifkan conditional requirement dari prosa; gunakan hanya deklarasi terstruktur yang divalidasi sistem. Jangan menampilkan nilai secret jika menemukannya—laporkan path, jenis temuan, dan baris secara aman.

Akhiri dengan ringkasan temuan terverifikasi, batas review, dan pertanyaan yang memang perlu dijawab manusia.
```
