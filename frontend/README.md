# Frontend SiTAbia

Frontend SiTAbia dibuat menggunakan React dan Vite untuk mengidentifikasi
kondisi daun cabai.

## Persyaratan

- Node.js versi 22.12 atau lebih baru dan npm.
- Backend FastAPI SiTAbia harus berjalan dan dapat dijangkau oleh browser.

Daftar dependensi frontend tercatat di `package.json`, sedangkan versinya
dikunci di `package-lock.json`. Anda tidak perlu memasang React atau Vite secara
global.

## Menjalankan di Windows

1. Jalankan backend dengan mengikuti [panduan penyiapan backend](../backend/README.md).
   Jika backend berjalan di komputer yang sama, alamat API bawaan frontend adalah
   `http://127.0.0.1:8000`.
2. Buka PowerShell di folder utama repository, lalu jalankan:

   ```powershell
   Set-Location frontend
   if (!(Test-Path .env.local)) { Copy-Item .env.example .env.local }
   npm ci
   npm run dev
   ```

3. Buka alamat lokal yang ditampilkan Vite. Jika backend berjalan di komputer
   lain, ubah `VITE_API_BASE_URL` di `frontend/.env.local` menjadi alamat backend
   yang dapat dijangkau.

Frontend memeriksa backend melalui `GET /health` dan mengirim gambar untuk
prediksi ke `POST /predict?with_gpt=true`. Simpan API key OpenAI hanya di file
`.env` backend—jangan pernah memasukkannya ke variabel lingkungan frontend.
Agar permintaan dari browser diizinkan, origin frontend harus tercantum di
`ALLOWED_ORIGINS` pada konfigurasi backend.

Konten artikel dibaca dari `src/data/articles.json`, sedangkan gambar sampul
lokal berada di `src/assets/articles/`. Rute artikel menggunakan alamat hash
`#/articles` dan `#/article/<slug>`.

Gambar artikel menggunakan foto asli dari Wikimedia Commons. Kredit sumber,
fotografer, dan lisensi ditampilkan di bawah gambar pada halaman detail artikel.
Pemetaan gambar dan informasi lisensinya dikelola di `src/data/articles.js`.

Riwayat pemindaian yang berhasil disimpan secara lokal di IndexedDB browser,
termasuk pratinjau WebP yang ukurannya telah disesuaikan dan respons API.
Riwayat menyimpan paling banyak 20 pemindaian dan tidak disinkronkan ke
perangkat lain.
