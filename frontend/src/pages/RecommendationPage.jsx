import RecommendationSection from '../components/RecommendationSection.jsx'

function RecommendationPage({ recommendation, gptUnavailable, onNavigate }) {
  return (
    <div className="container page-wrap">
      <header className="page-heading">
        <span className="eyebrow">Panduan perawatan</span>
        <h1>Langkah berikutnya untuk tanaman Anda.</h1>
        <p>Gunakan informasi ini dengan mempertimbangkan kondisi tanaman dan lingkungan secara langsung.</p>
      </header>
      {recommendation ? (
        <RecommendationSection recommendation={recommendation} />
      ) : (
        <div className="empty-state">
          <p>
            {gptUnavailable
              ? 'Klasifikasi tersedia, tetapi layanan saran belum merespons. Periksa konfigurasi dan koneksi backend, lalu lakukan analisis kembali.'
              : 'Belum ada rekomendasi. Jalankan analisis foto terlebih dahulu.'}
          </p>
          <button className="button button-primary" type="button" onClick={() => onNavigate('detect')}>
            {gptUnavailable ? 'Coba analisis lagi' : 'Mulai deteksi'}
          </button>
        </div>
      )}
    </div>
  )
}

export default RecommendationPage
