const COPYRIGHT_YEAR = new Date().getFullYear()

function Footer({ onNavigate }) {
  return (
    <footer className="site-footer">
      <div className="container footer-inner">
        <p className="footer-copy">© {COPYRIGHT_YEAR} SiTAbia. Hak cipta dilindungi.</p>
        <nav className="footer-links" aria-label="Navigasi footer">
          <a href="#/" onClick={() => onNavigate('home')}>Beranda</a>
          <a href="#/detect" onClick={() => onNavigate('detect')}>Deteksi</a>
          <a href="#/history" onClick={() => onNavigate('history')}>Riwayat</a>
          <a href="#/articles" onClick={() => onNavigate('articles')}>Artikel</a>
          <a href="#/about" onClick={() => onNavigate('about')}>Tentang</a>
        </nav>
      </div>
    </footer>
  )
}

export default Footer
