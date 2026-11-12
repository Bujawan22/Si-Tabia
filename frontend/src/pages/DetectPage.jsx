import UploadArea from '../components/UploadArea.jsx'

function DetectPage({ file, previewUrl, error, isAnalyzing, onSelectFile, onAnalyze }) {
  return (
    <div className="container page-wrap">
      <header className="page-heading">
        <span className="eyebrow">Analisis foto</span>
        <h1>Mulai dari daun yang ingin Anda periksa.</h1>
        <p>
          Unggah foto daun cabai untuk mendapatkan hasil klasifikasi awal.
          Gunakan gambar yang jelas dengan pencahayaan cukup.
        </p>
      </header>
      <div className="detect-layout">
        <UploadArea
          file={file}
          previewUrl={previewUrl}
          error={error}
          isAnalyzing={isAnalyzing}
          onSelectFile={onSelectFile}
          onAnalyze={onAnalyze}
        />
        <aside className="detect-aside">
          <h2>Untuk hasil foto yang lebih baik</h2>
          <ol className="guide-list">
            <li>
              <span className="guide-number">01</span>
              <div><strong>Fokus pada daun</strong><p>Pastikan daun terlihat jelas dan tidak terlalu jauh dari kamera.</p></div>
            </li>
            <li>
              <span className="guide-number">02</span>
              <div><strong>Gunakan cahaya cukup</strong><p>Hindari foto yang terlalu gelap, silau, atau buram.</p></div>
            </li>
            <li>
              <span className="guide-number">03</span>
              <div><strong>Periksa kondisi tanaman</strong><p>Hasil gambar adalah petunjuk awal, bukan diagnosis pasti.</p></div>
            </li>
          </ol>
        </aside>
      </div>
      {isAnalyzing && (
        <p className="analysis-notice" role="status" aria-live="polite">
          Foto sedang dianalisis. Proses dapat memerlukan waktu lebih lama jika saran tambahan diaktifkan.
        </p>
      )}
    </div>
  )
}

export default DetectPage
