import { formatArticleDate } from '../data/articles.js'
import ArticleImageAttribution from '../components/ArticleImageAttribution.jsx'

function ArticleDetailPage({ article, onNavigate }) {
  if (!article) {
    return (
      <div className="container page-wrap">
        <div className="article-empty">
          <span className="eyebrow">Artikel tidak ditemukan</span>
          <h1>Halaman yang Anda cari tidak tersedia.</h1>
          <button className="button button-primary" type="button" onClick={() => onNavigate('articles')}>
            Kembali ke artikel
          </button>
        </div>
      </div>
    )
  }

  return (
    <article className="container page-wrap article-detail">
      <a
        className="article-back-link"
        href="#/articles"
        onClick={() => onNavigate('articles')}
      >
        <span aria-hidden="true">←</span> Semua artikel
      </a>
      <header className="article-detail-header">
        <span className="eyebrow">{article.category}</span>
        <h1>{article.title}</h1>
        <p className="article-detail-excerpt">{article.excerpt}</p>
        <div className="article-detail-meta">
          <time dateTime={article.date}>{formatArticleDate(article.date)}</time>
          <span>{article.readTime} membaca</span>
        </div>
      </header>

      <figure className="article-cover">
        <img src={article.coverImage} alt={article.coverImageAlt} />
        <figcaption>
          <ArticleImageAttribution attribution={article.coverImageAttribution} />
        </figcaption>
      </figure>

      <div className="article-body">
        {article.content.map((section, index) => (
          <section className="article-body-section" key={`${article.id}-${section.heading}`}>
            <span className="article-section-number">{String(index + 1).padStart(2, '0')}</span>
            <div>
              <h2>{section.heading}</h2>
              {section.paragraphs?.map((paragraph, paragraphIndex) => (
                <p key={`${index}-${paragraphIndex}`}>{paragraph}</p>
              ))}
            </div>
          </section>
        ))}
        {article.closing && (
          <section className="article-closing">
            <span className="eyebrow">Sebagai penutup</span>
            <p>{article.closing}</p>
          </section>
        )}
        {article.tags?.length > 0 && (
          <div className="article-tags" aria-label="Topik artikel">
            {article.tags.map((tag) => <span key={tag}>#{tag}</span>)}
          </div>
        )}
      </div>

      <div className="article-detail-footer">
        <p>Semoga bermanfaat untuk pengamatan dan perawatan tanaman cabai Anda.</p>
        <button className="button button-secondary button-small" type="button" onClick={() => onNavigate('articles')}>
          Jelajahi artikel lain
        </button>
      </div>
    </article>
  )
}

export default ArticleDetailPage
