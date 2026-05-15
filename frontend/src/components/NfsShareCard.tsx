import type { NfsShare } from '../api'
import { useAuth } from '../context/AuthContext'
import StatusBadge from './StatusBadge'

interface Props {
  share: NfsShare
  onToggle: (id: number, enabled: boolean) => void
  onDelete: (id: number) => void
}

export default function NfsShareCard({ share, onToggle, onDelete }: Props) {
  const { isAdmin } = useAuth()

  return (
    <div className="bg-white dark:bg-gray-800 rounded-lg shadow p-4 border border-gray-200 dark:border-gray-700">
      <div className="flex items-center justify-between mb-3">
        <h3 className="text-lg font-semibold text-gray-900 dark:text-gray-100">{share.name}</h3>
        <StatusBadge status={share.enabled} />
      </div>
      <dl className="space-y-1 text-sm text-gray-600 dark:text-gray-400">
        <div className="flex justify-between">
          <dt>Path:</dt>
          <dd className="font-mono dark:text-gray-300">{share.path}</dd>
        </div>
        <div className="flex justify-between">
          <dt>Client Spec:</dt>
          <dd className="font-mono text-xs dark:text-gray-300">{share.client_spec}</dd>
        </div>
        <div className="flex justify-between">
          <dt>Drive ID:</dt>
          <dd className="dark:text-gray-300">{share.drive_id}</dd>
        </div>
      </dl>
      {isAdmin && (
        <div className="mt-3 flex gap-2">
          <button
            onClick={() => onToggle(share.id, !share.enabled)}
            className={`px-3 py-1.5 text-sm rounded ${
              share.enabled
                ? 'bg-yellow-600 text-white hover:bg-yellow-700'
                : 'bg-green-600 text-white hover:bg-green-700'
            }`}
          >
            {share.enabled ? 'Disable' : 'Enable'}
          </button>
          <button
            onClick={() => onDelete(share.id)}
            className="px-3 py-1.5 bg-red-600 text-white text-sm rounded hover:bg-red-700"
          >
            Delete
          </button>
        </div>
      )}
    </div>
  )
}
