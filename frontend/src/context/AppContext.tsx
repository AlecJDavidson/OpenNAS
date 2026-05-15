import { createContext, useContext, useState, useEffect, type ReactNode } from 'react'
import { api, type Drive, type NfsShare, type SystemStatus } from '../api'

interface AppState {
  drives: Drive[]
  nfsShares: NfsShare[]
  system: SystemStatus | null
  loading: boolean
  refresh: () => Promise<void>
}

const AppContext = createContext<AppState | null>(null)

export function AppProvider({ children }: { children: ReactNode }) {
  const [drives, setDrives] = useState<Drive[]>([])
  const [nfsShares, setNfsShares] = useState<NfsShare[]>([])
  const [system, setSystem] = useState<SystemStatus | null>(null)
  const [loading, setLoading] = useState(true)

  async function refresh() {
    setLoading(true)
    try {
      const [d, s, sys] = await Promise.all([
        api.drives.list(),
        api.nfsShares.list(),
        api.system.status(),
      ])
      setDrives(d)
      setNfsShares(s)
      setSystem(sys)
    } catch {
      // silent
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { refresh() }, [])

  return (
    <AppContext.Provider value={{ drives, nfsShares, system, loading, refresh }}>
      {children}
    </AppContext.Provider>
  )
}

export function useAppState() {
  const ctx = useContext(AppContext)
  if (!ctx) throw new Error('useAppState must be used within AppProvider')
  return ctx
}
