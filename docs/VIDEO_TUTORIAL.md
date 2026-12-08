# Panduan Video Tutorial: Ekosistem Vector Map Tile (VMT) Kabupaten Kuningan

Dokumen ini berisi panduan lengkap pembuatan video tutorial (urutan demo layar, perintah terminal, naskah penjelasan berbahasa Indonesia, serta daftar screenshot bukti pengerjaan) untuk proyek akademik **Vector Map Tile (VMT) — Kabupaten Kuningan, Jawa Barat**.

---

## Ringkasan Skenario Video
- **Durasi ideal**: 10 – 15 menit
- **Resolusi rekaman**: 1080p (1920 × 1080)
- **Target audiens**: Mahasiswa Sistem Informasi Geografis (SIG) / Pemula Android & WebGIS

---

## Segmen 1: Pengenalan Proyek Vector Map Tile
- **Tampilan Layar**: Diagram arsitektur atau slide pembuka + browser ke `https://vmt-project.github.io/`.
- **Naskah Penjelasan**:
  > "Halo teman-teman, di video ini kita akan membangun ekosistem peta digital untuk **Kabupaten Kuningan**, tepatnya di sekitar **Alun-Alun Kuningan, Taman Kota, dan Masjid Agung Syiarul Islam**. Proyek ini terdiri dari tiga bagian utama: pertama, static tile server di GitHub Pages (`vmt-project.github.io`); kedua, landing page interaktif berbasis Croot.js; dan ketiga, aplikasi Android menggunakan Kotlin dan MapLibre Native Android yang otomatis di-build oleh GitHub Actions."

---

## Segmen 2: Struktur Folder dan Dua Repository
- **Tampilan Layar**: Explorer / VS Code menampilkan workspace `VMT-Project` yang berisi `vmt-project.github.io` dan `vector-map-tile-android`.
- **Perintah Terminal**:
  ```bash
  ls -la
  ```
- **Naskah Penjelasan**:
  > "Workspace kita dibagi menjadi dua repository GitHub. Repository `vmt-project.github.io` menyimpan data OSM Kuningan, script generator tile Python, 96 file PNG di folder `tiles/`, dan landing page Croot.js. Sedangkan repository `vector-map-tile-android` menyimpan project Android Kotlin, konfigurasi Gradle, dan workflow GitHub Actions."

---

## Segmen 3: Proses Pembuatan Raster Tiles (OSM Extract + Python)
- **Tampilan Layar**: Buka `scripts/generate_tiles.py` di editor, lalu jalankan di terminal.
- **Perintah Terminal**:
  ```bash
  cd vmt-project.github.io
  python scripts/generate_tiles.py
  ```
- **Naskah Penjelasan**:
  > "Agar tetap mematuhi kebijakan penggunaan server OpenStreetMap, kita tidak melakukan bulk-download gambar tile dari `tile.openstreetmap.org`. Sebagai gantinya, kita mengambil data vektor mentah OSM Kabupaten Kuningan berlisensi ODbL satu kali ke `data/kuningan_osm.json`, lalu me-render sendiri menjadi gambar PNG 256×256 piksel menggunakan Python dan library Pillow."

---

## Segmen 4: Penjelasan Struktur Piramida Z / X / Y
- **Tampilan Layar**: Buka folder `tiles/13`, `tiles/14`, `tiles/15`, `tiles/16` dan tampilkan file gambar tile secara berdampingan.
- **Perintah Terminal**:
  ```bash
  ls tiles/13/6564/
  ls tiles/16/52515/
  ```
- **Naskah Penjelasan**:
  > "Hasil rendering disusun mengikuti standar piramida XYZ Web Mercator dengan pola `tiles/{z}/{x}/{y}.png`. Setiap naik 1 tingkat zoom, satu tile dipecah menjadi empat bagian lebih detail. Untuk bounding box pusat Kuningan `[108.455, -7.000, 108.500, -6.965]`, kita menghasilkan 4 tile di Z13, 9 tile di Z14, 20 tile di Z15, dan 63 tile di Z16 — total 96 tile dengan ukuran hanya sekitar 1 MB."

---

## Segmen 5: Proses Hosting Melalui GitHub Pages
- **Tampilan Layar**: Terminal `git push` pada `vmt-project.github.io` + buka menu **Settings → Pages** di GitHub.
- **Perintah Terminal**:
  ```bash
  git status
  git add .
  git commit -m "Deploy Kuningan raster tiles and Croot.js landing page"
  git push origin main
  ```
- **Naskah Penjelasan**:
  > "Karena GitHub Pages merupakan static hosting, kita cukup mengaktifkan Pages dari branch `main` folder root (`/`) dan menambahkan file `.nojekyll`. Setelah ter-deploy, seluruh 96 tile dapat diakses secara publik melalui HTTPS."

---

## Segmen 6: Pengujian URL Menggunakan CURL
- **Tampilan Layar**: Terminal menjalankan perintah `curl -I` untuk tile valid dan tile di luar area.
- **Perintah Terminal**:
  ```bash
  curl -I https://vmt-project.github.io/tiles/13/6564/4255.png
  curl -I https://vmt-project.github.io/tiles/14/13128/8510.png
  curl -I https://vmt-project.github.io/tiles/15/26257/17021.png
  curl -I https://vmt-project.github.io/tiles/16/52515/34042.png
  curl -I https://vmt-project.github.io/tiles/16/10000/10000.png
  ```
