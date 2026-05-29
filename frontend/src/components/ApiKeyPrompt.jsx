import { useState } from 'react'
import { useAuth } from '../context/AuthContext'

/**
 * Full-screen prompt shown when the user has no Groq API key saved,
 * or when they click "Update API Key" after a quota/auth error.
 *
 * Props:
 *   onDismiss – called after a successful save (optional, for update modal mode)
 */
export default function ApiKeyPrompt({ onDismiss }) {
  const { saveApiKey, logout } = useAuth()
  const [key, setKey]       = useState('')
  const [error, setError]   = useState('')
  const [saving, setSaving] = useState(false)

  async function handleSave() {
    if (!key.trim()) { setError('Please enter your API key.'); return }
    setSaving(true)
    setError('')
    try {
      await saveApiKey(key.trim())
      onDismiss?.()
    } catch (e) {
      setError(e.message)
    } finally {
      setSaving(false)
    }
  }

  function handleKey(e) { if (e.key === 'Enter') handleSave() }

  return (
    <div className="apikey-overlay">
      <div className="apikey-card">
        <div className="apikey-icon">🔑</div>
        <h2 className="apikey-title">Enter your Groq API Key</h2>
        <p className="apikey-desc">
          This app uses Groq to run the LLM. Your key is stored securely on the
          server and never shared.{' '}
          <a href="https://console.groq.com/keys" target="_blank" rel="noreferrer">
            Get a free key →
          </a>
        </p>

        <input
          className="apikey-input"
          type="password"
          placeholder="gsk_..."
          value={key}
          onChange={e => setKey(e.target.value)}
          onKeyDown={handleKey}
          autoFocus
        />

        {error && <p className="apikey-error">{error}</p>}

        <button
          className="apikey-btn"
          onClick={handleSave}
          disabled={saving}
        >
          {saving ? 'Saving…' : 'Save & Continue'}
        </button>

        {/* Only show logout if this is the initial gate (no onDismiss) */}
        {!onDismiss && (
          <button className="apikey-logout" onClick={logout}>
            Sign out
          </button>
        )}
      </div>
    </div>
  )
}
