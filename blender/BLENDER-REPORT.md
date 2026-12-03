# SUNSET APEX GP — BLENDER REPORT / SESI 1

Ditulis dari file aktual: 2026-12-03T05:20:44.903672+00:00 UTC / 03 Des 2026 13:20:44 WITA.

## Status dan batas klaim

Aset Blender, GLB dan preview dibuat dalam repo. Tidak ada kode game, delegasi/subagent, makefun CLI, Node, Git, Chromium, Playwright, atau unduhan aset. Game belum diimplementasikan dan belum dinyatakan siap rilis. Keputusan visual/release Muse: PENDING, bukan PASS otomatis.

Blender 4.5.0 diverifikasi dengan `--version`, lalu `--background --python-expr "import bpy; print('BLENDER-PY-OK', bpy.app.version)"`; hasil `(4, 5, 0)`. Ketiga standar MAKEFUN dibaca sebelum menulis aset. Prinsip yang diterapkan: detail kendaraan/lingkungan sesuai genre, material lokal, audit gambar nyata, serta klaim dibatasi bukti.

Freshness dibaca sebelum penulisan apa pun dan tidak diedit. Round `34489681`, chain `52db9ba70e0cc0f6eaf7803dd07447a1f5477735fd3f661792ba94600c84e971`. SHA-256 file aktual: `4a0f06da7219b4a8bd0e143107be4320c96e6f8efdf4773f717b12da78f6ba29`.

## Geometri model sumber (evaluated Blender)

Jumlah di bawah mencakup instance yang terlihat, dengan modifier dievaluasi. Vertex ekspor GLB dapat lebih banyak akibat pemisahan normal/UV; jumlah GLB dicatat terpisah. `world` hanya koleksi lingkungan, bukan trek dan buggy preview yang juga berada pada world.blend.

| Model | Vertex | Polygon | Triangle | Mesh sumber |
|---|---:|---:|---:|---:|
| buggy | 114,964 | 105,614 | 204,732 | 607 |
| track | 145,784 | 120,059 | 227,778 | 739 |
| world | 608,276 | 555,131 | 1,019,744 | 991 |

## File utama dan status ekspor

| File | Ukuran aktual | Vertex GLB (accessor unik) | Triangle seluruh instance | Status |
|---|---:|---:|---:|---|
| `buggy.blend` | 1,492,496 B (1.423 MiB) | — | — | Saved .blend; source reopened by Blender |
| `buggy.glb` | 5,389,652 B (5.140 MiB) | 143352 | 204732 | GLB structural checks PASS |
| `buggy-balanced.glb` | 5,389,656 B (5.140 MiB) | 143352 | 204732 | GLB structural checks PASS |
| `buggy-drift.glb` | 5,389,652 B (5.140 MiB) | 143352 | 204732 | GLB structural checks PASS |
| `buggy-lod1.glb` | 2,625,988 B (2.504 MiB) | 71379 | 83935 | GLB structural checks PASS |
| `buggy-balanced-lod1.glb` | 2,625,992 B (2.504 MiB) | 71379 | 83935 | GLB structural checks PASS |
| `buggy-drift-lod1.glb` | 2,625,988 B (2.504 MiB) | 71379 | 83935 | GLB structural checks PASS |
| `track.blend` | 7,488,514 B (7.142 MiB) | — | — | Saved .blend; source reopened by Blender |
| `track.glb` | 11,688,260 B (11.147 MiB) | 189046 | 227778 | GLB structural checks PASS |
| `track-collision.glb` | 65,732 B (0.063 MiB) | 2400 | 1200 | GLB structural checks PASS |
| `world.blend` | 14,865,715 B (14.177 MiB) | — | — | Saved .blend; source reopened by Blender |
| `world.glb` | 9,992,892 B (9.530 MiB) | 172755 | 1019744 | GLB structural checks PASS |
| `world-instanced.glb` | 9,836,476 B (9.381 MiB) | 171054 | 1019744 | GLB structural checks PASS |

## Isi dan pengukuran nyata

