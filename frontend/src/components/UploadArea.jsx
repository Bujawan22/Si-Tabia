import { useRef, useState } from 'react'
import LoadingState from './LoadingState.jsx'

const MAX_FILE_SIZE = 10 * 1024 * 1024
const ACCEPTED_TYPES = ['image/jpeg', 'image/png', 'image/webp']

function formatBytes(bytes) {
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`
}

function UploadArea({ file, previewUrl, onSelectFile, onAnalyze, isAnalyzing, error }) {
  const inputRef = useRef(null)
  const [dragging, setDragging] = useState(false)
  const [validationError, setValidationError] = useState('')

  function chooseFile(nextFile) {
    if (!nextFile) return
    if (!ACCEPTED_TYPES.includes(nextFile.type)) {
      onSelectFile(null)
      setValidationError('Pilih gambar berformat JPG, PNG, atau WebP.')
      return
    }
    if (nextFile.size > MAX_FILE_SIZE) {
      onSelectFile(null)
      setValidationError('Ukuran gambar maksimal 10 MB.')
      return
    }
    setValidationError('')
    onSelectFile(nextFile)
  }

  function onDrop(event) {
    event.preventDefault()
    setDragging(false)
    chooseFile(event.dataTransfer.files?.[0])
  }

  return (
    <section className="upload-section" aria-label="Unggah foto daun">
      {file && previewUrl ? (
        <div className="preview-area">
          <img className="preview-image" src={previewUrl} alt="Pratinjau gambar yang akan dianalisis" />
          <div className="preview-meta">
            <p title={file.name}>{file.name}</p>
            <span>{formatBytes(file.size)}</span>
          </div>
        </div>
      ) : (
        <div
          className={`upload-dropzone${dragging ? ' is-dragging' : ''}`}
          onDragEnter={(event) => {
            event.preventDefault()
            setDragging(true)
          }}
          onDragOver={(event) => event.preventDefault()}
          onDragLeave={(event) => {
            if (!event.currentTarget.contains(event.relatedTarget)) setDragging(false)
          }}
          onDrop={onDrop}
        >
          <span className="upload-symbol" aria-hidden="true">
            <svg viewBox="0 0 24 24" fill="none">
              <path d="M12 16V4m0 0L7.5 8.5M12 4l4.5 4.5M4.5 15.5v3A1.5 1.5 0 0 0 6 20h12a1.5 1.5 0 0 0 1.5-1.5v-3" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round" />
            </svg>
          </span>
          <h2>Tambahkan foto daun cabai</h2>
          <p>Seret gambar ke sini, atau pilih dari perangkat Anda.</p>
          <button
            className="button button-secondary button-small"
            type="button"
            onClick={() => inputRef.current?.click()}
          >
            Pilih gambar
          </button>
          <span className="upload-help">JPG, PNG, atau WebP · Maksimal 10 MB</span>
        </div>
      )}
      <input
        ref={inputRef}
        className="file-input"
        type="file"
        accept="image/jpeg,image/png,image/webp"
        onChange={(event) => {
          chooseFile(event.target.files?.[0])
          event.target.value = ''
        }}
        aria-label="Pilih gambar daun cabai"
      />
      {(validationError || error) && (
        <p className="error-message" role="alert">{validationError || error}</p>
      )}
      {file && (
        <div className="analysis-actions">
          <button
            className="button button-primary"
            type="button"
            disabled={isAnalyzing}
            onClick={onAnalyze}
          >
            {isAnalyzing ? <LoadingState label="Menganalisis..." /> : 'Analisis gambar'}
          </button>
          <button
            className="button button-secondary"
            type="button"
            disabled={isAnalyzing}
            onClick={() => {
              setValidationError('')
              onSelectFile(null)
            }}
          >
            Ganti gambar
          </button>
        </div>
      )}
    </section>
  )
}

export default UploadArea
