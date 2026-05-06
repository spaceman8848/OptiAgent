import React, { useState, useCallback } from 'react'
import ChatBox from './components/ChatBox.jsx'
import StationSelector from './components/StationSelector.jsx'
import ProgressPanel from './components/ProgressPanel.jsx'
import ReportViewer from './components/ReportViewer.jsx'

const USER_ID = 'engineer_' + Math.random().toString(36).slice(2, 7)

const TABS = ['chat', 'report', 'dashboard']
const TAB_LABELS = { chat: '对话测试', report: '测试报告', dashboard: '管理仪表盘' }

export default function App() {
  const [activeTab, setActiveTab] = useState('chat')
  const [progressSteps, setProgressSteps] = useState([])
  const [testResults, setTestResults] = useState([])
  const [sessionId, setSessionId] = useState(null)
  const [selectedStation, setSelectedStation] = useState(null)
  const [stationsPanelOpen, setStationsPanelOpen] = useState(true)

  const handleProgress = useCallback((step) => {
    setProgressSteps(prev => [...prev.slice(-49), step])
  }, [])

  const handleResult = useCallback((result) => {
    setTestResults(prev => [...prev, result])
  }, [])

  const handleSessionUpdate = useCallback((sid) => {
    setSessionId(sid)
  }, [])

  const handleStationSelect = useCallback((station) => {
    setSelectedStation(station)
  }, [])

  const clearProgress = useCallback(() => {
    setProgressSteps([])
    setTestResults([])
  }, [])

  return (
    <div style={{ display: 'flex', flexDirection: 'column', height: '100vh', background: 'var(--bg-primary)' }}>
      {/* Top bar */}
      <header style={{
        display: 'flex', alignItems: 'center', justifyContent: 'space-between',
        padding: '0 20px', height: '52px', minHeight: '52px',
        background: 'var(--bg-secondary)', borderBottom: '1px solid var(--border)',
        flexShrink: 0,
      }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
          <div style={{
            width: 28, height: 28, borderRadius: '50%',
            background: 'linear-gradient(135deg, #4ECDC4, #74B9FF)',
            display: 'flex', alignItems: 'center', justifyContent: 'center',
            fontSize: 14, fontWeight: 700, color: '#0d0d1a'
          }}>O</div>
          <span style={{ fontWeight: 700, fontSize: 15, color: 'var(--accent)', letterSpacing: '0.5px' }}>
            OptiAgent
          </span>
          <span style={{ color: 'var(--text-muted)', fontSize: 11 }}>光测智能体</span>
        </div>

        <nav style={{ display: 'flex', gap: '4px' }}>
          {TABS.map(tab => (
            <button
              key={tab}
              onClick={() => setActiveTab(tab)}
              style={{
                padding: '5px 14px', borderRadius: 'var(--radius-sm)',
                background: activeTab === tab ? 'var(--accent-dim)' : 'transparent',
                color: activeTab === tab ? 'var(--accent)' : 'var(--text-secondary)',
                fontSize: 13, fontWeight: activeTab === tab ? 600 : 400,
                border: activeTab === tab ? '1px solid rgba(78,205,196,0.3)' : '1px solid transparent',
              }}
            >
              {TAB_LABELS[tab]}
            </button>
          ))}
        </nav>

        <div style={{ display: 'flex', alignItems: 'center', gap: '8px', fontSize: 12, color: 'var(--text-muted)' }}>
          <div style={{ width: 8, height: 8, borderRadius: '50%', background: 'var(--pass)', animation: 'pulse 2s infinite' }} />
          {USER_ID}
        </div>
      </header>

      {/* Main content */}
      <div style={{ display: 'flex', flex: 1, overflow: 'hidden' }}>
        {/* Left sidebar — stations (only on chat tab) */}
        {activeTab === 'chat' && (
          <aside style={{
            width: stationsPanelOpen ? 260 : 40,
            minWidth: stationsPanelOpen ? 260 : 40,
            background: 'var(--bg-secondary)',
            borderRight: '1px solid var(--border)',
            display: 'flex', flexDirection: 'column',
            transition: 'width 0.2s ease, min-width 0.2s ease',
            overflow: 'hidden',
            flexShrink: 0,
          }}>
            <div style={{
              display: 'flex', alignItems: 'center', justifyContent: 'space-between',
              padding: '12px', borderBottom: '1px solid var(--border)',
            }}>
              {stationsPanelOpen && (
                <span style={{ fontSize: 11, fontWeight: 600, color: 'var(--text-muted)', letterSpacing: '1px', textTransform: 'uppercase' }}>
                  测试工位
                </span>
              )}
              <button
                onClick={() => setStationsPanelOpen(v => !v)}
                style={{ background: 'transparent', color: 'var(--text-muted)', padding: '2px', borderRadius: 4, fontSize: 16 }}
              >
                {stationsPanelOpen ? '◀' : '▶'}
              </button>
            </div>
            {stationsPanelOpen && (
              <StationSelector
                selectedStation={selectedStation}
                onSelect={handleStationSelect}
              />
            )}
          </aside>
        )}

        {/* Center — main content */}
        <main style={{ flex: 1, overflow: 'hidden', display: 'flex', flexDirection: 'column' }}>
          {activeTab === 'chat' && (
            <ChatBox
              userId={USER_ID}
              selectedStation={selectedStation}
              onProgress={handleProgress}
              onResult={handleResult}
              onSessionUpdate={handleSessionUpdate}
            />
          )}
          {activeTab === 'report' && (
            <ReportViewer sessionId={sessionId} results={testResults} />
          )}
          {activeTab === 'dashboard' && (
            <iframe
              src="/api/reports/dashboard/summary"
              style={{ flex: 1, border: 'none', width: '100%', height: '100%' }}
              title="Dashboard"
            />
          )}
        </main>

        {/* Right panel — progress (only on chat tab) */}
        {activeTab === 'chat' && (
          <aside style={{
            width: 280, minWidth: 280,
            background: 'var(--bg-secondary)',
            borderLeft: '1px solid var(--border)',
            display: 'flex', flexDirection: 'column',
            flexShrink: 0,
          }}>
            <div style={{
              display: 'flex', alignItems: 'center', justifyContent: 'space-between',
              padding: '12px 14px', borderBottom: '1px solid var(--border)',
            }}>
              <span style={{ fontSize: 11, fontWeight: 600, color: 'var(--text-muted)', letterSpacing: '1px', textTransform: 'uppercase' }}>
                执行进度
              </span>
              <button
                onClick={clearProgress}
                style={{ background: 'transparent', color: 'var(--text-muted)', fontSize: 11, padding: '2px 6px', borderRadius: 4 }}
              >
                清空
              </button>
            </div>
            <ProgressPanel steps={progressSteps} />
          </aside>
        )}
      </div>
    </div>
  )
}
