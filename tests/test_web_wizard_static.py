import io
import json
import re
import shutil
import subprocess
import unittest
import zipfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class StaticWebWizardTests(unittest.TestCase):
    def test_index_and_wizard_assets_exist(self):
        expected_files = [
            ".nojekyll",
            ".github/workflows/ci.yml",
            ".github/workflows/pages.yml",
            "index.html",
            "mulai.html",
            "wizard/styles.css",
            "wizard/zip-builder.js",
            "wizard/privacy-guard.js",
            "wizard/glossary.js",
            "wizard/template-engine.js",
            "wizard/visual-styles.js",
            "wizard/completeness-score.js",
            "wizard/examples-gallery.js",
            "wizard/app.js",
        ]
        for rel in expected_files:
            with self.subTest(file=rel):
                self.assertTrue((ROOT / rel).is_file(), f"Missing {rel}")

        index_html = (ROOT / "index.html").read_text(encoding="utf-8")
        for asset in [
            "./wizard/styles.css",
            "./wizard/zip-builder.js",
            "./wizard/privacy-guard.js",
            "./wizard/glossary.js",
            "./wizard/visual-styles.js",
            "./wizard/completeness-score.js",
            "./wizard/template-engine.js",
            "./wizard/examples-gallery.js",
            "./wizard/app.js",
        ]:
            self.assertIn(asset, index_html)

    def test_template_engine_references_only_existing_templates_without_duplicating_prose(self):
        engine_js = (ROOT / "wizard" / "template-engine.js").read_text(encoding="utf-8")
        referenced = re.findall(r'file:\s*"([^"]+\.md)"', engine_js)
        self.assertEqual(len(referenced), 17)
        for filename in referenced:
            with self.subTest(template=filename):
                self.assertTrue((ROOT / "02-project-template" / filename).is_file())

        # Ensure extra template files exist too
        for extra in ["progress/PROGRESS.md", "00-TIERS-DAN-PETA-DOKUMEN.md"]:
            self.assertIn(extra, engine_js)
            self.assertTrue((ROOT / "02-project-template" / extra).is_file())

        # Single source of truth guard: raw template sections must NOT be duplicated in JS
        self.assertNotIn("## 1. Ringkasan Proyek", engine_js)
        self.assertNotIn("### 1. Color Tokens", engine_js)
        self.assertNotIn("### 1. Eksplorasi Konsep Visual", engine_js)

    def test_examples_gallery_references_only_existing_example_files(self):
        gallery_js = (ROOT / "wizard" / "examples-gallery.js").read_text(encoding="utf-8")
        slugs = re.findall(r'slug:\s*"([^"]+)"', gallery_js)
        self.assertEqual(slugs, ["kopi-senja", "kelaskita", "belilokal"])

        # Extract file paths per example block
        blocks = gallery_js.split('slug: "')[1:]
        for block in blocks:
            slug = block.split('"', 1)[0]
            files = re.findall(r'path:\s*"([^"]+\.md)"', block)
            self.assertGreaterEqual(len(files), 7)
            for rel_file in files:
                with self.subTest(example=slug, file=rel_file):
                    self.assertTrue((ROOT / "examples" / slug / rel_file).is_file())

    def test_zip_builder_and_scoring_engine_via_node(self):
        node_bin = shutil.which("node")
        if not node_bin:
            self.skipTest("Node.js not available to execute JS unit check")

        script = r"""
const fs = require('fs');
const vm = require('vm');
const path = require('path');

const ctx = { console, TextEncoder, Uint8Array, Uint32Array, DataView, Date, Blob: class {} };
ctx.window = ctx;
ctx.globalThis = ctx;

for (const rel of ['wizard/zip-builder.js', 'wizard/completeness-score.js', 'wizard/visual-styles.js']) {
  const code = fs.readFileSync(path.join(process.cwd(), rel), 'utf8');
  vm.runInNewContext(code, ctx, { filename: rel });
}

const bytes = ctx.WebPlanZip.buildZipBytes([
  { path: 'demo/01-project-brief.md', content: '# Brief\nHalo dunia — kopi senja\n' },
  { path: 'demo/progress/PROGRESS.md', content: '# Progress\n' },
]);

const lowScore = ctx.WebPlanScoring.evaluatePlan({
  quizLogin: '', quizData: '', quizComplex: '', tier: 'Lite'
});
const highScore = ctx.WebPlanScoring.evaluatePlan({
  quizLogin: 'tidak',
  quizData: 'tidak',
  quizComplex: 'tidak',
  tier: 'Lite',
  projectName: 'Cuci Sepatu Bersih',
  idea: 'Landing page jasa cuci sepatu lokal dengan daftar harga dan tombol WA.',
  goals: ['Menjual produk / jasa'],
  audience: 'Mahasiswa dan pekerja sekitar kampus lewat HP',
  deviceFocus: 'HP (mobile-first)',
  primaryCta: 'Klik tombol Pesan via WhatsApp',
  mustFeatures: 'Hero, daftar layanan & harga, lokasi peta, tombol WA',
  notNow: 'Belum perlu login dan keranjang belanja',
  pages: ['Beranda / Hero', 'Menu / Layanan & Harga'],
  visualStyleId: 'warm-artisan',
  visualAvoid: 'Hindari gradient neon',
  successMetric: 'Pengunjung di HP bisa lihat harga dan klik WA dalam 30 detik',
});

process.stdout.write(JSON.stringify({
  zipBase64: Buffer.from(bytes).toString('base64'),
  lowTotal: lowScore.total,
  lowSuggestions: lowScore.suggestions.length,
  highTotal: highScore.total,
  highLevel: highScore.level,
  styleCount: ctx.WebPlanStyles.VISUAL_STYLES.length,
}));
"""
        proc = subprocess.run(
            [node_bin, "-e", script],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        payload = json.loads(proc.stdout)

        # Verify ZIP bytes are a 100% valid PKZIP archive readable by Python zipfile
        import base64

        zip_bytes = base64.b64decode(payload["zipBase64"])
        with zipfile.ZipFile(io.BytesIO(zip_bytes), "r") as zf:
            self.assertIsNone(zf.testzip())
            self.assertEqual(
                sorted(zf.namelist()),
                ["demo/01-project-brief.md", "demo/progress/PROGRESS.md"],
            )
            self.assertIn("Halo dunia — kopi senja", zf.read("demo/01-project-brief.md").decode("utf-8"))

        # Verify scoring range & progression
        self.assertLess(payload["lowTotal"], 30)
        self.assertGreater(payload["lowSuggestions"], 0)
        self.assertEqual(payload["highTotal"], 100)
        self.assertEqual(payload["highLevel"], "Sangat Matang")
        self.assertGreaterEqual(payload["styleCount"], 5)

    def test_privacy_guard_glossary_and_wireframe_via_node(self):
        node_bin = shutil.which("node")
        if not node_bin:
            self.skipTest("Node.js not available to execute JS unit check")

        script = r"""
const fs = require('fs');
const vm = require('vm');
const path = require('path');

const ctx = { console };
ctx.window = ctx;
ctx.globalThis = ctx;

for (const rel of ['wizard/privacy-guard.js', 'wizard/glossary.js', 'wizard/visual-styles.js']) {
  const code = fs.readFileSync(path.join(process.cwd(), rel), 'utf8');
  vm.runInNewContext(code, ctx, { filename: rel });
}

// Synthetic test fixtures (clearly fake patterns, never real credentials)
const syntheticKey = 'sk-' + 'testFakeKey1234567890abcd';
const riskyState = {
  projectName: 'Toko Contoh',
  idea: 'Hubungi 081234567890 atau budi@toko-nyata.com dengan key ' + syntheticKey,
  mustFeatures: 'Login admin password=rahasiaSuper123',
};
const scanBefore = ctx.WebPlanPrivacy.scanState(riskyState);
const redacted = ctx.WebPlanPrivacy.redactState(riskyState);
const scanAfter = ctx.WebPlanPrivacy.scanState(redacted);

// Parse real glossary markdown file directly
const glossaryMd = fs.readFileSync(path.join(process.cwd(), '03-quick-start/06-GLOSARIUM-SINGKAT.md'), 'utf8');
const entries = ctx.WebPlanGlossary.parseGlossaryMarkdown(glossaryMd);
const mvpHits = ctx.WebPlanGlossary.filterEntries(entries, 'MVP');

// Verify wireframe section rendering
const wfHtml = ctx.WebPlanStyles.renderMiniPreviewHtml(
  ctx.WebPlanStyles.VISUAL_STYLES[0],
  'Kedai Uji',
  ['Hero Utama', 'Daftar Menu', 'Kontak WA']
);

process.stdout.write(JSON.stringify({
  beforeCount: scanBefore.count,
  beforeHighRisk: scanBefore.hasHighRisk,
  afterCount: scanAfter.count,
  redactedIdea: redacted.idea,
  glossaryCount: entries.length,
  mvpFound: mvpHits.length > 0,
  wireframeHasOrderedBlocks: wfHtml.includes('mini-wireframe-stack') && wfHtml.includes('Daftar Menu') && wfHtml.includes('Kontak WA'),
}));
"""
        proc = subprocess.run(
            [node_bin, "-e", script],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        payload = json.loads(proc.stdout)

        self.assertGreaterEqual(payload["beforeCount"], 4)
        self.assertTrue(payload["beforeHighRisk"])
        self.assertEqual(payload["afterCount"], 0)
        self.assertIn("[API_KEY_PLACEHOLDER]", payload["redactedIdea"])
        self.assertIn("08xx-xxxx-xxxx", payload["redactedIdea"])
        self.assertGreaterEqual(payload["glossaryCount"], 15)
        self.assertTrue(payload["mvpFound"])
        self.assertTrue(payload["wireframeHasOrderedBlocks"])

        # Ensure glossary JS does NOT duplicate definitions
        glossary_js = (ROOT / "wizard" / "glossary.js").read_text(encoding="utf-8")
        self.assertNotIn("Minimum Viable Product", glossary_js)


if __name__ == "__main__":
    unittest.main()
