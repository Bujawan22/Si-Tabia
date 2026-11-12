import { useEffect, useRef, useState } from 'react'
import './App.css'
import Footer from './components/Footer.jsx'
import Header from './components/Header.jsx'
import AboutPage from './pages/AboutPage.jsx'
import DetectPage from './pages/DetectPage.jsx'
import HomePage from './pages/HomePage.jsx'
import RecommendationPage from './pages/RecommendationPage.jsx'
import ResultsPage from './pages/ResultsPage.jsx'
import { getHealth, predictLeaf } from './services/api.js'

function getRoute() {
  const route = window.location.hash.replace(/^#\/?/, '')
  return ['detect', 'results', 'recommendation', 'about'].includes(route)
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
      navigate('results')
    } catch (error) {
      setRequestStatus(error.message || 'Analisis gagal. Silakan coba kembali.')
    } finally {
      setIsAnalyzing(false)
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