- Buggy off-road oranye 07: empat roda terbuka, 132 lug tapak geometris per ban, beadlock dan baut, roll cage, bucket seat/harness, dashboard, double wishbone, coilover, CV shaft, rem, mesin, header knalpot, radiator dan LED. Empat pivot roda terpisah dipertahankan. Varian teal Balanced dan violet Drift juga diekspor.
- Batching buggy mempertahankan seluruh triangle ekspor utama. LOD1 adalah geometri terpisah yang disederhanakan untuk jarak jauh, bukan pengganti model hero. Statistik kendaraan adalah usulan metadata yang belum diuji gameplay.
- Trek: 1365.214 m; 12 tikungan, elevasi 1.500–25.007 m (rentang 23.507 m), bank maksimum 13.134°, grade centerline maksimum 29.279%. Elevasi dan bank terdapat di mesh, bukan normal-map semata.
- Fitur: Sunset Climb, Blind Crest, Bumpy Coast, Dip Valley, Banked Hairpin, Ocean Bridge dengan pier/girder/slab beton penuh 18,5 m, dan Final Chicane. Lompatan pada crest belum diuji dengan fisika kendaraan.
- Lingkungan: island dengan embankment mengikuti jalan, teluk terbuka di bawah jembatan, geometri swell laut dan normal map, garis foam pantai, palm compound-frond, boulder, pit building berfasad kaca/garasi/awning/HVAC, tribun berkursi dan crowd statis, serta lampu trek. Geometri laut/crowd belum dianimasikan.
- Centerline/checkpoint/sector tersimpan sebagai data deklaratif, bukan fitur game yang sudah berjalan.

## Bukti render PNG

Semua gambar berasal dari Blender Cycles CPU, bukan mockup atau gambar AI. Render sumber `.blend` dan bukti reimport GLB dibedakan di bawah. Sampel rendah pada preview lingkungan membatasi noise/detail halus; ini belum merupakan screenshot gameplay.

| Render | Resolusi | Ukuran | Sumber |
|---|---:|---:|---|
| `buggy-closeup.png` | 1280×800 | 1,399,432 B (1.335 MiB) | Saved/generated Blender scene |

## Verifikasi dan keterbatasan

- Pemeriksaan file: header GLB 2.0, panjang chunk/buffer/accessor, angka float finite, image tertanam, struktur triangle dan empat pivot buggy. Metode `verify_assets.py` memakai Python stdlib; ini bukan sertifikat Khronos glTF Validator.
- Geometri trek: seam kontinu pada resolusi sampel, 12 tikungan/48 checkpoint/3 sektor metadata; uji jarak centerline nonlokal dilakukan setiap tiga sampel. Ini bukan bukti simulasi kendaraan atau pemeriksaan collision kontinu.
- PNG, ukuran file, hash dan hasil aktual berada di `asset-verification.json`, `glb-roundtrip.json`, `*-stats.json`, `*-export-optimization.json`, serta `logs/`.
- Browser, gameplay, fisika/jump, animasi, audio, kontrol, AI, lap/nitro/slipstream, HUD/minimap, FPS, memori runtime, offline-game execution dan kepatuhan final bounty: **NOT VERIFIED**. Tidak ada klaim bebas bug atau siap submit.
- Alternatif GPU-instanced hanya boleh dipakai setelah dukungan extension pada renderer target diverifikasi. File standar tetap tersedia. Rig cahaya preview berada di .blend; kamera/lampu preview tidak masuk GLB lingkungan.

## Koreksi dan kegagalan yang tidak disembunyikan

- Proses optimasi pertama menyelesaikan buggy, lalu dihentikan sistem dengan exit 137 ketika beralih ke trek bersamaan dengan render dunia. Penyebab pasti tidak dapat dipastikan dari exit code; tekanan memori menjadi alasan menjalankan recovery satu proses Blender per job. Ekspor buggy yang sudah selesai tidak hilang.
- Percobaan batching trek terpisah juga dihentikan dengan SIGKILL (-9). Tidak dilakukan percobaan ketiga; ekspor standar trek tetap utuh. Optimasi batching trek tidak dinyatakan PASS. Alternatif instancing native disediakan jika ekspornya lolos verifikasi.
- Render dunia awal 1440×900 / 20 sampel berhenti pada sampel 13 dengan exit 143, tanpa PNG tersimpan. Tidak dihitung PASS. Recovery memakai render satu sudut per proses dengan resolusi/sampel yang lebih ringan; statusnya dibuktikan oleh PNG aktual di atas.
- Audit gambar menemukan repetisi patch aspal, offset marka terlalu tinggi, tulisan nameplate belakang terbalik, serta sky terlalu dipengaruhi diffuse sunlight. Koreksi lokal disimpan di source dan ekspor: patch tak beraturan lebih jarang, retakan bercabang/normal/ORM lokal, paint di bawah 2 mm, lettering menghadap belakang, serta sky self-lit. Slab dan fondasi jembatan/lampu juga ditambahkan/diperbaiki.

## Sumber dan lisensi aset

Geometri kendaraan, trek, lingkungan dan pixel tekstur dibuat prosedural oleh script di folder ini. Tidak menggunakan kit, unduhan, foto, HDRI atau model pihak ketiga. Lettering menggunakan Bfont bawaan Blender yang dikonversi menjadi mesh; tidak ada binary font yang disertakan. Semua image yang diperlukan GLB tertanam dan juga tersimpan lokal di textures/. Lisensi repo berada pada ../LICENSE; tidak ada klaim lisensi pihak ketiga yang tidak diperiksa.

