import ArticleCard from './ArticleCard.jsx'
import { ARTICLES } from '../data/articles.js'

function ArticleHighlights({ onNavigate }) {
  const featuredArticles = ARTICLES.slice(0, 3)

  return (
    <section className="container article-highlights">
      <div className="article-section-heading">
        <div className="section-heading">
          <span className="eyebrow">Dari ruang belajar</span>
          <h2>Rawat cabai dengan pengetahuan yang tepat.</h2>
        </div>
        <a
          className="text-link"
          href="#/articles"
          onClick={() => onNavigate('articles')}
        >
          Lihat semua artikel <span aria-hidden="true">→</span>
        </a>
      </div>
      <div className="article-grid home-article-grid">
        {featuredArticles.map((article) => (
          <ArticleCard key={article.id} article={article} />
        ))}
      </div>
    </section>
  )
}

export default ArticleHighlights
