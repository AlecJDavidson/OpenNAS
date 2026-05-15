import { useState, useRef } from 'react'
import { api } from '../api'

export default function Backup() {
  const fileRef = useRef<HTMLInputElement>(null)
  const [exporting, setExporting] = useState(false)
  const [restoring, setRestoring] = useState(false)
  const [result, setResult] = useState<{ type: 'success' | 'error'; message: string } | null>(null)

  async function handleExport() {
    setExporting(true)
    setResult(null)
    try {
      const blob = await api.backup.export()
      const url = URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url
      const now = new Date()
      const ts =
        now.getFullYear().toString() +
        String(now.getMonth() + 1).padStart(2, '0') +
        String(now.getDate()).padStart(2, '0') +
        '_' +
        String(now.getHours()).padStart(2, '0') +
        String(now.getMinutes()).padStart(2, '0') +
        String(now.getSeconds()).padStart(2, '0')
      a.download = `open_nas_backup_${ts}.tar.gz`
      document.body.appendChild(a)
      a.click()
      document.body.removeChild(a)
      URL.revokeObjectURL(url)
      setResult({ type: 'success', message: 'Backup downloaded successfully.' })
    } catch (e: unknown) {
      setResult({ type: 'error', message: e instanceof Error ? e.message : 'Export failed' })
    } finally {
      setExporting(false)
    }
  }

  async function handleRestore() {
    const file = fileRef.current?.files?.[0]
    if (!file) {
      setResult({ type: 'error', message: 'Please select a backup file to restore.' })
      return
    }
    if (!file.name.endsWith('.tar.gz')) {
      setResult({ type: 'error', message: 'Invalid file format. Expected a .tar.gz file.' })
      return
    }

    const confirmed = window.confirm(
      'Restoring will replace the current configuration and database. A backup of the current files will be saved with a .bak extension. Continue?'
    )
    if (!confirmed) return

    setRestoring(true)
    setResult(null)
    try {
      const res = await api.backup.restore(file)
      setResult({
        type: 'success',
        message: `Restore complete. Database: ${res.restored_db ? 'restored' : 'skipped'}, Config: ${res.restored_config ? 'restored' : 'skipped'}. ${res.message}`,
      })
      fileRef.current!.value = ''
    } catch (e: unknown) {
      setResult({ type: 'error', message: e instanceof Error ? e.message : 'Restore failed' })
    } finally {
      setRestoring(false)
    }
  }

  return (
    <div>
      <h2 className="text-2xl font-bold text-gray-900 dark:text-gray-100 mb-6">Backup & Restore</h2>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <div className="bg-white dark:bg-gray-800 rounded-lg shadow border border-gray-200 dark:border-gray-700">
          <div className="px-4 py-3 border-b border-gray-200 dark:border-gray-700">
            <h3 className="font-semibold text-gray-900 dark:text-gray-100">Export Backup</h3>
          </div>
          <div className="p-4">
            <p className="text-sm text-gray-600 dark:text-gray-400 mb-4">
              Download a backup archive containing the SQLite database and configuration file.
            </p>
            <button
              onClick={handleExport}
              disabled={exporting}
              className="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed text-sm"
            >
              {exporting ? 'Creating backup...' : 'Download Backup'}
            </button>
          </div>
        </div>

        <div className="bg-white dark:bg-gray-800 rounded-lg shadow border border-gray-200 dark:border-gray-700">
          <div className="px-4 py-3 border-b border-gray-200 dark:border-gray-700">
            <h3 className="font-semibold text-gray-900 dark:text-gray-100">Restore Backup</h3>
          </div>
          <div className="p-4">
            <p className="text-sm text-gray-600 dark:text-gray-400 mb-4">
              Upload a previously exported <code className="text-xs bg-gray-100 dark:bg-gray-700 px-1 py-0.5 rounded">.tar.gz</code> backup file to restore configuration.
            </p>
            <input
              ref={fileRef}
              type="file"
              accept=".tar.gz"
              className="block w-full text-sm text-gray-500 file:mr-4 file:py-2 file:px-4 file:rounded-lg file:border-0 file:text-sm file:font-medium file:bg-blue-50 file:text-blue-700 hover:file:bg-blue-100 mb-4"
            />
            <button
              onClick={handleRestore}
              disabled={restoring}
              className="px-4 py-2 bg-yellow-600 text-white rounded-lg hover:bg-yellow-700 disabled:opacity-50 disabled:cursor-not-allowed text-sm"
            >
              {restoring ? 'Restoring...' : 'Restore'}
            </button>
          </div>
        </div>
      </div>

      {result && (
        <div
          className={`mt-6 p-4 rounded-lg text-sm ${
            result.type === 'success'
              ? 'bg-green-50 text-green-800 border border-green-200'
              : 'bg-red-50 text-red-800 border border-red-200'
          }`}
        >
          {result.message}
        </div>
      )}
    </div>
  )
}
