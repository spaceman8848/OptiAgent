import React, { useState, useEffect, useCallback } from 'react'

const STATUS_COLOR = {
  online: 'var(--pass)',
  offline: 'var(--text-muted)',
  busy: 'var(--warn)',
  error: 'var(--fail)',
}

const STATUS_LABEL = {
  online: '在线',
  offline: '离线',
  busy: '使用中',
  error: '故障',
}

export default function StationSelector({ selectedStation, onSelect }) {
  const [stations, setStations] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)
  const [expanded, setExpanded] = useState({})

  const fetchStations = useCallback(async () => {
    try {
      const resp = await fetch('/api/stations')
      if (!resp.ok) throw new Error(`HTTP ${resp.status}`)
      const data = await resp.json()
      setStations(data)
      setError(null)
    } catch (e) {
      setError('无法获取工位列表')
      // Show mock data in demo mode
      setStations([
        {
          station_id: 'STATION-PC-A',
          hostname: 'STATION-PC-A',
          ip: '192.168.1.101',
          location: 'Lab1-工位3',
          status: 'online',
          capabilities: ['tx_power_test', 'rx_power_test', 'tdecq_test', 'eye_diagram_test', 'ddm_read', 'module_info_read', 'set_temperature'],
          current_user: null,
          port: 8001,
        },
        {
          station_id: 'STATION-PC-B',
          hostname: 'STATION-PC-B',
          ip: '192.168.1.102',
          location: 'Lab1-工位4',
          status: 'busy',
          capabilities: ['tx_power_test', 'rx_power_test', 'ddm_read', 'module_info_read'],
          current_user: 'engineer_abc',
          port: 8002,
        },
      ])
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    fetchStations()
    const interval = setInterval(fetchStations, 15000)
    return () => clearInterval(interval)
  }, [fetchStations])

  const handleSelect = (station) => {
    if (station.status === 'offline') return
    onSelect?.(station)
  }

  const toggleExpand = (id) => {
    setExpanded(prev => ({ ...prev, [id]: !prev[id] }))
  }

  if (loading) {
    return (
      <div style={{ flex: 1, display: 'flex', alignItems: 'center', justifyContent: 'center', color: 'var(--text-muted)', fontSize: 12 }}>
        <span className="spinner" style={{ marginRight: 8 }} /> 加载中...
      </div>
    )
  }

  return (
    <div style={{ flex: 1, overflowY: 'auto', padding: '8px' }}>
      {stations.length === 0 ? (
        <div style={{ textAlign: 'center', color: 'var(--text-muted)', fontSize: 12, padding: '24px 8px' }}>
          暂无注册工位
        </div>
      ) : (
        stations.map(station => {
          const isSelected = selectedStation?.station_id === station.station_id
          const isExpanded = expanded[station.station_id]

          return (
            <div
              key={station.station_id}
              style={{
                borderRadius: 8, marginBottom: 8,
                border: `1px solid ${isSelected ? 'rgba(78,205,196,0.4)' : 'var(--border)'}`,
                background: isSelected ? 'rgba(78,205,196,0.06)' : 'var(--bg-tertiary)',
                overflow: 'hidden',
              }}
            >
              {/* Station header */}
              <div
                onClick={() => handleSelect(station)}
                style={{
                  padding: '10px 12px', cursor: station.status !== 'offline' ? 'pointer' : 'default',
                  display: 'flex', flexDirection: 'column', gap: 4,
                }}
              >
                <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
                  <span style={{ fontSize: 12, fontWeight: 600, color: isSelected ? 'var(--accent)' : 'var(--text-primary)' }}>
                    {station.station_id}
                  </span>
                  <span className={`badge badge-${station.status}`} style={{ fontSize: 10 }}>
                    {STATUS_LABEL[station.status] || station.status}
                  </span>
                </div>
                <div style={{ fontSize: 10, color: 'var(--text-muted)' }}>
                  📍 {station.location || station.ip}
                </div>
                {station.current_user && (
                  <div style={{ fontSize: 10, color: 'var(--warn)' }}>
                    🔒 {station.current_user}
                  </div>
                )}
              </div>

              {/* Capabilities toggle */}
              <div
                onClick={() => toggleExpand(station.station_id)}
                style={{
                  padding: '4px 12px 6px', cursor: 'pointer',
                  borderTop: '1px solid var(--border)',
                  fontSize: 10, color: 'var(--text-muted)',
                  display: 'flex', alignItems: 'center', gap: 4,
                }}
              >
                {isExpanded ? '▾' : '▸'}
                {station.capabilities?.length || 0} 项测试能力
              </div>

              {isExpanded && (
                <div style={{ padding: '6px 10px 10px', display: 'flex', flexWrap: 'wrap', gap: 2 }}>
                  {(station.capabilities || []).map(cap => (
                    <span key={cap} className="chip">{cap.replace(/_/g, ' ')}</span>
                  ))}
                </div>
              )}
            </div>
          )
        })
      )}

      <button
        onClick={fetchStations}
        style={{
          width: '100%', padding: '7px', borderRadius: 6,
          background: 'transparent', color: 'var(--text-muted)',
          border: '1px dashed var(--border)', fontSize: 11, marginTop: 4,
        }}
      >
        ↻ 刷新工位列表
      </button>
    </div>
  )
}