- **Naskah Penjelasan**:
  > "Mari kita uji dengan `curl -I`. Pada koordinat Kuningan Z13 sampai Z16, server mengembalikan `HTTP/2 200` dengan `content-type: image/png`. Sedangkan saat kita uji koordinat di luar bounding box (`16/10000/10000`), server mengembalikan `404 Not Found` karena dataset memang dibatasi hanya pada area Kuningan."

---

## Segmen 7: Pembuatan Aplikasi Android (Kotlin & MapLibre)
- **Tampilan Layar**: Buka `vector-map-tile-android/app/build.gradle.kts` dan `MainActivity.kt` di Android Studio / editor.
- **Naskah Penjelasan**:
  > "Di aplikasi Android dengan Application ID `com.vmtproject.vectormaptile`, kita menggunakan `org.maplibre.gl:android-sdk:11.6.1`. Pada `MainActivity.kt`, kita membuat `TileSet` yang mengarah ke `https://vmt-project.github.io/tiles/{z}/{x}/{y}.png`, membungkusnya ke `RasterSource` dan `RasterLayer`, lalu mengarahkan kamera awal ke koordinat `-6.9827, 108.4765` di Alun-Alun Kuningan."

---

## Segmen 8: Pembuatan Landing Page Menggunakan Croot.js
- **Tampilan Layar**: Buka `index.html` dan `main.js`, lalu tampilkan website `https://vmt-project.github.io/` di browser.
- **Naskah Penjelasan**:
  > "Landing page dibangun menggunakan Croot.js (`api.min.js` dan `element.min.js`) untuk mengambil informasi rilis APK terbaru dari GitHub API dan memperbarui tombol download secara otomatis. Selain itu, terdapat preview peta interaktif menggunakan MapLibre GL JS yang memuat tile dari folder `tiles/`."

---

## Segmen 9: Konfigurasi GitHub Actions
- **Tampilan Layar**: Buka `.github/workflows/release.yml` di `vector-map-tile-android`.
- **Naskah Penjelasan**:
  > "Di file `release.yml`, kita mengatur workflow agar berjalan otomatis saat ada push ke branch `main`. Kita hanya memberikan permission `contents: write` sesuai prinsip least privilege, dan menambahkan kondisi agar proses push tag oleh bot tidak memicu build berulang."

---

## Segmen 10: Proses Autotag dan GitHub Release
- **Tampilan Layar**: Push repo `vector-map-tile-android` → buka tab **Actions** dan **Releases** di GitHub.
- **Perintah Terminal**:
  ```bash
  cd ../vector-map-tile-android
  git add .
  git commit -m "feat: initial MapLibre Kuningan Android app"
  git push origin main
  ```
- **Naskah Penjelasan**:
  > "Begitu kode di-push ke `main`, GitHub Actions akan menghitung tag versi semantik berikutnya (`v1.0.0`), menjalankan `gradle assembleRelease`, membuat tag Git, dan mengunggah file APK ke halaman GitHub Releases."

---

## Segmen 11: Pengujian Download APK dan Aplikasi Android
- **Tampilan Layar**: Klik tombol **Unduh APK** di landing page `vmt-project.github.io`, instal APK di emulator/HP Android, dan demonstrasikan pan & zoom pada peta Alun-Alun Kuningan & Masjid Agung Syiarul Islam.
- **Naskah Penjelasan**:
  > "Terakhir, kita buka landing page, tombol download sudah otomatis menampilkan versi rilis terbaru. Setelah APK diinstal dan dibuka, peta Kabupaten Kuningan tampil mulus, tombol zoom in, zoom out, dan recenter ke Alun-Alun Kuningan berfungsi dengan baik."

---

## Daftar Screenshot / Bukti Pengerjaan yang Harus Diambil
1. Output terminal saat menjalankan `python scripts/generate_tiles.py` (menunjukkan 96 tile, 1.02 MB).
2. Struktur folder `tiles/{z}/{x}/{y}.png` dan contoh gambar tile Z13–Z16.
3. Halaman **Settings → Pages** GitHub pada `vmt-project.github.io` yang menunjukkan status aktif.
4. Hasil `curl -I` di terminal untuk tile valid (`200 OK`, `image/png`) dan tile tidak tersedia (`404`).
5. Tampilan Landing Page `https://vmt-project.github.io/` (Hero, Preview Peta Kuningan, dan tombol Download APK).
6. Tampilan workflow **GitHub Actions** (`release.yml`) yang berstatus hijau (*Succeeded*).
7. Halaman **GitHub Releases** pada `VMT-Project/vector-map-tile-android` yang menampilkan tag `v1.0.0` dan aset `.apk`.
8. Screenshot aplikasi Android **VMT Kuningan** saat menampilkan peta Alun-Alun Kuningan, Taman Kota, dan Masjid Agung Syiarul Islam.
