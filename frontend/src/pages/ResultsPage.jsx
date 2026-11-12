import PredictionResult from '../components/PredictionResult.jsx'
import ProbabilityChart from '../components/ProbabilityChart.jsx'

function ResultsPage({ result, imageUrl, requestStatus, historyNotice, onNavigate }) {
  return (
    <div className="container page-wrap">
      <div className="result-topline">
        <header className="page-heading result-page-heading">
          <span className="eyebrow">Hasil analisis</span>
          <h1>Gambaran kondisi dari foto Anda.</h1>
        </header>
        <button className="button button-secondary button-small" type="button" onClick={() => onNavigate('detect')}>
          Analisis ulang
        </button>
      </div>
      {requestStatus && <p className="error-message" role="alert">{requestStatus}</p>}
      {historyNotice && <p className="history-notice" role="status">{historyNotice}</p>}
      {result ? (
        <>
          <div className="result-layout">
            {imageUrl && <img className="result-photo" src={imageUrl} alt="Daun yang dianalisis" />}
            <div className="result-copy">
              <PredictionResult result={result} />
              {result.recommendation && (
                <div className="result-actions">
                  <button
                    className="button button-primary"
                    type="button"
                    onClick={() => onNavigate('recommendation')}
                  >
                    Lihat rekomendasi <span aria-hidden="true">→</span>
                  </button>
                </div>
              )}
            </div>
          </div>
          <ProbabilityChart probabilities={result.prediction.probabilities} />
        </>
      ) : (
        <div className="empty-state">
          <p>Belum ada hasil analisis. Pilih foto daun cabai untuk memulai.</p>
          <button className="button button-primary" type="button" onClick={() => onNavigate('detect')}>
            Pilih foto
          </button>
        </div>
      )}
    </div>
  )
}

export default ResultsPage
