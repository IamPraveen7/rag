import { useState } from 'react'
import { useAuth } from '../context/AuthContext'

export default function AuthPage() {
  const { login, register } = useAuth()
  const [mode,         setMode]        = useState('login')
  const [username,     setUsername]    = useState('')
  const [password,     setPassword]    = useState('')
  const [error,        setError]       = useState(null)
  const [loading,      setLoading]     = useState(false)
  const [showPassword, setShowPassword] = useState(false)

  const switchMode = (m) => { setMode(m); setError(null) }

  const handleSubmit = async () => {
    if (!username.trim() || !password.trim()) {
      setError('Please fill in all fields.')
      return
    }
    setLoading(true)
    setError(null)
    try {
      if (mode === 'login') await login(username.trim().toLowerCase(), password)
      else                  await register(username.trim().toLowerCase(), password)
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  const onKey = (e) => { if (e.key === 'Enter') handleSubmit() }

  return (
    <div className="auth-screen">
      <div className="auth-card">

        {/* Brand */}
        <div className="auth-brand">
          <span className="brand-icon">◈</span>
          <h1 className="brand-name">Research Intelligence</h1>
        </div>

        {/* Mode tabs */}
        <div className="auth-tabs">
          <button
            className={`auth-tab${mode === 'login' ? ' active' : ''}`}
            onClick={() => switchMode('login')}
          >Login</button>
          <button
            className={`auth-tab${mode === 'register' ? ' active' : ''}`}
            onClick={() => switchMode('register')}
          >Register</button>
        </div>

        {/* Fields */}
        <div className="auth-form">
          <div className="auth-field">
            <label className="auth-label">Username</label>
            <input
              className="auth-input"
              type="text"
              value={username}
              onChange={e => setUsername(e.target.value)}
              onKeyDown={onKey}
              placeholder="your_username"
              autoComplete="username"
              disabled={loading}
              autoFocus
            />
          </div>

          <div className="auth-field">
            <label className="auth-label">Password</label>
            <div className="auth-input-wrap">
              <input
                className="auth-input"
                type={showPassword ? 'text' : 'password'}
                value={password}
                onChange={e => setPassword(e.target.value)}
                onKeyDown={onKey}
                placeholder={mode === 'register' ? 'Min. 8 characters' : '••••••••'}
                autoComplete={mode === 'register' ? 'new-password' : 'current-password'}
                disabled={loading}
              />
              <button
                type="button"
                className="auth-eye"
                onClick={() => setShowPassword(v => !v)}
                tabIndex={-1}
                title={showPassword ? 'Hide password' : 'Show password'}
              >
                {showPassword ? '◐' : '○'}
              </button>
            </div>
          </div>

          {error && <p className="auth-error">{error}</p>}

          <button
            className={`auth-submit${loading ? ' loading' : ''}`}
            onClick={handleSubmit}
            disabled={loading}
          >
            {loading
              ? <span className="auth-spinner">◌</span>
              : mode === 'login' ? 'Sign In →' : 'Create Account →'
            }
          </button>
        </div>

        <p className="auth-footer">RAG · PDF · Groq</p>
      </div>
    </div>
  )
}
