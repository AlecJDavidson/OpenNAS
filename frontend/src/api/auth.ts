const BASE = '/api/auth'
const USERS_BASE = '/api/users'

export interface LoginRequest {
  username: string
  password: string
}

export interface TokenResponse {
  access_token: string
  token_type: string
}

export interface UserInfo {
  id: number
  username: string
  role: string
  created_at: string
}

export interface UserCreate {
  username: string
  password: string
  role?: string
}

export interface UserUpdate {
  password?: string
  role?: string
}

const TOKEN_KEY = 'open_nas_token'

export function getStoredToken(): string | null {
  return localStorage.getItem(TOKEN_KEY)
}

export function storeToken(token: string): void {
  localStorage.setItem(TOKEN_KEY, token)
}

export function clearToken(): void {
  localStorage.removeItem(TOKEN_KEY)
}

export async function login(data: LoginRequest): Promise<TokenResponse> {
  const res = await fetch(`${BASE}/login`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
  })
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: 'Login failed' }))
    throw new Error(err.detail)
  }
  return res.json()
}

export async function getMe(token: string): Promise<UserInfo> {
  const res = await fetch(`${BASE}/me`, {
    headers: {
      'Content-Type': 'application/json',
      Authorization: `Bearer ${token}`,
    },
  })
  if (!res.ok) throw new Error('Unauthorized')
  return res.json()
}

function authHeaders(): HeadersInit {
  const token = getStoredToken()
  return {
    'Content-Type': 'application/json',
    ...(token ? { Authorization: `Bearer ${token}` } : {}),
  }
}

export async function listUsers(): Promise<UserInfo[]> {
  const res = await fetch(`${USERS_BASE}/`, { headers: authHeaders() })
  if (!res.ok) throw new Error('Failed to list users')
  return res.json()
}

export async function createUser(data: UserCreate): Promise<UserInfo> {
  const res = await fetch(`${USERS_BASE}/`, {
    method: 'POST',
    headers: authHeaders(),
    body: JSON.stringify(data),
  })
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: 'Create failed' }))
    throw new Error(err.detail)
  }
  return res.json()
}

export async function updateUser(id: number, data: UserUpdate): Promise<UserInfo> {
  const res = await fetch(`${USERS_BASE}/${id}`, {
    method: 'PATCH',
    headers: authHeaders(),
    body: JSON.stringify(data),
  })
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: 'Update failed' }))
    throw new Error(err.detail)
  }
  return res.json()
}

export async function deleteUser(id: number): Promise<void> {
  const res = await fetch(`${USERS_BASE}/${id}`, {
    method: 'DELETE',
    headers: authHeaders(),
  })
  if (!res.ok) throw new Error('Delete failed')
}
