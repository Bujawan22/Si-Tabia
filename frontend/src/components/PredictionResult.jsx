function PredictionResult({ result }) {
  const prediction = result?.prediction

  if (!prediction) {
    return (
      <div className="empty-state">
        <span className="eyebrow">Belum ada hasil</span>
        <p>Unggah foto daun cabai untuk melihat hasil analisis model.</p>
      </div>
    )
  }

  const confidence = Number(prediction.confidence_percent)

  return (
    <div className="result-summary">
      <p className="result-label">Hasil klasifikasi</p>
      <h2>{prediction.class_name}</h2>
      <p className="result-score">
        Skor model {Number.isFinite(confidence) ? `${confidence.toFixed(1)}%` : 'tidak tersedia'}
      </p>
      <p className="confidence-note">
        Skor ini adalah keluaran model yang belum dikalibrasi, bukan persentase kepastian diagnosis.
        Gunakan sebagai informasi awal dan periksa kondisi tanaman secara langsung.
      </p>
      {prediction.second_class && (
      <p className="result-secondary">
          Kelas berikutnya: <span>{prediction.second_class}</span>
          {Number.isFinite(Number(prediction.second_confidence_percent))
            ? ` · ${Number(prediction.second_confidence_percent).toFixed(1)}%`
            : ''}
        </p>
      )}
      {result.status === 'gpt_unavailable' && (
        <p className="analysis-notice" role="status">
          Klasifikasi berhasil, tetapi saran tambahan belum tersedia. Anda tetap dapat melihat skor model.
        </p>
      )}
    </div>
  )
}

export default PredictionResult
