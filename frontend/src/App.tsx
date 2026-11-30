import { useCallback, useState } from 'react'
import Sidebar from './components/layout/Sidebar'
import TopBar from './components/layout/TopBar'
import { useAlerts } from './hooks/useAlerts'
import { useScan } from './hooks/useScan'
import AlertsPage from './pages/AlertsPage'
import DashboardPage from './pages/DashboardPage'
import DevicesPage from './pages/DevicesPage'
import LogsPage from './pages/LogsPage'
import type { TabId } from './types'

export default function App() {
  const [activeTab, setActiveTab] = useState<TabId>('dashboard')
  const [refreshKey, setRefreshKey] = useState(0)

  const bumpRefresh = useCallback(() => {
    setRefreshKey(k => k + 1)
  }, [])

  const { unresolvedCount, refreshCount } = useAlerts({ refreshKey })
  const { scanning, lastScanTime, scanMessage, scanError, triggerScan } = useScan(() => {
    bumpRefresh()
    refreshCount()
  })

  const handleDataChanged = useCallback(() => {
    bumpRefresh()
    refreshCount()
  }, [bumpRefresh, refreshCount])

  return (
    <div className="flex h-screen w-screen overflow-hidden bg-slate-950 text-slate-100">
      {/* Sidebar */}
      <Sidebar
        activeTab={activeTab}
        onTabChange={setActiveTab}
        alertCount={unresolvedCount}
        scanning={scanning}
        onScan={triggerScan}
      />

      {/* Main Content */}
      <div className="flex-1 flex flex-col min-w-0 overflow-hidden">
        <TopBar
          activeTab={activeTab}
          scanning={scanning}
          lastScanTime={lastScanTime}
        />

        {/* Banner notification lors du scan */}
        {scanning && scanMessage && (
          <div className="bg-cyan-500/10 border-b border-cyan-500/20 px-6 py-2 text-xs text-cyan-300 flex items-center gap-2">
            <span className="w-2 h-2 rounded-full bg-cyan-400 animate-ping" />
            <span>{scanMessage}</span>
          </div>
        )}

        {/* Banner erreur / anti-spam 429 / auth */}
        {scanError && (
          <div className="bg-amber-500/10 border-b border-amber-500/30 px-6 py-2 text-xs text-amber-300">
            {scanError}
          </div>
        )}

        <main className="flex-1 overflow-y-auto p-6">
          <div className="max-w-7xl mx-auto">
            {activeTab === 'dashboard' && (
              <DashboardPage refreshKey={refreshKey} onNavigate={setActiveTab} />
            )}
            {activeTab === 'devices' && (
              <DevicesPage refreshKey={refreshKey} onDeviceUpdated={handleDataChanged} />
            )}
            {activeTab === 'alerts' && (
              <AlertsPage refreshKey={refreshKey} onAlertResolved={handleDataChanged} />
            )}
            {activeTab === 'logs' && (
              <LogsPage onReportCreated={handleDataChanged} />
            )}
          </div>
        </main>
      </div>
    </div>
  )
}
