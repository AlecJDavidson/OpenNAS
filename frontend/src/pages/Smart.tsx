import { useEffect, useState } from 'react'
import { api, type SmartDriveInfo } from '../api'
import StatusBadge from '../components/StatusBadge'

export default function Smart() {
  const [drives, setDrives] = useState<SmartDriveInfo[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    setLoading(true)
    setError(null)
    api.smart
      .list()
      .then((res) => setDrives(res.drives))
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false))
  }, [])

  if (loading) {
    return (
      <div>
        <h2 className="text-2xl font-bold text-gray-900 dark:text-gray-100 mb-6">SMART Health</h2>
        <p className="text-gray-500 dark:text-gray-400">Loading SMART data...</p>
      </div>
    )
  }

  if (error) {
    return (
      <div>
        <h2 className="text-2xl font-bold text-gray-900 dark:text-gray-100 mb-6">SMART Health</h2>
        <p className="text-red-500">Failed to load SMART data: {error}</p>
      </div>
    )
  }

  if (drives.length === 0) {
    return (
      <div>
        <h2 className="text-2xl font-bold text-gray-900 dark:text-gray-100 mb-6">SMART Health</h2>
        <p className="text-gray-500 dark:text-gray-400">No drives configured.</p>
      </div>
    )
  }

  return (
    <div>
      <h2 className="text-2xl font-bold text-gray-900 dark:text-gray-100 mb-6">SMART Health</h2>
      <div className="overflow-x-auto">
        <table className="min-w-full bg-white dark:bg-gray-800 rounded-lg shadow border border-gray-200 dark:border-gray-700">
          <thead>
            <tr className="border-b border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-gray-900">
              <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wider">
                Drive
              </th>
              <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wider">
                Model
              </th>
              <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wider">
                Serial
              </th>
              <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wider">
                Firmware
              </th>
              <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wider">
                Health
              </th>
              <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wider">
                Temp
              </th>
              <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wider">
                Power-On Hours
              </th>
            </tr>
          </thead>
          <tbody className="divide-y divide-gray-200 dark:divide-gray-700">
            {drives.map((d) => (
              <tr key={d.device_path} className="hover:bg-gray-50 dark:hover:bg-gray-700/50">
                <td className="px-4 py-3 text-sm font-medium text-gray-900 dark:text-gray-100">
                  {d.name}
                  <span className="block text-xs text-gray-400 font-mono">
                    {d.device_path}
                  </span>
                </td>
                <td className="px-4 py-3 text-sm text-gray-600 dark:text-gray-400">
                  {d.model || <span className="text-gray-400 italic">N/A</span>}
                </td>
                <td className="px-4 py-3 text-sm text-gray-600 dark:text-gray-400 font-mono">
                  {d.serial || <span className="text-gray-400 italic">N/A</span>}
                </td>
                <td className="px-4 py-3 text-sm text-gray-600 dark:text-gray-400">
                  {d.firmware || <span className="text-gray-400 italic">N/A</span>}
                </td>
                <td className="px-4 py-3 text-sm">
                  {d.error ? (
                    <span className="text-yellow-600 text-xs">{d.error}</span>
                  ) : d.health_status ? (
                    <StatusBadge status={d.health_status === 'PASSED'} />
                  ) : (
                    <span className="text-gray-400 italic">Unknown</span>
                  )}
                </td>
                <td className="px-4 py-3 text-sm text-gray-600 dark:text-gray-400">
                  {d.temperature_c != null ? (
                    <span
                      className={`font-medium ${
                        d.temperature_c > 50
                          ? 'text-red-600'
                          : d.temperature_c > 40
                            ? 'text-yellow-600'
                            : 'text-gray-900 dark:text-gray-100'
                      }`}
                    >
                      {d.temperature_c.toFixed(0)}°C
                    </span>
                  ) : (
                    <span className="text-gray-400 italic">N/A</span>
                  )}
                </td>
                <td className="px-4 py-3 text-sm text-gray-600 dark:text-gray-400">
                  {d.power_on_hours != null
                    ? `${d.power_on_hours.toFixed(0)} hrs`
                    : <span className="text-gray-400 italic">N/A</span>}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}
