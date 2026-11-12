import { useState } from 'react'

const links = [
  { route: 'home', label: 'Beranda' },
  { route: 'detect', label: 'Deteksi' },
  { route: 'history', label: 'Riwayat' },
  { route: 'articles', label: 'Artikel' },
  { route: 'about', label: 'Tentang' },
]

function Brand({ onNavigate }) {
  return (
    <a
      className="brand"
      href="#/"
      onClick={() => onNavigate('home')}
      aria-label="SiTAbia, kembali ke beranda"
    >
      <span className="brand-mark" aria-hidden="true">
        <svg viewBox="0 0 36 36" fill="none">
          <path
            d="M18 29.5V15.8"
            stroke="currentColor"
            strokeWidth="1.8"
            strokeLinecap="round"
          />
          <path
            d="M18 20.8c-5.9 0-9.2-3.1-9.2-8.1 5.7 0 9.2 2.8 9.2 8.1Z"
            fill="currentColor"
          />
          <path
            d="M18 16.8c.3-5.4 3.8-8.2 9.1-8.2 0 5.2-3.3 8.2-9.1 8.2Z"
            fill="currentColor"
            opacity=".68"
          />
          <path
            d="M12.5 29.5h11"
            stroke="currentColor"
            strokeWidth="1.8"
            strokeLinecap="round"
          />
        </svg>
      </span>
      <span className="brand-name">SiTAbia</span>
    </a>
  )
}

function Header({ activeRoute, health, onNavigate }) {
  const [menuOpen, setMenuOpen] = useState(false)

  function goTo(route) {
    setMenuOpen(false)
    onNavigate(route)
  }

  return (
    <header className="site-header">
      <div className="container header-inner">
        <Brand onNavigate={goTo} />
        <nav className={`main-nav${menuOpen ? ' is-open' : ''}`} aria-label="Navigasi utama">
          {links.map(({ route, label }) => (
            <a
              key={route}
              className={`nav-link${(activeRoute === route || (route === 'articles' && activeRoute.startsWith('article/'))) ? ' is-active' : ''}`}
              href={route === 'home' ? '#/' : `#/${route}`}
              aria-current={(activeRoute === route || (route === 'articles' && activeRoute.startsWith('article/'))) ? 'page' : undefined}
              onClick={() => goTo(route)}
            >
              {label}
            </a>
          ))}
        </nav>
        <div className="header-actions">
          <span className={`health-indicator is-${health}`} role="status">
            <span className="health-dot" />
            {health === 'checking' ? 'Memeriksa API' : health === 'online' ? 'API tersedia' : 'API offline'}
          </span>
          <a
            className="button button-primary button-small"
            href="#/detect"
            onClick={() => goTo('detect')}
          >
            Mulai deteksi
          </a>
          <button
            className="menu-toggle"
            type="button"
            aria-label={menuOpen ? 'Tutup menu' : 'Buka menu'}
            aria-expanded={menuOpen}
            onClick={() => setMenuOpen((open) => !open)}
          >
            <span className="menu-lines" />
          </button>
        </div>
      </div>
    </header>
  )
}

export default Header
