import ArticleHighlights from '../components/ArticleHighlights.jsx'

function HomePage({ onNavigate }) {
  return (
    <>
      <section className="container hero-section">
        <div className="hero-copy">
          <span className="eyebrow">Teknologi untuk tanaman cabai</span>
          <h1>
            Kenali Kondisi Daun Cabai <span>dengan Lebih Mudah.</span>
          </h1>
          <p className="hero-description">
            SiTAbia membantu mengenali kondisi daun cabai melalui analisis gambar
            berbasis machine learning. Mulai dengan satu foto yang jelas.
          </p>
          <div className="hero-actions">
            <a className="button button-primary" href="#/detect" onClick={() => onNavigate('detect')}>
              Mulai Deteksi <span aria-hidden="true">↗</span>
            </a>
            <a className="text-link" href="#/about" onClick={() => onNavigate('about')}>
              Tentang SiTAbia <span aria-hidden="true">→</span>
            </a>
          </div>
          <p className="hero-note">Analisis awal dari foto · Tidak menggantikan pemeriksaan ahli</p>
        </div>
        <div className="hero-visual">
          <div className="hero-photo">
            <img
              src="https://images.unsplash.com/photo-1523348837708-15d4a09cfac2?auto=format&fit=crop&w=1400&q=85"
              alt="Bibit tanaman muda yang tumbuh di media tanam"
            />
            <div className="hero-photo-caption">
              <span>Merawat tanaman dimulai dari mengenali</span>
              Perhatikan perubahan pada daun cabai Anda.
            </div>
          </div>
          <div className="floating-note">
            <strong>8 kelas</strong>
            <span>kondisi daun dikenali model</span>
          </div>
        </div>
      </section>

      <section className="container intro-section">
        <div className="section-heading">
          <span className="eyebrow">Cara kerja</span>
          <h2>Satu foto untuk mendapat gambaran awal kondisi tanaman.</h2>
        </div>
        <p className="section-copy">
          Unggah foto daun cabai, lalu model akan membandingkan ciri visualnya
          dengan kelas yang telah dipelajari. Hasil membantu mengarahkan
          pengamatan, bukan memastikan diagnosis.
        </p>
      </section>

      <section className="container steps-section">
        <div className="section-heading steps-heading">
          <span className="eyebrow">Sederhana dan terarah</span>
          <h2>Tiga langkah untuk memulai</h2>
        </div>
        <div className="steps-grid">
          <article className="step-item">
            <span className="step-number">01</span>
            <div>
              <h3>Pilih foto yang jelas</h3>
              <p>Gunakan foto daun yang cukup terang dan terlihat utuh agar mudah diamati.</p>
            </div>
          </article>
          <article className="step-item">
            <span className="step-number">02</span>
            <div>
              <h3>Jalankan analisis</h3>
              <p>Gambar dikirim ke model klasifikasi SiTAbia melalui layanan backend.</p>
            </div>
          </article>
          <article className="step-item">
            <span className="step-number">03</span>
            <div>
              <h3>Tinjau hasilnya</h3>
              <p>Gunakan hasil sebagai informasi awal dan amati kondisi tanaman secara langsung.</p>
            </div>
          </article>
        </div>
      </section>

      <section className="technology-band">
        <div className="container technology-inner">
          <div>
            <span className="eyebrow">Machine learning</span>
            <h2>Teknologi yang membantu pengamatan, bukan menggantikannya.</h2>
          </div>
          <p>
            SiTAbia menggunakan model SqueezeNet 1.1 yang dilatih untuk
            mengklasifikasikan delapan label kondisi daun cabai. Skor model
            belum dikalibrasi dan perlu ditafsirkan dengan hati-hati.
          </p>
        </div>
      </section>
      <ArticleHighlights onNavigate={onNavigate} />
    </>
  )
}

export default HomePage
