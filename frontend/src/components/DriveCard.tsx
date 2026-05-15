import type { Drive } from '../api'
import { useAuth } from '../context/AuthContext'
import StatusBadge from './StatusBadge'

interface Props {
  drive: Drive
  onMount: (id: number) => void
  onUnmount: (id: number) => void
  onDelete: (id: number) => void
}

export default function DriveCard({ drive, onMount, onUnmount, onDelete }: Props) {
  const { isAdmin } = useAuth()

  return (
    <div className="bg-white dark:bg-gray-800 rounded-lg shadow p-4 border border-gray-200 dark:border-gray-700">
      <div className="flex items-center justify-between mb-3">
        <h3 className="text-lg font-semibold text-gray-900 dark:text-gray-100">{drive.name}</h3>
        <StatusBadge status={drive.status} />
      </div>
      <dl className="space-y-1 text-sm text-gray-600 dark:text-gray-400">
        <div className="flex justify-between">
          <dt>Device:</dt>
          <dd className="font-mono dark:text-gray-300">{drive.device_path}</dd>
        </div>
        <div className="flex justify-between">
          <dt>Mount Point:</dt>
          <dd className="font-mono dark:text-gray-300">{drive.mount_point || '—'}</dd>
        </div>
        <div className="flex justify-between">
          <dt>FS Type:</dt>
          <dd className="dark:text-gray-300">{drive.filesystem_type || '—'}</dd>
        </div>
      </dl>
      {isAdmin && (
        <div className="mt-3 flex gap-2">
          {drive.status === 'unmounted' ? (
            <button
              onClick={() => onMount(drive.id)}
              className="px-3 py-1.5 bg-blue-600 text-white text-sm rounded hover:bg-blue-700"
            >
              Mount
            </button>
          ) : (
            <button
              onClick={() => onUnmount(drive.id)}
              className="px-3 py-1.5 bg-yellow-600 text-white text-sm rounded hover:bg-yellow-700"
            >
              Unmount
            </button>
          )}
          <button
            onClick={() => onDelete(drive.id)}
            className="px-3 py-1.5 bg-red-600 text-white text-sm rounded hover:bg-red-700"
          >
            Delete
          </button>
        </div>
      )}
    </div>
  )
}