## Langkah sesi game berikutnya

Lihat ASSET-HANDOFF.md untuk urutan build serial, konversi koordinat `(x,z,-y)`, pivot, pemilihan LOD, aturan shadow/collider, serta daftar sistem game yang harus dibangun. Prioritas: validasi kendaraan/collider pada trek, lalu chase camera dan race loop 3 lap/8 buggy; setelah itu AI, drift/nitro/slipstream, anti-cut/Wrong Way, sektor/best lap dan HUD/minimap heading-up. Muse melakukan commit/push dan review/submission dari luar sesi.

## Inventaris lengkap file yang ditulis

Ukuran di bawah berdasarkan stat filesystem. Baris laporan ini tidak memasukkan dirinya sendiri untuk menghindari ukuran yang berubah saat ditulis; ukuran final laporan tercatat di file-inventory.json.

| File relatif blender/ | Ukuran byte |
|---|---:|
| `ASSET-HANDOFF.md` | 5,772 |
| `asset-verification.json` | 15,719 |
| `buggy-balanced-lod1.glb` | 2,625,992 |
| `buggy-balanced.glb` | 5,389,656 |
| `buggy-drift-lod1.glb` | 2,625,988 |
| `buggy-drift.glb` | 5,389,652 |
| `buggy-export-optimization.json` | 400 |
| `buggy-lod1.glb` | 2,625,988 |
| `buggy-stats.json` | 73,121 |
| `buggy-variants.json` | 674 |
| `buggy.blend` | 1,492,496 |
| `buggy.glb` | 5,389,652 |
| `common.py` | 14,541 |
| `export_instanced.py` | 895 |
| `fix_bridge_foundation.py` | 696 |
| `glb_roundtrip.py` | 2,266 |
| `logs/asset-verification.log` | 2,757 |
| `logs/buggy-final-batching.log` | 4,403 |
| `logs/buggy-quality.log` | 58,737 |
| `logs/buggy.log` | 357,345 |
| `logs/final-chase.log` | 211,709 |
| `logs/optimization.log` | 4,271 |
| `logs/track-final-batching.log` | 0 |
| `logs/track-instancing.log` | 30,978 |
| `logs/track-polish.log` | 30,973 |
| `logs/track-quality.log` | 31,036 |
| `logs/track.log` | 147,247 |
| `logs/world-chase.log` | 214,387 |
| `logs/world-instancing.log` | 33,807 |
| `logs/world-polish.log` | 33,943 |
| `logs/world-quality.log` | 33,866 |
| `logs/world.log` | 246,588 |
| `make_buggy.py` | 16,807 |
| `make_track.py` | 14,505 |
| `make_world.py` | 25,412 |
| `optimize_exports.py` | 4,449 |
| `polish_assets.py` | 3,396 |
| `previews/buggy-closeup.png` | 1,399,432 |
| `previews/initial-audit/buggy-rear-chase.png` | 1,370,387 |
| `previews/initial-audit/chase-sunset-coast.png` | 1,402,927 |
| `previews/initial-audit/track-blind-crest.png` | 1,103,964 |
| `previews/initial-audit/track-top.png` | 1,581,125 |
| `quality_fixes.py` | 3,239 |
| `render_saved.py` | 1,758 |
| `textures/Original beach sand-basecolor.png` | 422,910 |
| `textures/Original beach sand-normal.png` | 543,268 |
| `textures/Original coastal soil-basecolor.png` | 398,126 |
| `textures/Original coastal soil-normal.png` | 543,255 |
| `textures/Original dry coastal grass-basecolor.png` | 346,516 |
| `textures/Original dry coastal grass-normal.png` | 543,099 |
| `textures/asphalt-basecolor.png` | 1,517,867 |
| `textures/asphalt-normal.png` | 1,906,552 |
| `textures/asphalt-orm.png` | 1,123,121 |
| `textures/ocean-normal.png` | 247,930 |
| `textures/sunset-sky.png` | 169,094 |
| `track-centerline.json` | 448,855 |
| `track-collision.glb` | 65,732 |
| `track-instanced.glb` | 11,629,556 |
| `track-stats.json` | 86,398 |
| `track.blend` | 7,488,514 |
| `track.glb` | 11,688,260 |
| `verify_assets.py` | 8,633 |
| `world-instanced.glb` | 9,836,476 |
| `world-metadata.json` | 725 |
| `world-stats.json` | 123,290 |
| `world.blend` | 14,865,715 |
| `world.glb` | 9,992,892 |
| `write_report.py` | 10,455 |
