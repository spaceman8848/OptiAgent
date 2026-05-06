import React, { useRef, useEffect } from 'react'

const STEP_ICONS = {
  sending: '📤',
  parsing_intent: '🧠',
  routing: '🔀',
  executing: '⚙️',
  running: '🔬',
  generating_report: '📄',
  done: '✅',
  error: '❌',
  question: '❓',
  result: '📊',
  default: '•',
}

const STEP_COLORS = {
  done: 'var(--pass)',
  error: 'var(--fail)',
  result: 'var(--accent)',
  question: 'var(--warn)',
}

export default function ProgressPanel({ steps }) {
  const bottomRef = useRef(null)

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [steps])

  if (steps.length === 0) {
    return (
      <div style={{
        flex: 1, display: 'flex', flexDirection: 'column',
        alignItems: 'center', justifyContent: 'center',
        color: 'var(--text-muted)', fontSize: 12, gap: 8,
        padding: 16,
      }}>
        <div style={{ fontSize: 28, opacity: 0.3 }}>⚙️</div>
        <div>执行进度会在这里显示</div>
      </div>
    )
  }

  return (
    <div style={{ flex: 1, overflowY: 'auto', padding: '10px 14px' }}>
      {steps.map((step, i) => {
        const icon = STEP_ICONS[step.step] || STEP_ICONS.default
        const isLast = i === steps.length - 1
        const color = STEP_COLORS[step.step] || 'var(--text-secondary)'

        return (
          <div
            key={i}
            style={{
              display: 'flex', gap: 10,
              marginBottom: 4,
              animation: 'fadeIn 0.2s ease',
            }}
          >
            {/* Timeline dot + line */}
            <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', flexShrink: 0, paddingTop: 2 }}>
              <div style={{
                width: 20, height: 20, borderRadius: '50%',
                background: isLast ? 'var(--accent-dim)' : 'var(--bg-hover)',
                border: `1px solid ${isLast ? 'rgba(78,205,196,0.3)' : 'var(--border)'}`,
                display: 'flex', alignItems: 'center', justifyContent: 'center',
                fontSize: 10,
              }}>
                {isLast && step.step !== 'done' && step.step !== 'error'
                  ? <span className="spinner" style={{ width: 10, height: 10 }} />
                  : icon
                }
              </div>
              {!isLast && (
                <div style={{ width: 1, flex: 1, background: 'var(--border)', minHeight: 12, margin: '2px 0' }} />
              )}
            </div>

            {/* Step content */}
            <div style={{ flex: 1, paddingBottom: 8 }}>
              <div style={{ fontSize: 12, color, lineHeight: 1.4, wordBreak: 'break-word' }}>
                {step.message}
              </div>
              {step.target && (
                <div style={{ fontSize: 10, color: 'var(--text-muted)', marginTop: 2 }}>
                  目标: {step.target}
                  {step.station_id && ` @ ${step.station_id}`}
                </div>
              )}
              {step.ts && (
                <div style={{ fontSize: 10, color: 'var(--text-muted)', marginTop: 1 }}>
                  {new Date(step.ts).toLocaleTimeString('zh-CN', { hour12: false })}
                </div>
              )}
            </div>
          </div>
        )
      })}
      <div ref={bottomRef} />
    </div>
  )
}
