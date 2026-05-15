import { getStoredToken } from './auth'

const BASE = '/api'

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const headers: Record<string, string> = { 'Content-Type': 'application/json' }
  const token = getStoredToken()
  if (token) headers['Authorization'] = `Bearer ${token}`

  const res = await fetch(`${BASE}${path}`, {
    headers,
    ...options,
  })
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }))
    throw new Error(err.detail || 'Request failed')
  }
  if (res.status === 204) return undefined as T
  return res.json()
}

async function requestBlob(path: string): Promise<Blob> {
  const token = getStoredToken()
  const headers: Record<string, string> = {}
  if (token) headers['Authorization'] = `Bearer ${token}`

  const res = await fetch(`${BASE}${path}`, { headers })
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }))
    throw new Error(err.detail || 'Request failed')
  }
  return res.blob()
}

async function requestUpload(path: string, file: File): Promise<unknown> {
  const token = getStoredToken()
  const headers: Record<string, string> = {}
  if (token) headers['Authorization'] = `Bearer ${token}`

  const form = new FormData()
  form.append('file', file)

  const res = await fetch(`${BASE}${path}`, {
    method: 'POST',
    headers,
    body: form,
  })
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }))
    throw new Error(err.detail || 'Request failed')
  }
  return res.json()
}

export interface Drive {
  id: number
  device_path: string
  mount_point: string | null
  filesystem_type: string | null
  name: string
  status: string
  options: string | null
  created_at: string
  updated_at: string
}

export interface DriveCreate {
  device_path: string
  name: string
  filesystem_type?: string
  mount_point?: string
  options?: string
}

export interface NfsShare {
  id: number
  name: string
  path: string
  drive_id: number
  client_spec: string
  options: string | null
  enabled: boolean
  created_at: string
  updated_at: string
}

export interface NfsShareCreate {
  name: string
  path: string
  drive_id: number
  client_spec?: string
  options?: string
  enabled?: boolean
}

export interface AvailableDevice {
  device_path: string
  size: string
  filesystem_type: string
  mount_point: string
}

export interface SystemStatus {
  hostname: string
  kernel: string
  os: string
  uptime_seconds: number
  disks: {
    device: string
    mount_point: string
    total_gb: number
    used_gb: number
    free_gb: number
    use_percent: number
  }[]
  services: {
    name: string
    active: boolean
  }[]
  drive_temps: {
    device_path: string
    name: string
    temperature_c: number | null
  }[]
  drive_usage: {
    device_path: string
    name: string
    mount_point: string | null
    total_gb: number | null
    used_gb: number | null
    free_gb: number | null
    use_percent: number | null
  }[]
}

export interface SmartDriveInfo {
  device_path: string
  name: string
  model: string | null
  serial: string | null
  firmware: string | null
  health_status: string | null
  temperature_c: number | null
  power_on_hours: number | null
  error: string | null
}

export const api = {
  drives: {
    list: () => request<Drive[]>('/drives/'),
    get: (id: number) => request<Drive>(`/drives/${id}`),
    create: (data: DriveCreate) =>
      request<Drive>('/drives/', { method: 'POST', body: JSON.stringify(data) }),
    mount: (id: number) =>
      request<Drive>(`/drives/${id}/mount`, { method: 'POST' }),
    unmount: (id: number) =>
      request<Drive>(`/drives/${id}/unmount`, { method: 'POST' }),
    delete: (id: number) =>
      request<void>(`/drives/${id}`, { method: 'DELETE' }),
    available: () =>
      request<{ devices: AvailableDevice[] }>('/drives/available'),
  },
  nfsShares: {
    list: () => request<NfsShare[]>('/shares/nfs/'),
    get: (id: number) => request<NfsShare>(`/shares/nfs/${id}`),
    create: (data: NfsShareCreate) =>
      request<NfsShare>('/shares/nfs/', { method: 'POST', body: JSON.stringify(data) }),
    update: (id: number, data: Partial<NfsShareCreate>) =>
      request<NfsShare>(`/shares/nfs/${id}`, { method: 'PATCH', body: JSON.stringify(data) }),
    delete: (id: number) =>
      request<void>(`/shares/nfs/${id}`, { method: 'DELETE' }),
    refresh: () =>
      request<{ status: string; message: string }>('/shares/nfs/refresh', { method: 'POST' }),
  },
  system: {
    status: () => request<SystemStatus>('/system/status'),
  },
  smart: {
    list: () => request<{ drives: SmartDriveInfo[] }>('/smart/'),
  },
  backup: {
    export: () => requestBlob('/backup/export'),
    restore: (file: File) => requestUpload('/backup/restore', file) as Promise<{ restored_db: boolean; restored_config: boolean; message: string }>,
  },
}
