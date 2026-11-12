function LoadingState({ label = 'Menganalisis gambar' }) {
  return (
    <span className="loading-state" role="status" aria-live="polite">
      <span className="spinner" aria-hidden="true" />
      {label}
    </span>
  )
}

export default LoadingState
