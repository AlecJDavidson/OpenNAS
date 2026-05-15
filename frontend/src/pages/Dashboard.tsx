import { useAppState } from '../context/AppContext'
import StatusBadge from '../components/StatusBadge'

export default function Dashboard() {
  const { drives, nfsShares, system, loading } = useAppState()

  if (loading || !system) {
    return <div className="text-gray-500">Loading...</div>
  }

  const mountedDrives = drives.filter(d => d.status === 'mounted')
  const enabledShares = nfsShares.filter(s => s.enabled)

  function formatUptime(seconds: number) {
    const d = Math.floor(seconds / 86400)
    const h = Math.floor((seconds % 86400) / 3600)
    return `${d}d ${h}h`
  }

  return (
    <div>
      <h2 className="text-2xl font-bold text-gray-900 dark:text-gray-100 mb-6">Dashboard</h2>

      <div className="grid grid-cols-1 md:grid-cols-4 gap-4 mb-8">
        <div className="bg-white dark:bg-gray-800 rounded-lg shadow p-4 border border-gray-200 dark:border-gray-700">
          <p className="text-sm text-gray-500 dark:text-gray-400">Drives</p>
          <p className="text-2xl font-bold text-gray-900 dark:text-gray-100">
            {mountedDrives.length}/{drives.length}
          </p>
          <p className="text-xs text-gray-400">mounted</p>
        </div>
        <div className="bg-white dark:bg-gray-800 rounded-lg shadow p-4 border border-gray-200 dark:border-gray-700">
          <p className="text-sm text-gray-500 dark:text-gray-400">NFS Shares</p>
          <p className="text-2xl font-bold text-gray-900 dark:text-gray-100">
            {enabledShares.length}/{nfsShares.length}
          </p>
          <p className="text-xs text-gray-400">enabled</p>
        </div>
        <div className="bg-white dark:bg-gray-800 rounded-lg shadow p-4 border border-gray-200 dark:border-gray-700">
          <p className="text-sm text-gray-500 dark:text-gray-400">Host</p>
          <p className="text-lg font-bold text-gray-900 dark:text-gray-100 truncate">{system.hostname}</p>
          <p className="text-xs text-gray-400">{formatUptime(system.uptime_seconds)} uptime</p>
        </div>
        <div className="bg-white dark:bg-gray-800 rounded-lg shadow p-4 border border-gray-200 dark:border-gray-700">
          <p className="text-sm text-gray-500 dark:text-gray-400">Drives w/ Temp</p>
          <p className="text-2xl font-bold text-gray-900 dark:text-gray-100">
            {system.drive_temps.filter((t) => t.temperature_c != null).length}
            <span className="text-sm font-normal text-gray-400 ml-1">
              /{system.drive_temps.length}
            </span>
          </p>
          <p className="text-xs text-gray-400">smartctl reporting</p>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-6">
        <div className="bg-white dark:bg-gray-800 rounded-lg shadow border border-gray-200 dark:border-gray-700">
          <div className="px-4 py-3 border-b border-gray-200 dark:border-gray-700">
            <h3 className="font-semibold text-gray-900 dark:text-gray-100">Drive Capacity</h3>
          </div>
          <div className="p-4">
            {system.drive_usage.length === 0 ? (
              <p className="text-sm text-gray-400 italic">No drives configured.</p>
            ) : (
              <div className="space-y-3">
                {system.drive_usage.map((du) => (
                  <div key={du.device_path}>
                    <div className="flex justify-between text-sm text-gray-600 dark:text-gray-400 mb-1">
                      <span className="font-medium text-gray-900 dark:text-gray-100">{du.name}</span>
                      {du.total_gb != null ? (
                        <span>
                          {du.used_gb?.toFixed(1)} / {du.total_gb.toFixed(1)} GB
                        </span>
                      ) : (
                        <span className="text-gray-400 italic">
                          {du.mount_point ? 'Not mounted' : 'No mount point'}
                        </span>
                      )}
                    </div>
                    {du.total_gb != null && du.use_percent != null && (
                      <div className="w-full bg-gray-200 rounded-full h-2">
                        <div
                          className={`h-2 rounded-full ${
                            du.use_percent > 90
                              ? 'bg-red-500'
                              : du.use_percent > 70
                                ? 'bg-yellow-500'
                                : 'bg-blue-500'
                          }`}
                          style={{ width: `${Math.min(du.use_percent, 100)}%` }}
                        />
                      </div>
                    )}
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>

        <div className="bg-white dark:bg-gray-800 rounded-lg shadow border border-gray-200 dark:border-gray-700">
          <div className="px-4 py-3 border-b border-gray-200 dark:border-gray-700">
            <h3 className="font-semibold text-gray-900 dark:text-gray-100">Drive Temperatures</h3>
          </div>
          <div className="p-4">
            {system.drive_temps.length === 0 ? (
              <p className="text-sm text-gray-400 italic">
                No drives configured or smartctl unavailable.
              </p>
            ) : (
              <div className="space-y-3">
                {system.drive_temps.map((dt) => (
                  <div
                    key={dt.device_path}
                    className="flex items-center justify-between"
                  >
                    <div>
                      <span className="text-sm font-medium text-gray-900 dark:text-gray-100">
                        {dt.name}
                      </span>
                      <span className="text-xs text-gray-400 ml-2 font-mono">
                        {dt.device_path}
                      </span>
                    </div>
                    {dt.temperature_c != null ? (
                      <span
                        className={`text-sm font-bold ${
                          dt.temperature_c > 50
                            ? 'text-red-600'
                            : dt.temperature_c > 40
                              ? 'text-yellow-600'
                              : 'text-gray-700'
                        }`}
                      >
                        {dt.temperature_c.toFixed(0)}°C
                      </span>
                    ) : (
                      <span className="text-xs text-gray-400 italic">N/A</span>
                    )}
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-white dark:bg-gray-800 rounded-lg shadow border border-gray-200 dark:border-gray-700">
          <div className="px-4 py-3 border-b border-gray-200 dark:border-gray-700">
            <h3 className="font-semibold text-gray-900 dark:text-gray-100">Services</h3>
          </div>
          <div className="p-4">
            <div className="space-y-2">
              {system.services.map((svc) => (
                <div key={svc.name} className="flex items-center justify-between">
                  <span className="text-sm text-gray-600 dark:text-gray-400">{svc.name}</span>
                  <StatusBadge status={svc.active} />
                </div>
              ))}
            </div>
          </div>
        </div>

        <div className="bg-white dark:bg-gray-800 rounded-lg shadow border border-gray-200 dark:border-gray-700">
          <div className="px-4 py-3 border-b border-gray-200 dark:border-gray-700">
            <h3 className="font-semibold text-gray-900 dark:text-gray-100">Disk Usage</h3>
          </div>
          <div className="p-4">
            <div className="space-y-3">
              {system.disks.slice(0, 5).map((disk) => (
                <div key={disk.device}>
                  <div className="flex justify-between text-sm text-gray-600 dark:text-gray-400 mb-1">
                    <span className="font-mono text-xs">{disk.mount_point}</span>
                    <span>{disk.used_gb.toFixed(1)}/{disk.total_gb.toFixed(1)} GB</span>
                  </div>
                  <div className="w-full bg-gray-200 rounded-full h-2">
                    <div
                      className={`h-2 rounded-full ${
                        disk.use_percent > 90
                          ? 'bg-red-500'
                          : disk.use_percent > 70
                            ? 'bg-yellow-500'
                            : 'bg-blue-500'
                      }`}
                      style={{ width: `${Math.min(disk.use_percent, 100)}%` }}
                    />
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}
