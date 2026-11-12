function ArticleImageAttribution({ attribution }) {
  return (
    <span className="article-image-attribution">
      Foto:{' '}
      <a href={attribution.sourceUrl} target="_blank" rel="noreferrer">
        {attribution.author}, “{attribution.title}”
      </a>
      {' · '}
      <a href={attribution.licenseUrl} target="_blank" rel="noreferrer">
        {attribution.license}
      </a>
      {' · dioptimalkan ke WebP'}
    </span>
  )
}

export default ArticleImageAttribution
