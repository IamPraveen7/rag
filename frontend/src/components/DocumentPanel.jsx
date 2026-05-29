import { useState, useRef, useCallback } from 'react'
import { apiFetch } from '../api'

// ── Upload Zone ───────────────────────────────────────────────────────────────
function UploadZone({ onUploaded, token }) {
  const [isDragging,  setIsDragging]  = useState(false)
  const [isUploading, setIsUploading] = useState(false)
  const [uploadError, setUploadError] = useState(null)
  const inputRef = useRef(null)

  const uploadFiles = useCallback(async (files) => {
    const pdfs = Array.from(files).filter(f => f.name.toLowerCase().endsWith('.pdf'))
    if (pdfs.length === 0) {
      setUploadError('Only PDF files are supported.')
      return
    }
    setIsUploading(true)
    setUploadError(null)

    const form = new FormData()
    pdfs.forEach(f => form.append('files', f))

    try {
      const res = await apiFetch('/api/upload', { method: 'POST', body: form }, token)
      const data = await res.json()
      if (!res.ok) throw new Error(data.detail ?? res.statusText)

      // Refresh the document list from the server
      const listRes  = await apiFetch('/api/documents', {}, token)
      const listData = await listRes.json()
      onUploaded(listData.documents ?? [])
    } catch (err) {
      setUploadError(err.message)
    } finally {
      setIsUploading(false)
    }
  }, [onUploaded, token])

  const onDrop = (e) => {
    e.preventDefault()
    setIsDragging(false)
    uploadFiles(e.dataTransfer.files)
  }

  return (
    <div
      className={`upload-zone${isDragging ? ' dragging' : ''}${isUploading ? ' uploading' : ''}`}
      onDragOver={(e) => { e.preventDefault(); setIsDragging(true) }}
      onDragLeave={() => setIsDragging(false)}
      onDrop={onDrop}
      onClick={() => !isUploading && inputRef.current?.click()}
    >
      <input
        ref={inputRef}
        type="file"
        accept=".pdf"
        multiple
        style={{ display: 'none' }}
        onChange={(e) => uploadFiles(e.target.files)}
      />

      {isUploading ? (
        <>
          <span className="upload-icon spinning">◌</span>
          <p className="upload-label">Indexing documents…</p>
        </>
      ) : (
        <>
          <span className="upload-icon">⊕</span>
          <p className="upload-label">
            {isDragging ? 'Drop PDFs here' : 'Drop PDFs or click to upload'}
          </p>
        </>
      )}

      {uploadError && <p className="upload-error">{uploadError}</p>}
    </div>
  )
}

// ── Loaded Documents List ─────────────────────────────────────────────────────
function DocumentList({ documents, onDeleted, token }) {
  const [deletingFile, setDeletingFile] = useState(null)

  const handleDelete = async (filename) => {
    setDeletingFile(filename)
    try {
      await apiFetch(`/api/documents/${encodeURIComponent(filename)}`, { method: 'DELETE' }, token)
      const listRes  = await apiFetch('/api/documents', {}, token)
      const data     = await listRes.json()
      onDeleted(data.documents ?? [])
    } catch (err) {
      console.error('Delete failed:', err)
    } finally {
      setDeletingFile(null)
    }
  }

  if (documents.length === 0) return null

  return (
    <div className="doc-list">
      {documents.map((name) => (
        <div key={name} className="doc-item">
          <span className="doc-icon">▤</span>
          <span className="doc-name" title={name}>{name}</span>
          <button
            className="doc-delete"
            onClick={() => handleDelete(name)}
            disabled={deletingFile === name}
            title="Remove"
          >
            {deletingFile === name ? '◌' : '×'}
          </button>
        </div>
      ))}
    </div>
  )
}

// ── Source Cards ──────────────────────────────────────────────────────────────
function SourceCards({ sources, vectorSearchQuery }) {
  if (sources.length === 0) return null

  return (
    <div className="sources-block">
      <div className="sources-section-title">
        <span>Sources</span>
        <span className="source-count">{sources.length}</span>
      </div>

      {vectorSearchQuery && (
        <div className="refined-query">
          <span className="rq-label">VECTOR DB QUERY</span>
          <p className="rq-text">"{vectorSearchQuery}"</p>
        </div>
      )}

      <div className="source-cards-list">
        {sources.map((src, i) => (
          <div key={i} className="source-card">
            <div className="source-card-header">
              <span className="source-index">{String(i + 1).padStart(2, '0')}</span>
              <div className="source-meta">
                <span className="source-file" title={src.source}>{src.file_name}</span>
                {src.page != null && (
                  <span className="source-page">Page {src.page + 1}</span>
                )}
              </div>
            </div>
            <p className="source-excerpt">{src.content}</p>
          </div>
        ))}
      </div>
    </div>
  )
}

// ── Main Panel ────────────────────────────────────────────────────────────────
export default function DocumentPanel({ documents, sources, vectorSearchQuery, onUploaded, onDeleted, token }) {
  return (
    <div className="doc-panel">
      <div className="doc-panel-header">
        <h2 className="sources-title">Documents</h2>
      </div>

      <div className="doc-panel-body">
        <UploadZone onUploaded={onUploaded} token={token} />
        <DocumentList documents={documents} onDeleted={onDeleted} token={token} />

        {documents.length > 0 && sources.length === 0 && (
          <p className="sources-hint">Ask a question to see sources here</p>
        )}

        <SourceCards sources={sources} vectorSearchQuery={vectorSearchQuery} />
      </div>
    </div>
  )
}
