# SUNSET APEX GP — handoff aset sesi 1

Semua nama pada model dan signage memakai bahasa Inggris. Dokumen ini membahas aset, bukan implementasi game.

## File yang dipakai sesi game

- `buggy.glb`: pemain Speed, oranye nomor 07; geometri detail penuh. `buggy-balanced.glb`: teal. `buggy-drift.glb`: violet.
- `buggy-lod1.glb`, `buggy-balanced-lod1.glb`, `buggy-drift-lod1.glb`: alternatif jarak jauh untuk AI; pergantian LOD dan jaraknya harus diuji pada renderer game.
- `track.glb`: visual trek. `track-instanced.glb`: alternatif native instancing untuk post yang berulang; wajib cek dukungan renderer. `track-collision.glb`: permukaan collision terpisah dan lebih ringan, tetap mengikuti bank/elevasi. Jangan menggunakan bidang datar sebagai collider.
- `world.glb`: lingkungan standar tanpa ketergantungan extension instancing. `world-instanced.glb`, jika berhasil diverifikasi: alternatif dengan `EXT_mesh_gpu_instancing`; dukungan renderer harus dibuktikan sebelum dipilih.
- `track-centerline.json`: 1.200 sampel, 12 tikungan, 48 checkpoint dan tiga batas sektor. Data ini belum menjalankan lap, AI, anti-cut, Wrong Way, minimap, drift, slipstream atau nitro.
- `.blend` mempertahankan bagian yang bisa diedit. `world.blend` juga memuat koleksi trek dan satu buggy untuk preview. `world.glb` mengekspor lingkungan saja; memuat tiga GLB utama tidak menggandakan trek/buggy.

## Koordinat, pivot, dan material

Blender: meter, Z up, buggy menghadap +Y. GLB: Y up, buggy menghadap -Z. Pemetaan data centerline Blender ke koordinat GLB adalah `(x, z, -y)`. Transformasikan dan normalisasikan tangent juga. Origin buggy berada di tengah sasis pada ground reference, bukan di atap.

Empat node `WHEEL_FL__ROTATE_LOCAL_X`, `WHEEL_FR__ROTATE_LOCAL_X`, `WHEEL_RL__ROTATE_LOCAL_X`, `WHEEL_RR__ROTATE_LOCAL_X` adalah pivot roda independen. Radius nominal 0,62 m; wheelbase 2,80 m. Steering depan dan putaran roda perlu dihubungkan ke kendaraan pada sesi game. Tidak ada klaim simulasi suspensi dalam sesi ini.

PBR memakai base color, metallic/roughness, normal dan emissive bila diperlukan. Semua image yang dipakai GLB tertanam di dalam file. PNG sumber berada di `textures/`. Tidak diperlukan unduhan aset saat runtime. Matahari dan area-light pada `.blend` merupakan rig preview; renderer game perlu memasang pencahayaan dan exposure sendiri. Langit mesh harus dikecualikan dari shadow casting dan collider. Ocean/foam, daun palm, signage, penonton, dan detail mekanis juga bukan collider kendaraan.

Ketiga varian buggy memakai geometri yang sama dengan warna dan statistik berbeda. Integrator dapat berbagi geometri/material variant di renderer untuk menghemat memori; pilihan implementasinya belum diuji di sesi ini.

Statistik di `buggy-variants.json` dan extras node adalah usulan balancing, bukan hasil uji kecepatan/akselerasi. Ocean memiliki geometri swell dan normal map, tetapi animasi gelombang belum diimplementasikan. Penonton adalah mesh statis.

## Reproduksi dengan memori terbatas

Jalankan setiap Blender job secara berurutan, satu proses aktif. Jangan menjalankan render dan optimasi Blender bersamaan. Tidak memakai Node, makefun, Git, Chromium, Playwright atau unduhan.

Gunakan executable:
`/home/hatch/workspace/tools/blender/blender-4.5.0-linux-x64/blender`

Build baru, masing-masing satu perintah terpisah dari root repo:

```text
blender --background --threads 3 --python blender/make_buggy.py -- --no-render
blender --background --threads 3 --python blender/make_track.py -- --no-render
blender --background --threads 3 --python blender/make_world.py -- --no-render
blender --background --threads 3 --python blender/quality_fixes.py -- buggy
blender --background --threads 3 --python blender/optimize_exports.py -- buggy
blender --background --threads 3 --python blender/quality_fixes.py -- track
blender --background --threads 3 --python blender/quality_fixes.py -- world
blender --background --threads 3 --python blender/polish_sky_foliage.py
blender --background --threads 3 --python blender/export_instanced.py -- world
blender --background --threads 3 --python blender/export_instanced.py -- track
```

Batching mesh trek di sandbox dua kali dihentikan SIGKILL; jangan mengulangnya dalam lingkungan ini. Source dan ekspor standar dipertahankan. Muse dapat menilai batching di luar sandbox bila diperlukan. Sesudah build/optimasi, pilih satu render per proses:

```text
blender --background --threads 3 --python blender/render_saved.py -- chase
blender --background --threads 3 --python blender/render_saved.py -- aerial
blender --background --threads 3 --python blender/render_saved.py -- bridge
blender --background --threads 3 --python blender/render_saved.py -- track-top
blender --background --threads 3 --python blender/render_saved.py -- crest
blender --background --threads 3 --python blender/glb_roundtrip.py
python3 blender/verify_assets.py
python3 blender/write_report.py
```

`polish_assets.py` dan `fix_bridge_foundation.py` adalah alat koreksi lokal dari audit awal. Build baru sudah memasukkan material aspal dan slab jembatan yang dikoreksi; keduanya tidak perlu dijalankan ulang tanpa alasan visual baru. Semua log kegagalan awal tetap dipertahankan sebagai bukti.

## Pekerjaan sesi game berikutnya

1. Muat aset, cocokkan orientasi dan skala, aktifkan pencahayaan sunset serta shadow yang sesuai. Uji sambungan jalan, bank, crest/jump, bumpy section dan collider jembatan memakai kendaraan sebenarnya.
2. Implementasikan chase camera 3D, pilihan tiga buggy, 3 lap / 8 buggy, tujuh AI, drift-nitro, slipstream, checkpoint anti-potong, Wrong Way, sector time dan best lap. Statistik perlu balancing setelah simulasi.
3. Implementasikan HUD tepi layar dan minimap heading-up dengan zoom dinamis serta delapan titik/trail. Uji performa dan dukungan instancing pada browser target; dokumentasikan FPS, draw calls, memori, kontrol dan gameplay. Status sekarang untuk semua pengujian tersebut: NOT VERIFIED.

Tidak ada commit/push atau submission bounty pada sesi ini. Muse menangani langkah tersebut di luar sandbox.
