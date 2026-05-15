import { useState, useEffect } from 'react'
import { useAuth } from '../context/AuthContext'
import { useAppState } from '../context/AppContext'
import { api, type AvailableDevice, type DriveCreate } from '../api'
import DriveCard from '../components/DriveCard'

export default function Drives() {
  const { isAdmin } = useAuth()
  const { drives, refresh } = useAppState()
  const [available, setAvailable] = useState<AvailableDevice[]>([])
  const [showForm, setShowForm] = useState(false)
  const [form, setForm] = useState<DriveCreate>({ device_path: '', name: '' })
  const [error, setError] = useState('')

  useEffect(() => {
    api.drives.available().then(r => setAvailable(r.devices)).catch(() => {})
  }, [])

  async function handleMount(id: number) {
    try {
      await api.drives.mount(id)
      await refresh()
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : 'Mount failed')
    }
  }

  async function handleUnmount(id: number) {
    try {
      await api.drives.unmount(id)
      await refresh()
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : 'Unmount failed')
    }
  }

  async function handleDelete(id: number) {
    try {
      await api.drives.delete(id)
      await refresh()
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : 'Delete failed')
    }
  }

  async function handleCreate(e: React.FormEvent) {
    e.preventDefault()
    setError('')
    try {
      await api.drives.create(form)
      setShowForm(false)
      setForm({ device_path: '', name: '' })
      await refresh()
      const r = await api.drives.available()
      setAvailable(r.devices)
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : 'Create failed')
    }
  }

  return (
    <div>
      <div className="flex items-center justify-between mb-6">
        <h2 className="text-2xl font-bold text-gray-900 dark:text-gray-100">Drives</h2>
        {isAdmin && (
          <button
            onClick={() => setShowForm(!showForm)}
            className="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 text-sm"
          >
            {showForm ? 'Cancel' : 'Add Drive'}
          </button>
        )}
      </div>

      {error && (
        <div className="mb-4 p-3 bg-red-100 text-red-700 rounded-lg text-sm">{error}</div>
      )}

      {isAdmin && showForm && (
        <form onSubmit={handleCreate} className="bg-white dark:bg-gray-800 rounded-lg shadow p-4 border border-gray-200 dark:border-gray-700 mb-6">
          <h3 className="font-semibold text-gray-900 dark:text-gray-100 mb-3">Add New Drive</h3>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mb-4">
            <div>
              <label className="block text-sm text-gray-600 mb-1">Device Path</label>
              <select
                value={form.device_path}
                onChange={e => {
                  const dev = available.find(d => d.device_path === e.target.value)
                  setForm({
                    device_path: e.target.value,
                    name: dev ? dev.device_path.replace('/dev/', '') : '',
                    filesystem_type: dev?.filesystem_type || undefined,
                  })
                }}
                className="w-full border border-gray-300 rounded px-3 py-2 text-sm"
              >
                <option value="">Select device...</option>
                {available.map(d => (
                  <option key={d.device_path} value={d.device_path}>
                    {d.device_path} ({d.size}{d.filesystem_type ? `, ${d.filesystem_type}` : ''})
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-sm text-gray-600 mb-1">Name</label>
              <input
                type="text"
                value={form.name}
                onChange={e => setForm({ ...form, name: e.target.value })}
                className="w-full border border-gray-300 rounded px-3 py-2 text-sm"
                required
              />
            </div>
            <div>
              <label className="block text-sm text-gray-600 mb-1">Filesystem Type (optional)</label>
              <input
                type="text"
                value={form.filesystem_type || ''}
                onChange={e => setForm({ ...form, filesystem_type: e.target.value || undefined })}
                className="w-full border border-gray-300 rounded px-3 py-2 text-sm"
                placeholder="e.g. ext4"
              />
            </div>
            <div>
              <label className="block text-sm text-gray-600 mb-1">Mount Point (optional)</label>
              <input
                type="text"
                value={form.mount_point || ''}
                onChange={e => setForm({ ...form, mount_point: e.target.value || undefined })}
                className="w-full border border-gray-300 rounded px-3 py-2 text-sm"
                placeholder={`/mnt/open_nas/... (default)`}
              />
            </div>
          </div>
          <button type="submit" className="px-4 py-2 bg-green-600 text-white rounded-lg hover:bg-green-700 text-sm">
            Create Drive
          </button>
        </form>
      )}

      {drives.length === 0 ? (
        <p className="text-gray-500">No drives configured yet.</p>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {drives.map(d => (
            <DriveCard
              key={d.id}
              drive={d}
              onMount={handleMount}
              onUnmount={handleUnmount}
              onDelete={handleDelete}
            />
          ))}
        </div>
      )}
    </div>
  )
}
