# Dokumentasi Lengkap: Sistem Otomasi Bisnis & Outreach

Proyek ini adalah sistem otomatisasi berbasis Python yang dirancang untuk membantu kegiatan pemasaran (digital outreach) bagi UMKM dengan cara mengumpulkan data bisnis dari Google Maps, memproses aset promosi, dan mengirimkannya melalui WhatsApp, serta melaporkan status ke Telegram.

## Daftar Isi
1. [Fitur Utama](#fitur-utama)
2. [Arsitektur Proyek](#arsitektur-proyek)
3. [Konfigurasi](#konfigurasi)
4. [Dependensi](#dependensi)
5. [Cara Menjalankan](#cara-menjalankan)

---

## Fitur Utama

- **Google Maps Scraper:** Mengambil data bisnis (nama, alamat, rating, dll) secara otomatis dari Google Maps berdasarkan keyword tertentu.
- **Lead Filter:** Menyaring data hasil scrap agar hanya menyertakan UMKM yang sesuai kriteria.
- **Image Content Builder:** Membuat aset promosi otomatis berbasis template gambar dengan menambahkan informasi relevan.
- **Automated WhatsApp Outreach:** Mengirimkan pesan promosi ke daftar kontak yang sudah disaring secara terjadwal.
- **Telegram Notifier:** Memberikan notifikasi update status (misalnya jumlah pesan terkirim) langsung ke Telegram Bot.

---

## Arsitektur Proyek

### Struktur Folder
- `offers/`: Folder aset penawaran/materi promo.
- `output_designs/`: Hasil desain gambar yang siap dikirim.
- `src/`: Kode sumber utama (Logika scraping, pemrosesan data, dll).
- `wa_session/`: Folder persistensi sesi WhatsApp (supaya tidak perlu login berulang).
- `venv/`: Virtual environment untuk isolasi dependensi Python.

### File Utama
- `main.py`: Entry point aplikasi. Mendukung argumen CLI untuk kustomisasi pencarian.
- `outreach.py`: Skrip utama untuk menjalankan proses pengiriman pesan (outreach).
- `builder.py`: Skrip untuk manipulasi gambar/aset.
- `config.py`: Pengaturan variabel lingkungan, batas kirim (rate limiting), dan token API.
- `leads_umkm.csv`: Database lokal UMKM hasil scraping.

---

## Konfigurasi

Semua pengaturan utama dilakukan di `config.py`. Beberapa bagian penting meliputi:

- **Browser Config:** Pengaturan `HEADLESS` dan `SLOW_MO` untuk mengoptimalkan scraping dan menghindari proteksi anti-bot.
- **WhatsApp:** Batas harian (`WA_DAILY_LIMIT`) dan jeda waktu kirim (`WA_DELAY`) untuk menjaga keamanan akun WhatsApp.
- **Integrasi Telegram:** 
    - `TELEGRAM_BOT_TOKEN`: Token bot Anda (diperoleh dari BotFather).
    - `TELEGRAM_CHAT_ID`: ID chat untuk menerima notifikasi.

---

## Dependensi

Proyek ini membutuhkan Python 3.x dan library berikut yang terdaftar di `requirements.txt`:
- `playwright`: Otomasi browser untuk scraping dan WhatsApp Web.
- `pillow`: Pemrosesan gambar untuk pembuatan aset promosi.
- `requests`: Komunikasi HTTP untuk integrasi API Telegram.
- `pandas`: Pengolahan data CSV (leads).

Instalasi: `pip install -r requirements.txt`

---

## Cara Menjalankan

1. **Persiapan:** Aktifkan virtual environment:
   ```bash
   source venv/bin/activate  # atau .\venv\Scripts\activate di Windows
   ```

2. **Scraping Data:**
   ```bash
   python main.py --keyword "Restoran Pemalang" --limit 50
   ```

3. **Outreach:**
   Setelah data terkumpul di `leads_umkm.csv`, jalankan skrip outreach:
   ```bash
   python outreach.py
   ```

---

*Catatan: Harap gunakan alat ini dengan bertanggung jawab dan mematuhi kebijakan penggunaan layanan (ToS) dari platform yang diotomasi (Google, WhatsApp, dll).*
