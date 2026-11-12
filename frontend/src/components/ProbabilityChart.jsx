function ProbabilityChart({ probabilities }) {
  const entries = Object.entries(probabilities || {})
    .filter(([, value]) => Number.isFinite(Number(value)))
    .sort((a, b) => Number(b[1]) - Number(a[1]))
  const largest = entries[0]?.[1]

  if (!entries.length) return null

  return (
    <section className="chart-section" aria-labelledby="probability-title">
      <h3 id="probability-title">Probabilitas tiap kelas</h3>
      <p className="chart-intro">Perbandingan skor model untuk delapan kelas yang dikenali.</p>
      <div className="probability-list">
        {entries.map(([name, value]) => {
          const probability = Number(value)
          const percentage = Math.max(0, Math.min(100, probability * 100))
          return (
            <div className="probability-row" key={name}>
              <span className="probability-name">{name}</span>
              <span
                className="probability-track"
                role="img"
                aria-label={`${name}: ${percentage.toFixed(1)} persen`}
              >
                <span
                  className={`probability-fill${value === largest ? ' is-top' : ''}`}
                  style={{ width: `${percentage}%` }}
                />
              </span>
              <span className="probability-value">{percentage.toFixed(1)}%</span>
            </div>
          )
        })}
      </div>
    </section>
  )
}

export default ProbabilityChart
