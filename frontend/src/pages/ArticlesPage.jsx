import { useMemo, useState } from 'react'
import ArticleCard from '../components/ArticleCard.jsx'
import { ARTICLE_CATEGORIES, ARTICLES } from '../data/articles.js'

function ArticlesPage() {
  const [category, setCategory] = useState('Semua')
  const [search, setSearch] = useState('')

  const filteredArticles = useMemo(() => {
    const query = search.trim().toLocaleLowerCase('id-ID')
    return ARTICLES.filter((article) => {
      const inCategory = category === 'Semua' || article.category === category
      const searchableText = [
        article.title,
        article.excerpt,
        article.category,
        ...(article.tags || []),
      ].join(' ').toLocaleLowerCase('id-ID')
      return inCategory && (!query || searchableText.includes(query))
    })
  }, [category, search])

  return (
    <div className="container page-wrap articles-page">
      <header className="page-heading">
        <span className="eyebrow">Ruang belajar SiTAbia</span>
        <h1>Catatan kecil untuk merawat cabai.</h1>
        <p>
          Panduan praktis seputar budidaya, perawatan, dan pengamatan tanaman
          cabai. Pilih topik yang ingin Anda pelajari.
        </p>
      </header>

      <div className="articles-toolbar">
        <div className="article-filters" aria-label="Filter kategori artikel">
          {ARTICLE_CATEGORIES.map((item) => (
            <button
              key={item}
              className={`article-filter${category === item ? ' is-active' : ''}`}
              type="button"
              aria-pressed={category === item}
              onClick={() => setCategory(item)}
            >
              {item}
            </button>
          ))}
        </div>
        <label className="article-search">
          <span className="visually-hidden">Cari artikel</span>
          <svg viewBox="0 0 20 20" fill="none" aria-hidden="true">
            <circle cx="8.8" cy="8.8" r="5.8" stroke="currentColor" strokeWidth="1.5" />
            <path d="m13.2 13.2 4 4" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" />
          </svg>
          <input
            type="search"
            value={search}
            placeholder="Cari artikel"
            onChange={(event) => setSearch(event.target.value)}
          />
        </label>
      </div>

      <p className="article-result-count" aria-live="polite">
        {filteredArticles.length} artikel
        {category !== 'Semua' ? ` · ${category}` : ''}
      </p>
      {filteredArticles.length ? (
        <div className="article-grid">
          {filteredArticles.map((article, index) => (
            <ArticleCard
              key={article.id}
              article={article}
              featured={index === 0 && category === 'Semua' && !search}
            />
          ))}
        </div>
      ) : (
        <div className="article-empty">
          <h2>Artikel belum ditemukan</h2>
          <p>Coba kata kunci lain atau pilih kategori yang berbeda.</p>
          <button
            className="button button-secondary button-small"
            type="button"
            onClick={() => {
              setSearch('')
              setCategory('Semua')
            }}
          >
            Hapus filter
          </button>
        </div>
      )}
    </div>
  )
}

export default ArticlesPage
