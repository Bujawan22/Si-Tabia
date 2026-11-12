const dateFormatter = new Intl.DateTimeFormat('id-ID', {
  dateStyle: 'medium',
  timeStyle: 'short',
})

function ScanHistoryPage({
  records,
  error,
  onNavigate,
  onOpenRecord,
  onDeleteRecord,
  onClearHistory,
}) {
  return (
    <div className="container page-wrap scan-history-page">
      <header className="page-heading scan-history-heading">
        <span className="eyebrow">Deteksi tersimpan</span>
        <h1>Riwayat pemindaian</h1>
        <p>Hasil tersimpan di browser ini saja; maksimal 20 pemindaian terbaru.</p>
        {records.length > 0 && (
          <button
            className="button button-secondary button-small"
            type="button"
            onClick={onClearHistory}
          >
            Hapus semua riwayat
          </button>
        )}
      </header>

      {error && <p className="error-message" role="alert">{error}</p>}

      {records.length ? (
        <div className="scan-history-list">
          {records.map((record) => {
            const prediction = record.result.prediction
            return (
              <article className="scan-history-item" key={record.id}>
                <img
                  className="scan-history-image"
                  src={record.image}
                  alt={`Foto pemindaian: ${record.fileName}`}
                />
                <div className="scan-history-copy">
                  <time dateTime={record.createdAt}>
                    {dateFormatter.format(new Date(record.createdAt))}
                  </time>
                  <h2>{prediction.class_name}</h2>
                  <p>
                    Skor model: {Number(prediction.confidence_percent).toFixed(1)}%
                    <span aria-hidden="true"> · </span>
                    <span className="scan-history-filename" title={record.fileName}>
                      {record.fileName}
                    </span>
                  </p>
                </div>
                <div className="scan-history-actions">
                  <button
                    className="button button-primary button-small"
                    type="button"
                    onClick={() => onOpenRecord(record)}
                  >
                    Lihat hasil
                  </button>
                  <button
                    className="button button-secondary button-small"
                    type="button"
                    onClick={() => onDeleteRecord(record.id)}
                    aria-label={`Hapus riwayat ${record.fileName}`}
                  >
                    Hapus
                  </button>
                </div>
              </article>
            )
          })}
        </div>
      ) : (
        <div className="empty-state scan-history-empty">
          <p>Belum ada hasil pemindaian. Setelah analisis berhasil, hasilnya akan muncul di sini.</p>
          <button
            className="button button-primary"
            type="button"
            onClick={() => onNavigate('detect')}
          >
            Mulai deteksi
          </button>
        </div>
      )}
    </div>
  )
}

export default ScanHistoryPage
