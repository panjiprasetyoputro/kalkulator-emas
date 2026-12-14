# Kalkulator Cicilan & Tabungan Emas Indonesia (Auto-Update 09:00 WIB)

Paket ini berisi aplikasi web statis (`index.html`), file data harga (`prices.json`), skrip scraper Python (`scripts/scrape_prices.py`), dan jadwal otomatis GitHub Actions (`.github/workflows/update-gold-prices.yml`) yang berjalan setiap hari pukul **09:00 WIB (02:00 UTC)**.

## Struktur Berkas
- `index.html`: Aplikasi kalkulator cicilan emas (Pegadaian, BCA Syariah, BSI, CIMB Niaga Syariah) + Tabungan Emas Pegadaian. Otomatis membaca `./prices.json` saat dibuka, dengan fallback ke Spot XAU/IDR live jika dibuka offline.
- `prices.json`: Data harga emas harian per gramasi (Galeri 24, Antam Pegadaian, UBS, Antam LM, dan Tabungan Emas).
- `scripts/scrape_prices.py`: Skrip Python untuk menarik harga terbaru dari Galeri 24/Pegadaian, Logam Mulia Antam, dan Spot XAU/IDR. Jika salah satu situs gagal diakses, data valid sebelumnya tetap dipertahankan.
- `.github/workflows/update-gold-prices.yml`: Jadwal otomatis GitHub Actions setiap pukul 09:00 WIB dan tombol manual (`workflow_dispatch`).

## Cara Deploy Gratis di GitHub Pages (5 Menit)
1. Buat repositori baru di GitHub (misalnya `kalkulator-cicilan-emas`), pilih **Public**.
2. Unggah seluruh isi folder ini ke repositori tersebut (pastikan folder `.github/workflows/` ikut terunggah).
3. Aktifkan **GitHub Pages**:
   - Buka **Settings > Pages**.
   - Pada bagian **Build and deployment > Source**, pilih **Deploy from a branch**.
   - Pilih branch `main` dan folder `/ (root)`, lalu klik **Save**.
4. Aktifkan izin tulis untuk GitHub Actions:
   - Buka **Settings > Actions > General**.
   - Pada **Workflow permissions**, pilih **Read and write permissions**, lalu klik **Save**.
5. Uji jalankan scraper secara manual pertama kali:
   - Buka tab **Actions** > pilih **Update Harga Emas Harian (09:00 WIB)** > klik **Run workflow**.

Setelah aktif, GitHub Actions akan memperbarui `prices.json` setiap hari pukul 09:00 WIB secara otomatis, dan situs GitHub Pages Anda langsung menampilkan harga emas terbaru.

## Uji Lokal di Komputer Anda
```bash
pip install -r requirements.txt
python scripts/scrape_prices.py
python -m http.server 8000
```
Lalu buka `http://localhost:8000` di browser.
