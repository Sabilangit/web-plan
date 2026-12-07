/**
 * Read-only Gallery Loader for the 3 existing examples in ./examples/.
 * Never duplicates example content in JS and never mutates ./examples/.
 */
(function (global) {
  "use strict";

  const EXAMPLES_BASE = "./examples";

  const EXAMPLES_CATALOG = [
    {
      slug: "kopi-senja",
      name: "Kedai Kopi Senja",
      tier: "Lite",
      category: "Landing Page & Profil Usaha",
      docCount: "8 dokumen inti",
      tagline: "Landing page mobile-first untuk kedai kopi lokal dengan menu ber-tab, peta lokasi, dan tombol pesan langsung via WhatsApp.",
      highlights: [
        "Tanpa backend & database (nol biaya hosting)",
        "Konsep Warm Editorial Roastery (#FAF6F0 & #9A3412)",
        "Scope Lock tegas: tanpa keranjang belanja / login member",
      ],
      palette: ["#FAF6F0", "#FFFFFF", "#231815", "#9A3412"],
      files: [
        { path: "README.md", label: "Ringkasan Proyek" },
        { path: "01-project-brief.md", label: "01 — Project Brief" },
        { path: "03-user-personas.md", label: "03 — User Personas" },
        { path: "06-visual-direction.md", label: "06 — Visual Direction" },
        { path: "07-page-specification.md", label: "07 — Page Specification" },
        { path: "08-design-system.md", label: "08 — Design System" },
        { path: "14-acceptance-criteria.md", label: "14 — Acceptance Criteria" },
        { path: "15-decision-log.md", label: "15 — Decision Log" },
        { path: "17-coding-handoff.md", label: "17 — Coding Handoff" },
      ],
      starterPreset: {
        projectName: "Kedai Kopi Lokal",
        quizLogin: "tidak",
        quizData: "tidak",
        quizComplex: "tidak",
        fastMode: true,
        idea: "Landing page mobile-first untuk usaha kuliner/kedai lokal yang menampilkan daftar menu & harga, lokasi peta, jam buka, dan tombol pesan langsung lewat WhatsApp.",
        goals: ["Menjual produk / jasa", "Menampilkan info & profil usaha"],
        audience: "Pelanggan sekitar yang datang dari Instagram & Google Maps, mayoritas lewat HP",
        deviceFocus: "HP (mobile-first)",
        primaryCta: "Klik tombol Pesan via WhatsApp dengan teks otomatis",
        mustFeatures: "Hero dengan foto & jam buka, daftar menu ber-tab kategori, cerita singkat usaha, lokasi Google Maps, dan tombol WhatsApp",
        notNow: "Keranjang belanja, pembayaran online, login member, admin dashboard",
        pages: ["Beranda / Hero", "Menu / Layanan & Harga", "Tentang Kami", "Lokasi & Kontak WA"],
        visualStyleId: "warm-artisan",
        successMetric: "Pengunjung di HP bisa melihat harga & klik tombol WhatsApp dalam kurang dari 30 detik",
      },
    },
    {
      slug: "kelaskita",
      name: "KelasKita",
      tier: "Standard",
      category: "Web App Kolaborasi & Login",
      docCount: "16 wajib + API kondisional",
      tagline: "Aplikasi web untuk mengatur tugas kelompok kuliah: pembagian tugas, status progres real-time, dan pantauan dosen.",
      highlights: [
        "Login & 3 role jelas (Ketua, Anggota, Dosen)",
        "Skema database ERD + aturan kepemilikan data",
        "Handoff terstruktur per Fase 0 hingga Fase 3",
      ],
      palette: ["#F8FAFC", "#FFFFFF", "#0F172A", "#2563EB"],
      files: [
        { path: "README.md", label: "Ringkasan Proyek" },
        { path: "01-project-brief.md", label: "01 — Project Brief" },
        { path: "02-product-requirements.md", label: "02 — Product Requirements" },
        { path: "04-user-flow.md", label: "04 — User Flow" },
        { path: "08-design-system.md", label: "08 — Design System" },
        { path: "10-database-schema.md", label: "10 — Database Schema" },
        { path: "12-security-specification.md", label: "12 — Security Specification" },
        { path: "17-coding-handoff.md", label: "17 — Coding Handoff" },
      ],
      starterPreset: {
        projectName: "KelolaTugas Tim",
        quizLogin: "ya",
        quizData: "ya",
        quizComplex: "tidak",
        fastMode: false,
        needsApiIntegration: "ya",
        idea: "Aplikasi web untuk tim/kelompok mengatur daftar tugas, membagi penanggung jawab, memperbarui progres, dan memantau tenggat dalam satu layar.",
        goals: ["Mengelola pekerjaan / tugas", "Mengelola data & administrasi"],
        audience: "Anggota tim dan penanggung jawab proyek yang memakai laptop untuk rekap dan HP untuk update cepat",
        deviceFocus: "HP & Laptop seimbang",
        primaryCta: "Masuk workspace dan buat atau perbarui status tugas",
        mustFeatures: "Login akun, buat ruang kerja/proyek, tambah & bagi tugas dengan tenggat, ubah status progres, dan halaman ringkasan progres",
        notNow: "Aplikasi mobile native, integrasi kalender eksternal, pembayaran berlangganan",
        pages: ["Landing / Masuk", "Dashboard Ringkasan", "Daftar Tugas", "Detail Proyek", "Pengaturan Akun"],
        visualStyleId: "structured-saas",
        successMetric: "Ketua bisa membagi 5 tugas dan melihat progres seluruh anggota dalam 1 layar tanpa chat tercecer",
      },
    },
    {
      slug: "belilokal",
      name: "BeliLokal",
      tier: "Full",
      category: "E-Commerce & Multi-Role",
      docCount: "17 dokumen lengkap",
      tagline: "Toko online kurasi produk UMKM dengan keranjang, checkout, webhook pembayaran terverifikasi, serta panel penjual & admin.",
      highlights: [
        "17 dokumen lengkap termasuk kontrak API & webhook",
        "Matriks keamanan RBAC multi-role & idempotensi pembayaran",
        "Kriteria uji komprehensif untuk transaksi nyata",
      ],
      palette: ["#FBF9F5", "#FFFFFF", "#1C1917", "#B45309"],
      files: [
        { path: "README.md", label: "Ringkasan Proyek" },
        { path: "01-project-brief.md", label: "01 — Project Brief" },
        { path: "02-product-requirements.md", label: "02 — Product Requirements" },
        { path: "05-feature-specification.md", label: "05 — Feature Specification" },
        { path: "08-design-system.md", label: "08 — Design System" },
        { path: "10-database-schema.md", label: "10 — Database Schema" },
        { path: "11-api-specification.md", label: "11 — API Specification" },
        { path: "12-security-specification.md", label: "12 — Security Specification" },
        { path: "17-coding-handoff.md", label: "17 — Coding Handoff" },
      ],
      starterPreset: {
        projectName: "Toko Produk Lokal",
        quizLogin: "ya",
        quizData: "ya",
        quizComplex: "ya",
        fastMode: false,
        needsApiIntegration: "ya",
        idea: "Toko online produk lokal dengan katalog filter kategori, keranjang belanja, checkout pembayaran online terverifikasi, dan dashboard admin untuk mengelola pesanan.",
        goals: ["Menjual produk / jasa", "Membuat layanan online"],
        audience: "Pembeli ritel di HP serta tim admin/penjual di desktop untuk memproses pesanan",
        deviceFocus: "HP (mobile-first)",
        primaryCta: "Tambah produk ke keranjang dan selesaikan checkout",
        mustFeatures: "Katalog & detail produk, keranjang belanja, checkout dengan status pembayaran via webhook, riwayat pesanan pembeli, dan panel admin kelola produk/pesanan",
        notNow: "Live streaming jualan, chat real-time antar pengguna, aplikasi Android/iOS terpisah",
        pages: ["Beranda & Katalog", "Detail Produk", "Keranjang & Checkout", "Akun & Pesanan", "Panel Admin"],
        visualStyleId: "warm-artisan",
        successMetric: "Pembeli bisa menyelesaikan pesanan hingga status terbayar tercatat akurat tanpa duplikasi transaksi",
      },
    },
  ];

  const docCache = new Map();

  async function fetchExampleDoc(slug, relativeFile) {
    const key = `${slug}/${relativeFile}`;
    if (docCache.has(key)) {
      return docCache.get(key);
    }
    const url = `${EXAMPLES_BASE}/${slug}/${relativeFile}`;
    const res = await fetch(url, { cache: "no-cache" });
    if (!res.ok) {
      throw new Error(`Gagal memuat contoh ${key} (HTTP ${res.status})`);
    }
    const text = await res.text();
    docCache.set(key, text);
    return text;
  }

  function getExampleBySlug(slug) {
    return EXAMPLES_CATALOG.find((item) => item.slug === slug) || null;
  }

  global.WebPlanExamples = {
    EXAMPLES_BASE,
    EXAMPLES_CATALOG,
    getExampleBySlug,
    fetchExampleDoc,
  };
})(typeof window !== "undefined" ? window : globalThis);
