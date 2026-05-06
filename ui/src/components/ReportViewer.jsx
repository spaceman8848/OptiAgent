import React, { useState, useCallback } from 'react'
import ReactECharts from 'echarts-for-react'

export default function ReportViewer({ sessionId, results }) {
  const [activeTab, setActiveTab] = useState('table')

  const downloadPdf = useCallback(async () => {
    if (!sessionId) return alert('暂无测试会话，请先执行测试')
    const resp = await fetch(`/api/reports/${sessionId}/pdf`)
    if (!resp.ok) return alert('报告生成失败')
    const blob = await resp.blob()
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `report_${sessionId.slice(0, 8)}.pdf`
    a.click()
    URL.revokeObjectURL(url)
  }, [sessionId])

  const viewHtml = useCallback(() => {
    if (!sessionId) return alert('暂无测试会话，请先执行测试')
    window.open(`/api/reports/${sessionId}`, '_blank')
  }, [sessionId])

  const hasResults = results && results.length > 0
  const passed = hasResults ? results.filter(r => r.status === 'PASS' || r.passed === true).length : 0
  const failed = hasResults ? results.length - passed : 0
  const yieldPct = hasResults ? ((passed / results.length) * 100).toFixed(1) : '—'

  // ECharts bar chart data
  const chartOption = hasResults ? {
    backgroundColor: 'transparent',
    tooltip: { trigger: 'axis' },
    legend: {
      data: ['测量值', '规格下限', '规格上限'],
      textStyle: { color: '#888', fontSize: 11 },
      top: 0,
    },
    xAxis: {
      type: 'category',
      data: results.map(r => r.measurement_name || r.skill_name),
      axisLabel: { color: '#888', fontSize: 10, rotate: 30 },
      axisLine: { lineStyle: { color: '#333' } },
    },
    yAxis: {
      type: 'value',
      axisLabel: { color: '#888', fontSize: 10 },
      splitLine: { lineStyle: { color: '#222' } },
    },
    series: [
      {
        name: '测量值',
        type: 'bar',
        data: results.map(r => ({
          value: r.value,
          itemStyle: {
            color: (r.status === 'PASS' || r.passed === true) ? '#4ECDC4' : '#FF6B6B',
          },
        })),
        label: { show: true, position: 'top', fontSize: 10, color: '#ccc',
          formatter: p => p.value != null ? Number(p.value).toFixed(2) : '' },
      },
      {
        name: '规格下限',
        type: 'scatter',
        data: results.map(r => r.spec_min ?? null),
        symbol: 'diamond',
        symbolSize: 8,
        itemStyle: { color: '#FFE66D' },
      },
      {
        name: '规格上限',
        type: 'scatter',
        data: results.map(r => r.spec_max ?? null),
        symbol: 'diamond',
        symbolSize: 8,
        itemStyle: { color: '#FF6B6B' },
      },
    ],
  } : null

  return (
    <div style={{ flex: 1, overflowY: 'auto', padding: '20px 24px' }}>
      {/* Header */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 20 }}>
        <div>
          <h2 style={{ fontSize: 16, fontWeight: 700, color: 'var(--accent)', margin: 0 }}>测试报告</h2>
          {sessionId && <div style={{ fontSize: 11, color: 'var(--text-muted)', marginTop: 2 }}>会话 ID: {sessionId}</div>}
        </div>
        <div style={{ display: 'flex', gap: 8 }}>
          <button
            onClick={viewHtml}
            style={{
              padding: '6px 14px', borderRadius: 6,
              background: 'var(--bg-tertiary)', color: 'var(--text-secondary)',
              border: '1px solid var(--border)', fontSize: 12,
            }}
          >
            🔍 工程师报告
          </button>
          <button
            onClick={downloadPdf}
            style={{
              padding: '6px 14px', borderRadius: 6,
              background: 'linear-gradient(135deg, var(--accent), #74B9FF)',
              color: '#0d0d1a', fontWeight: 700, fontSize: 12,
            }}
          >
            ↓ 下载客户报告 PDF
          </button>
        </div>
      </div>

      {/* KPI row */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: 12, marginBottom: 20 }}>
        {[
          { label: '测试总数', value: hasResults ? results.length : 0, color: 'var(--blue)' },
          { label: '通过', value: passed, color: 'var(--pass)' },
          { label: '失败', value: failed, color: 'var(--fail)' },
          { label: '良率', value: yieldPct + (hasResults ? '%' : ''), color: passed === results?.length && hasResults ? 'var(--pass)' : 'var(--warn)' },
        ].map(({ label, value, color }) => (
          <div key={label} style={{
            background: 'var(--bg-secondary)', border: '1px solid var(--border)',
            borderRadius: 8, padding: '12px 16px', textAlign: 'center',
          }}>
            <div style={{ fontSize: 22, fontWeight: 700, color }}>{value}</div>
            <div style={{ fontSize: 11, color: 'var(--text-muted)', marginTop: 3 }}>{label}</div>
          </div>
        ))}
      </div>

      {!hasResults ? (
        <div style={{
          textAlign: 'center', color: 'var(--text-muted)', fontSize: 13,
          padding: '48px 0',
        }}>
          <div style={{ fontSize: 36, marginBottom: 12, opacity: 0.3 }}>📊</div>
          暂无测试数据。请先在「对话测试」页执行测试。
        </div>
      ) : (
        <>
          {/* Tabs */}
          <div style={{ display: 'flex', gap: 4, marginBottom: 16, borderBottom: '1px solid var(--border)', paddingBottom: 1 }}>
            {['table', 'chart'].map(tab => (
              <button
                key={tab}
                onClick={() => setActiveTab(tab)}
                style={{
                  padding: '6px 16px', borderRadius: '6px 6px 0 0',
                  background: activeTab === tab ? 'var(--bg-secondary)' : 'transparent',
                  color: activeTab === tab ? 'var(--accent)' : 'var(--text-muted)',
                  border: activeTab === tab ? '1px solid var(--border)' : '1px solid transparent',
                  borderBottom: activeTab === tab ? '1px solid var(--bg-secondary)' : 'none',
                  fontSize: 12, fontWeight: activeTab === tab ? 600 : 400,
                }}
              >
                {tab === 'table' ? '📋 数据表格' : '📊 可视化图表'}
              </button>
            ))}
          </div>

          {activeTab === 'table' && (
            <div style={{ overflowX: 'auto' }}>
              <table style={{ width: '100%', borderCollapse: 'collapse', background: 'var(--bg-secondary)', borderRadius: 8, overflow: 'hidden', border: '1px solid var(--border)' }}>
                <thead>
                  <tr>
                    {['#', '测试项目', 'Skill', '测量值', '单位', '规格下限', '规格上限', '状态', '时间'].map(h => (
                      <th key={h} style={{ background: 'var(--bg-tertiary)', padding: '10px 12px', fontSize: 11, color: 'var(--accent)', fontWeight: 600, textAlign: 'left', whiteSpace: 'nowrap' }}>{h}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {results.map((r, i) => {
                    const pass = r.status === 'PASS' || r.passed === true
                    return (
                      <tr key={i} style={{ borderTop: '1px solid var(--border)' }}>
                        <td style={{ padding: '8px 12px', fontSize: 12, color: 'var(--text-muted)' }}>{i + 1}</td>
                        <td style={{ padding: '8px 12px', fontSize: 12 }}>{r.measurement_name || r.skill_name}</td>
                        <td style={{ padding: '8px 12px', fontSize: 11, color: 'var(--text-muted)', fontFamily: 'monospace' }}>{r.skill_name}</td>
                        <td style={{ padding: '8px 12px', fontSize: 13, fontWeight: 700, color: pass ? 'var(--pass)' : 'var(--fail)' }}>
                          {r.value != null ? Number(r.value).toFixed(4) : '—'}
                        </td>
                        <td style={{ padding: '8px 12px', fontSize: 11, color: 'var(--text-muted)' }}>{r.unit || '—'}</td>
                        <td style={{ padding: '8px 12px', fontSize: 11, color: 'var(--text-muted)' }}>{r.spec_min ?? '—'}</td>
                        <td style={{ padding: '8px 12px', fontSize: 11, color: 'var(--text-muted)' }}>{r.spec_max ?? '—'}</td>
                        <td style={{ padding: '8px 12px' }}>
                          <span className={`badge badge-${pass ? 'pass' : 'fail'}`}>{r.status || (pass ? 'PASS' : 'FAIL')}</span>
                        </td>
                        <td style={{ padding: '8px 12px', fontSize: 10, color: 'var(--text-muted)' }}>
                          {r.timestamp ? new Date(r.timestamp).toLocaleTimeString('zh-CN', { hour12: false }) : '—'}
                        </td>
                      </tr>
                    )
                  })}
                </tbody>
              </table>
            </div>
          )}

          {activeTab === 'chart' && chartOption && (
            <div style={{ background: 'var(--bg-secondary)', border: '1px solid var(--border)', borderRadius: 8, padding: 16 }}>
              <ReactECharts option={chartOption} style={{ height: 320 }} theme="dark" />
            </div>
          )}
        </>
      )}
    </div>
  )
}
