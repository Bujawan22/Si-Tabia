import { useEffect, useRef, useState } from 'react'
import './App.css'
import Footer from './components/Footer.jsx'
import Header from './components/Header.jsx'
import AboutPage from './pages/AboutPage.jsx'
import ArticleDetailPage from './pages/ArticleDetailPage.jsx'
import ArticlesPage from './pages/ArticlesPage.jsx'
import DetectPage from './pages/DetectPage.jsx'
import HomePage from './pages/HomePage.jsx'
import RecommendationPage from './pages/RecommendationPage.jsx'
import ResultsPage from './pages/ResultsPage.jsx'
import ScanHistoryPage from './pages/ScanHistoryPage.jsx'
import { getHealth, predictLeaf } from './services/api.js'
import {
  clearScanHistory,
  createScanRecord,
  deleteScanRecord,
  getScanHistory,
  saveScanRecord,
} from './services/scanHistory.js'
import { ARTICLES } from './data/articles.js'

function getRoute() {
  const route = window.location.hash.replace(/^#\/?/, '')
  return route.startsWith('article/') || ['detect', 'results', 'recommendation', 'about', 'articles', 'history'].includes(route)
    ? route
    : 'home'
}

function App() {
  const [route, setRoute] = useState(getRoute)
  const [health, setHealth] = useState('checking')
  const [file, setFile] = useState(null)
  const [previewUrl, setPreviewUrl] = useState('')
  const previewUrlRef = useRef('')
  const [prediction, setPrediction] = useState(null)
  const [requestStatus, setRequestStatus] = useState('')
  const [isAnalyzing, setIsAnalyzing] = useState(false)
  const [scanHistory, setScanHistory] = useState([])
  const [historyError, setHistoryError] = useState('')
  const [historyNotice, setHistoryNotice] = useState('')

  useEffect(() => {
    const syncRoute = () => setRoute(getRoute())
    window.addEventListener('hashchange', syncRoute)
    return () => window.removeEventListener('hashchange', syncRoute)
  }, [])

  useEffect(() => {
    let active = true
    getHealth()
      .then(() => active && setHealth('online'))
      .catch(() => active && setHealth('offline'))
    return () => {
      active = false
    }
  }, [])

  useEffect(() => {
    let active = true
    getScanHistory()
      .then((records) => active && setScanHistory(records))
      .catch((error) => active && setHistoryError(`Riwayat tidak dapat dimuat: ${error.message}`))
    return () => {
      active = false
    }
  }, [])

  useEffect(() => () => {
    if (previewUrlRef.current) URL.revokeObjectURL(previewUrlRef.current)
  }, [])

  function navigate(nextRoute) {
    window.location.hash = nextRoute === 'home' ? '#/' : `#/${nextRoute}`
    window.scrollTo({ top: 0, behavior: 'smooth' })
  }

  function selectFile(nextFile) {
    if (previewUrlRef.current) URL.revokeObjectURL(previewUrlRef.current)
    previewUrlRef.current = nextFile ? URL.createObjectURL(nextFile) : ''
    setPreviewUrl(previewUrlRef.current)
    setRequestStatus('')
    setHistoryNotice('')
    setPrediction(null)
    setFile(nextFile)
  }

  async function analyzeImage() {
    if (!file || isAnalyzing) return
    setRequestStatus('')
    setIsAnalyzing(true)
    try {
      const result = await predictLeaf(file)
      setPrediction(result)
      setHealth('online')
      try {
        const record = await createScanRecord(file, result)
        await saveScanRecord(record)
        setScanHistory(await getScanHistory())
        setHistoryError('')
      } catch (error) {
        setHistoryNotice(`Analisis berhasil, tetapi riwayat tidak dapat disimpan: ${error.message}`)
      }
      navigate('results')
    } catch (error) {
      setRequestStatus(error.message || 'Analisis gagal. Silakan coba kembali.')
    } finally {
      setIsAnalyzing(false)
    }
  }

  function openHistoryRecord(record) {
    if (previewUrlRef.current) URL.revokeObjectURL(previewUrlRef.current)
    previewUrlRef.current = ''
    setFile(null)
    setPreviewUrl(record.image)
    setPrediction(record.result)
    setRequestStatus('')
    setHistoryNotice('')
    navigate('results')
  }

  async function removeHistoryRecord(id) {
    try {
      await deleteScanRecord(id)
      setScanHistory((records) => records.filter((record) => record.id !== id))
      setHistoryError('')
    } catch (error) {
      setHistoryError(`Riwayat gagal dihapus: ${error.message}`)
    }
  }

  async function removeAllHistory() {
    if (!window.confirm('Hapus semua riwayat pemindaian dari browser ini?')) return
    try {
      await clearScanHistory()
      setScanHistory([])
      setHistoryError('')
    } catch (error) {
      setHistoryError(`Riwayat gagal dihapus: ${error.message}`)
    }
  }

  const hasRecommendation = prediction?.recommendation

  return (
    <div className="site-shell">
      <Header
        activeRoute={route}
        health={health}
        onNavigate={navigate}
      />
      <main>
        {route === 'home' && <HomePage onNavigate={navigate} />}
        {route === 'articles' && <ArticlesPage />}
        {route === 'history' && (
          <ScanHistoryPage
            records={scanHistory}
            error={historyError}
            onNavigate={navigate}
            onOpenRecord={openHistoryRecord}
            onDeleteRecord={removeHistoryRecord}
            onClearHistory={removeAllHistory}
          />
        )}
        {route.startsWith('article/') && (
          <ArticleDetailPage
            article={ARTICLES.find((article) => article.slug === route.slice('article/'.length))}
            onNavigate={navigate}
          />
        )}
        {route === 'detect' && (
          <DetectPage
            file={file}
            previewUrl={previewUrl}
            error={requestStatus}
            isAnalyzing={isAnalyzing}
            onSelectFile={selectFile}
            onAnalyze={analyzeImage}
          />
        )}
        {route === 'results' && (
          <ResultsPage
            result={prediction}
            imageUrl={previewUrl}
            requestStatus={requestStatus}
            historyNotice={historyNotice}
            onNavigate={navigate}
          />
        )}
        {route === 'recommendation' && (
          <RecommendationPage
            recommendation={hasRecommendation}
            gptUnavailable={prediction?.status === 'gpt_unavailable'}
            onNavigate={navigate}
          />
        )}
        {route === 'about' && <AboutPage onNavigate={navigate} />}
      </main>
      <Footer onNavigate={navigate} />
    </div>
  )
}

export default App
