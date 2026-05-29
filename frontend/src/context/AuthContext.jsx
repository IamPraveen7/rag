import { createContext, useContext, useState, useEffect } from 'react'

const AuthContext = createContext(null)

const TOKEN_KEY = 'rag_token'
const USER_KEY  = 'rag_user'

export function AuthProvider({ children }) {
  const [token, setToken] = useState(() => localStorage.getItem(TOKEN_KEY))
  const [user,  setUser]  = useState(() => {
    const raw = localStorage.getItem(USER_KEY)
    return raw ? JSON.parse(raw) : null
  })

  // Validate stored token on mount
  useEffect(() => {
    if (!token) return
    fetch('/api/auth/me', { headers: { Authorization: `Bearer ${token}` } })
      .then(r => r.ok ? r.json() : Promise.reject())
      .then(data => setUser(prev => ({ ...prev, has_api_key: data.has_api_key })))
      .catch(() => _clear())
  }, []) // eslint-disable-line react-hooks/exhaustive-deps

  function _persist(data) {
    const u = {
      user_id:     data.user_id,
      username:    data.username,
      has_api_key: data.has_api_key,
    }
    localStorage.setItem(TOKEN_KEY, data.access_token)
    localStorage.setItem(USER_KEY, JSON.stringify(u))
    setToken(data.access_token)
    setUser(u)
  }

  function _clear() {
    localStorage.removeItem(TOKEN_KEY)
    localStorage.removeItem(USER_KEY)
    setToken(null)
    setUser(null)
  }

  async function login(username, password) {
    const res = await fetch('/api/auth/login', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ username, password }),
    })
    const data = await res.json()
    if (!res.ok) throw new Error(data.detail ?? 'Login failed.')
    _persist(data)
  }

  async function register(username, password) {
    const res = await fetch('/api/auth/register', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ username, password }),
    })
    const data = await res.json()
    if (!res.ok) throw new Error(data.detail ?? 'Registration failed.')
    _persist(data)
  }

  async function saveApiKey(groq_api_key) {
    const res = await fetch('/api/auth/apikey', {
      method: 'PUT',
      headers: {
        'Content-Type': 'application/json',
        Authorization: `Bearer ${token}`,
      },
      body: JSON.stringify({ groq_api_key }),
    })
    if (!res.ok) {
      const data = await res.json().catch(() => ({}))
      throw new Error(data.detail ?? 'Failed to save API key.')
    }
    // Update local state so the prompt dismisses immediately
    setUser(prev => {
      const updated = { ...prev, has_api_key: true }
      localStorage.setItem(USER_KEY, JSON.stringify(updated))
      return updated
    })
  }

  function logout() { _clear() }

  return (
    <AuthContext.Provider value={{ token, user, login, register, logout, saveApiKey }}>
      {children}
    </AuthContext.Provider>
  )
}

export const useAuth = () => useContext(AuthContext)
