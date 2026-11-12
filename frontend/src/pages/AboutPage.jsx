function AboutPage({ onNavigate }) {
  return (
    <div className="container page-wrap">
      <header className="page-heading">
        <span className="eyebrow">Tentang SiTAbia</span>
        <h1>Menghubungkan teknologi dengan perhatian pada tanaman.</h1>
        <p>Sistem Identifikasi Tanaman Cabai untuk membantu pengamatan kondisi daun melalui gambar.</p>
      </header>
      <div className="about-grid">
        <div className="about-copy">
          <p>
            SiTAbia adalah proyek sistem cerdas yang menggunakan machine learning
            untuk mengelompokkan foto daun cabai ke dalam label kondisi yang telah
            dipelajari model.
          </p>
          <p>
            Hasil klasifikasi dan skor yang ditampilkan berasal dari model
            SqueezeNet 1.1. Kinerja model dapat dipengaruhi kualitas foto dan
            perbedaan kondisi tanaman di lapangan.
          </p>
          <p>
            SiTAbia dirancang sebagai alat bantu informasi awal. Hasilnya tidak
            menggantikan pemeriksaan langsung oleh petani, penyuluh, atau ahli
            pertanian.
          </p>
          <button className="button button-primary" type="button" onClick={() => onNavigate('detect')}>
            Coba analisis foto
          </button>
        </div>
        <div className="about-facts">
          <div className="about-fact"><span>Fokus</span><strong>Tanaman cabai</strong></div>
          <div className="about-fact"><span>Model klasifikasi</span><strong>SqueezeNet 1.1</strong></div>
          <div className="about-fact"><span>Label keluaran</span><strong>8 kelas</strong></div>
          <div className="about-fact"><span>Teknologi web</span><strong>React · FastAPI · PyTorch</strong></div>
        </div>
      </div>
    </div>
  )
}

export default AboutPage
