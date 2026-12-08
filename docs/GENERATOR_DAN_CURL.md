# Generator Raster Tile & Pengujian CURL (Kabupaten Kuningan)

## 1. Spesifikasi Dataset
- **Wilayah**: Pusat Kabupaten Kuningan, Jawa Barat (Alun-Alun Kuningan, Taman Kota, Masjid Agung Syiarul Islam)
- **Bounding Box**: `[108.455, -7.000, 108.500, -6.965]`
- **Koordinat Pusat**: `-6.9827, 108.4765`
- **Proyeksi & Standar**: Web Mercator (`EPSG:3857`), XYZ Tile (`tiles/{z}/{x}/{y}.png`), PNG `256 × 256` px
- **Sumber Data & Lisensi**: Extract OpenStreetMap (`data/kuningan_osm.json`, **ODbL v1.0** `© OpenStreetMap contributors`), di-render mandiri menggunakan Python 3.13 & Pillow.

## 2. Cara Menjalankan Generator Tile

Pastikan Python 3.10+ dan `Pillow` sudah terpasang:

```bash
pip install Pillow
python scripts/generate_tiles.py
```

Script akan membaca data lokal `data/kuningan_osm.json` dan menghasilkan seluruh 96 tile pada folder `tiles/{z}/{x}/{y}.png`.

## 3. Laporan Hasil Generate & Validasi Lokal

| Zoom Level | Rentang X | Rentang Y | Jumlah Tile | Ukuran Total | Contoh Tile Pusat |
| :---: | :---: | :---: | :---: | :---: | :---: |
| **Z13** | `6563..6564` | `4254..4255` | 4 | 44.62 KB | `tiles/13/6564/4255.png` |
| **Z14** | `13127..13129` | `8509..8511` | 9 | 130.29 KB | `tiles/14/13128/8510.png` |
| **Z15** | `26255..26259` | `17019..17022` | 20 | 287.41 KB | `tiles/15/26257/17021.png` |
| **Z16** | `52511..52519` | `34039..34045` | 63 | 585.88 KB | `tiles/16/52515/34042.png` |
| **Total** | — | — | **96** | **1.02 MB** | — |

- Validasi dimensi seluruh 96 file: `256 × 256` piksel, format `PNG`, `0` file rusak.

## 4. Pengujian CURL (Setelah Deploy ke GitHub Pages)

### a. Pengujian Tile Valid (Z13 – Z16)

```bash
# Zoom 13 (Pusat Kuningan)
curl -I https://vmt-project.github.io/tiles/13/6564/4255.png

# Zoom 14 (Alun-Alun & Jalan Veteran)
curl -I https://vmt-project.github.io/tiles/14/13128/8510.png

# Zoom 15 (Taman Kota & Masjid Agung Syiarul Islam)
curl -I https://vmt-project.github.io/tiles/15/26257/17021.png

# Zoom 16 (Detail Blok Bangunan & Jalan Siliwangi)
curl -I https://vmt-project.github.io/tiles/16/52515/34042.png
```

Hasil yang diharapkan pada respons HTTP header:
- Status: `HTTP/2 200` (atau `HTTP/1.1 200 OK`)
- Header `content-type: image/png`
- Header `content-length` > 0

Untuk mengunduh dan memverifikasi file tile secara langsung:

```bash
curl -o test_tile_z16.png https://vmt-project.github.io/tiles/16/52515/34042.png
file test_tile_z16.png
```

### b. Pengujian Tile Tidak Tersedia (Error 404)

```bash
# Koordinat di luar bounding box dataset Kuningan
curl -I https://vmt-project.github.io/tiles/16/10000/10000.png
```

Hasil yang diharapkan:
- Status: `HTTP/2 404` (`404 Not Found`), menandakan GitHub Pages hanya melayani tile statis yang berada di dalam cakupan piramida dataset Kuningan.
