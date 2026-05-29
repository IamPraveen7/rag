export default function SourcesPanel({ sources, vectorSearchQuery }) {
  return (
    <div className="sources-panel">
      <div className="sources-header">
        <h2 className="sources-title">Sources</h2>

        {vectorSearchQuery && (
          <div className="refined-query">
            <span className="rq-label">VECTOR DB QUERY</span>
            <p className="rq-text">"{vectorSearchQuery}"</p>
          </div>
        )}
      </div>

      <div className="sources-list">
        {sources.length === 0 ? (
          <div className="sources-empty">
            <p>Select a response to view its sources</p>
          </div>
        ) : (
          sources.map((src, i) => (
            <div key={i} className="source-card">
              <div className="source-card-header">
                <span className="source-index">{String(i + 1).padStart(2, '0')}</span>
                <div className="source-meta">
                  {/* file_name comes directly from os.path.basename in search.py */}
                  <span className="source-file" title={src.source}>
                    {src.file_name}
                  </span>
                  {src.page != null && (
                    <span className="source-page">Page {src.page + 1}</span>
                  )}
                </div>
              </div>
              <p className="source-excerpt">{src.content}</p>
            </div>
          ))
        )}
      </div>
    </div>
  )
}
