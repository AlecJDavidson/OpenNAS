import { useState } from 'react'
import { useAuth } from '../context/AuthContext'
import { useAppState } from '../context/AppContext'
import { api, type NfsShareCreate } from '../api'
import NfsShareCard from '../components/NfsShareCard'

export default function NfsShares() {
  const { isAdmin } = useAuth()
  const { nfsShares, drives, refresh } = useAppState()
  const [showForm, setShowForm] = useState(false)
  const [form, setForm] = useState<NfsShareCreate>({
    name: '',
    path: '',
    drive_id: 0,
    client_spec: '*(rw,sync,no_subtree_check)',
  })
  const [error, setError] = useState('')
  const [refreshing, setRefreshing] = useState(false)

  async function handleRefresh() {
    setRefreshing(true)
    setError('')
    try {
      await api.nfsShares.refresh()
      await refresh()
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : 'Refresh failed')
    } finally {
      setRefreshing(false)
    }
  }

  async function handleToggle(id: number, enabled: boolean) {
    try {
      await api.nfsShares.update(id, { enabled })
      await refresh()
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : 'Update failed')
    }
  }

  async function handleDelete(id: number) {
    try {
      await api.nfsShares.delete(id)
      await refresh()
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : 'Delete failed')
    }
  }

  async function handleCreate(e: React.FormEvent) {
    e.preventDefault()
    setError('')
    if (!form.drive_id) {
      setError('Please select a drive')
      return
    }
    try {
      await api.nfsShares.create(form)
      setShowForm(false)
      setForm({ name: '', path: '', drive_id: 0, client_spec: '*(rw,sync,no_subtree_check)' })
      await refresh()
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : 'Create failed')
    }
  }

  const mountedDrives = drives.filter(d => d.status === 'mounted')

  return (
    <div>
      <div className="flex items-center justify-between mb-6">
        <h2 className="text-2xl font-bold text-gray-900 dark:text-gray-100">NFS Shares</h2>
        <div className="flex gap-2">
          {isAdmin && (
            <>
              <button
                onClick={handleRefresh}
                disabled={refreshing}
                className="px-4 py-2 bg-gray-600 text-white rounded-lg hover:bg-gray-700 disabled:opacity-50 text-sm"
              >
                {refreshing ? 'Refreshing...' : 'Refresh'}
              </button>
              <button
                onClick={() => setShowForm(!showForm)}
                className="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 text-sm"
              >
                {showForm ? 'Cancel' : 'Add Share'}
              </button>
            </>
          )}
        </div>
      </div>

      {error && (
        <div className="mb-4 p-3 bg-red-100 text-red-700 rounded-lg text-sm">{error}</div>
      )}

      {isAdmin && showForm && (
        <form onSubmit={handleCreate} className="bg-white dark:bg-gray-800 rounded-lg shadow p-4 border border-gray-200 dark:border-gray-700 mb-6">
          <h3 className="font-semibold text-gray-900 dark:text-gray-100 mb-3">Create NFS Share</h3>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mb-4">
            <div>
              <label className="block text-sm text-gray-600 mb-1">Share Name</label>
              <input
                type="text"
                value={form.name}
                onChange={e => setForm({ ...form, name: e.target.value })}
                className="w-full border border-gray-300 rounded px-3 py-2 text-sm"
                required
              />
            </div>
            <div>
              <label className="block text-sm text-gray-600 mb-1">Drive</label>
              <select
                value={form.drive_id}
                onChange={e => setForm({ ...form, drive_id: Number(e.target.value) })}
                className="w-full border border-gray-300 rounded px-3 py-2 text-sm"
              >
                <option value={0}>Select mounted drive...</option>
                {mountedDrives.map(d => (
                  <option key={d.id} value={d.id}>
                    {d.name} ({d.mount_point})
                  </option>
                ))}
              </select>
              {mountedDrives.length === 0 && (
                <p className="text-xs text-yellow-600 mt-1">No mounted drives available. Mount a drive first.</p>
              )}
            </div>
            <div>
              <label className="block text-sm text-gray-600 mb-1">Export Path</label>
              <input
                type="text"
                value={form.path}
                onChange={e => setForm({ ...form, path: e.target.value })}
                className="w-full border border-gray-300 rounded px-3 py-2 text-sm"
                placeholder="/mnt/open_nas/your-drive/sharedir"
                required
              />
            </div>
            <div>
              <label className="block text-sm text-gray-600 mb-1">Client Spec</label>
              <input
                type="text"
                value={form.client_spec || ''}
                onChange={e => setForm({ ...form, client_spec: e.target.value })}
                className="w-full border border-gray-300 rounded px-3 py-2 text-sm"
                placeholder="*(rw,sync,no_subtree_check)"
              />
            </div>
          </div>
          <button type="submit" className="px-4 py-2 bg-green-600 text-white rounded-lg hover:bg-green-700 text-sm">
            Create Share
          </button>
        </form>
      )}

      {nfsShares.length === 0 ? (
        <p className="text-gray-500">No NFS shares configured yet.</p>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {nfsShares.map(s => (
            <NfsShareCard
              key={s.id}
              share={s}
              onToggle={handleToggle}
              onDelete={handleDelete}
            />
          ))}
        </div>
      )}
    </div>
  )
}
