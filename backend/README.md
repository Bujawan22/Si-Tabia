# Klasifikasi Kondisi Daun Cabai

Perbandingan MobileNetV3-Small, ShuffleNetV2 x1.0, SqueezeNet 1.1, GhostNet 1.0,
dan MobileViT-XXS. SqueezeNet terpilih dihubungkan ke FastAPI dan saran OpenAI.

## Isi repository
- training/: source code kelima model, mesin training, evaluasi dan konfigurasi.
- api.py: source code API dalam satu file.
- requirements.txt: dependency dari environment saat ekspor.
- models/: checkpoint terbaik kelima model.
- results/: classification report, konfigurasi, history, confusion matrix dan grafik.
- data/split_shared_seed42.json: manifest split; gambar dataset tidak disertakan.
- .env.example: contoh konfigurasi tanpa API key asli.

## Instalasi
Gunakan Python 3.12 dan environment training yang sesuai PyTorch/torchvision.
Untuk instalasi baru, jalankan dari folder repository:
```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```
Pada Windows, aktivasi environment memakai `.venv\Scripts\Activate.ps1`.
Versi dependency direkam dari environment aktif saat ekspor. Sufiks CUDA seperti
+cu128 tidak dimasukkan ke requirements; instal varian PyTorch yang sesuai
perangkat bila ingin menggunakan CUDA. Angka eksperimen tidak dijamin identik
di seluruh versi/perangkat.

## Menjalankan model dan API
Checkpoint SqueezeNet telah disertakan; tidak perlu training ulang untuk inference.
Salin .env.example menjadi .env dan isi API key OpenAI milik sendiri.
Untuk akses dari frontend lokal, ALLOWED_ORIGINS dapat berisi alamat Vite
(default: http://localhost:5173 dan http://127.0.0.1:5173). Pisahkan beberapa
origin dengan koma; saat deployment, cantumkan hanya domain frontend tepercaya.
```bash
cp .env.example .env
python api.py
```
Buka http://127.0.0.1:8000/docs. Pada remote SSH, forward port 8000 di VS Code
atau akses alamat server yang dapat dijangkau. Buka POST /predict, pilih foto,
lalu Execute. with_gpt=false menjalankan klasifikasi saja; true menambahkan
saran OpenAI. Field dan format keluaran mengikuti API yang disalin saat ekspor.
Jika APP_API_KEY diisi dan kode mendukungnya, kirim header X-API-Key yang sesuai.
Key OpenAI tetap di server dan tidak diunggah ke GitHub.

## Frontend React
Frontend Vite berada di folder frontend/. Salin frontend/.env.example menjadi
frontend/.env.local dan atur VITE_API_BASE_URL ke alamat FastAPI. Jalankan
backend dari satu terminal, lalu dari terminal lain:
```bash
cd frontend
npm install
npm run dev
```
Buka alamat Vite yang ditampilkan. Frontend mengirim foto ke
POST /predict?with_gpt=true; API key OpenAI hanya disimpan pada backend.

## Menjalankan training
Letakkan dataset final di data/images/ dengan satu folder per kelas dan nama
gambar yang sesuai manifest. Dataset final eksperimen berisi 1.955 gambar:
1.368 train, 293 validation, 294 test. Salinan dataset final diperoleh dari
kelompok sesuai sumber dan izin distribusinya; repository ini tidak memuat gambar.
Sumber tambahan yang digunakan kelompok:
https://universe.roboflow.com/letmi/chilli-disease-pumnz
Tautan tersebut bukan unduhan langsung seluruh dataset gabungan final.

Periksa dataset dan jalankan model yang dibutuhkan:
```bash
python training/check_configuration.py
python training/train_mobilenetv3_small.py
python training/train_shufflenetv2.py
python training/train_squeezenet.py
python training/train_ghostnet.py
python training/train_mobilevit_xxs.py
```
Apabila check_configuration.py belum tersedia, pemeriksaan konfigurasi juga
dilakukan launcher training. Edit training/shared_config.json jika lokasi dataset
berbeda. Training memakai CUDA sesuai konfigurasi asli; CPU dapat dipilih pada
training.device. Path relatif dihitung dari folder shared_config.json oleh loader
yang disertakan. Hasil baru masuk training_results/. Manifest tidak dibuat ulang.
Konfigurasi bersama memakai full fine-tuning, maksimum 200 epoch, batch 128,
input 224, dropout 0.2, LR backbone 1e-5 dan classifier 1e-4, serta early stopping.

## Hasil eksperimen
Setiap results/NAMA_MODEL/ memuat hasil run yang dipilih. Checkpoint berada pada
models/best_NAMA_MODEL.pth. Sumber dan checksum tiap file dicatat dalam
EXPORT_INVENTORY.json. shared_config.original.json mencatat konfigurasi asli;
penyesuaian path repository dapat menghasilkan fingerprint protokol baru.
Hasil classifier terpisah dari penilaian foto dan saran GPT. Skor softmax belum
dikalibrasi dan rekomendasi perlu dievaluasi; ekspor ini bukan pengujian AI baru.

## Unggah ke GitHub
Unggah isi folder ini setelah ZIP diekstrak, bukan ZIP saja. Sertakan folder
training, models, results, data, api.py, requirements.txt, README.md, .gitignore
dan .env.example. Jangan unggah .env berisi key asli. Jika memakai browser,
.gitignore tidak otomatis menyaring file yang dipilih; periksa pilihan unggahan.
