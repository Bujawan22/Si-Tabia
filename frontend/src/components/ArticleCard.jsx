import { formatArticleDate } from '../data/articles.js'

function ArticleCard({ article, featured = false }) {
  return (
    <article className={`article-card${featured ? ' article-card-featured' : ''}`}>
      <a
        className="article-card-image-link"
        href={`#/article/${article.slug}`}
        aria-label={`Baca artikel: ${article.title}`}
      >
        <img
          className="article-card-image"
          src={article.coverImage}
          alt={article.coverImageAlt}
          loading="lazy"
        />
      </a>
      <div className="article-card-content">
        <div className="article-meta">
          <span>{article.category}</span>
          <span>{article.readTime}</span>
        </div>
        <h3>
          <a href={`#/article/${article.slug}`}>{article.title}</a>
        </h3>
        <p>{article.excerpt}</p>
        <div className="article-card-bottom">
          <time dateTime={article.date}>{formatArticleDate(article.date)}</time>
          <a href={`#/article/${article.slug}`} className="article-read-link">
            Baca artikel <span aria-hidden="true">→</span>
          </a>
        </div>
      </div>
    </article>
  )
}

export default ArticleCard
