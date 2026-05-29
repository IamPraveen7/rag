/**
 * Thin fetch wrapper that injects the Bearer token on every request.
 * Import this instead of raw `fetch` so auth never has to be wired manually.
 *
 * Usage:
 *   import { apiFetch } from '../api'
 *   const res = await apiFetch('/api/documents', {}, token)
 */
export function apiFetch(url, options = {}, token = null) {
  const headers = { ...(options.headers ?? {}) }
  const BASE_URL = import.meta.env.VITE_API_URL || ""
  if (token) headers['Authorization'] = `Bearer ${token}`
  return fetch('${BASE_URL}${url}', { ...options, headers })
}