import React, { useState, useEffect, useRef, useCallback } from 'react'

const WS_URL = (loc => {
  const proto = loc.protocol === 'https:' ? 'wss:' : 'ws:'
  return `${proto}//${loc.host}/api/chat/ws`
})(window.location)

const API_URL = '/api/chat/message'

function MessageBubble({ msg }) {
  const isUser = msg.role === 'user'
  const isSystem = msg.role === 'system'

  if (isSystem) {
    return (
      <div style={{
        textAlign: 'center', padding: '6px 0',
        color: 'var(--text-muted)', fontSize: 11,
      }}>
        {msg.content}
      </div>
    )
  }

  return (
    <div style={{
      display: 'flex', justifyContent: isUser ? 'flex-end' : 'flex-start',
      marginBottom: '12px',
      animation: 'fadeIn 0.2s ease',
    }}>
      {!isUser && (
        <div style={{
          width: 28, height: 28, borderRadius: '50%', flexShrink: 0,
          background: 'linear-gradient(135deg, #4ECDC4, #74B9FF)',
          display: 'flex', alignItems: 'center', justifyContent: 'center',
          fontSize: 11, fontWeight: 700, color: '#0d0d1a', marginRight: 8, marginTop: 2,
        }}>AI</div>
      )}
      <div style={{
        maxWidth: '72%',
        padding: '10px 14px',
        borderRadius: isUser ? '14px 4px 14px 14px' : '4px 14px 14px 14px',
        background: isUser ? 'linear-gradient(135deg, var(--accent), #74B9FF)' : 'var(--bg-tertiary)',
        color: isUser ? '#0d0d1a' : 'var(--text-primary)',
        fontSize: 13, lineHeight: 1.6,
        border: isUser ? 'none' : '1px solid var(--border)',
        boxShadow: 'var(--shadow)',
        whiteSpace: 'pre-wrap',
        wordBreak: 'break-word',
      }}>
        {msg.content}
        {msg.results && msg.results.length > 0 && (
          <ResultTable results={msg.results} />
        )}
        {msg.question && (
          <ConfirmButtons
            question={msg.question}
            onConfirm={msg.onConfirm}
            onDeny={msg.onDeny}
          />
        )}
      </div>
    </div>
  )
}

function ResultTable({ results }) {
  return (
    <div style={{ marginTop: 10, overflowX: 'auto' }}>
      <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: 11 }}>
        <thead>
          <tr>
            {['测试项', '测量值', '单位', '下限', '上限', '状态'].map(h => (
              <th key={h} style={{
                background: 'rgba(0,0,0,0.3)', padding: '4px 8px',
                textAlign: 'center', fontWeight: 600, color: '#ccc',
              }}>{h}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {results.map((r, i) => {
            const pass = r.status === 'PASS' || r.passed === true
            return (
              <tr key={i}>
                <td style={{ padding: '4px 8px', color: '#ddd' }}>{r.measurement_name || r.skill_name}</td>
                <td style={{ padding: '4px 8px', textAlign: 'center', fontWeight: 700, color: pass ? 'var(--pass)' : 'var(--fail)' }}>
                  {r.value != null ? Number(r.value).toFixed(3) : '—'}
                </td>
                <td style={{ padding: '4px 8px', textAlign: 'center', color: '#aaa' }}>{r.unit || '—'}</td>
                <td style={{ padding: '4px 8px', textAlign: 'center', color: '#888' }}>{r.spec_min != null ? r.spec_min : '—'}</td>
                <td style={{ padding: '4px 8px', textAlign: 'center', color: '#888' }}>{r.spec_max != null ? r.spec_max : '—'}</td>
                <td style={{ padding: '4px 8px', textAlign: 'center' }}>
                  <span className={`badge badge-${pass ? 'pass' : 'fail'}`}>{r.status || (pass ? 'PASS' : 'FAIL')}</span>
                </td>
              </tr>
            )
          })}
        </tbody>
      </table>
    </div>
  )
}

function ConfirmButtons({ question, onConfirm, onDeny }) {
  return (
    <div style={{ marginTop: 10, display: 'flex', gap: 8 }}>
      <button
        onClick={onConfirm}
        style={{
          flex: 1, padding: '6px 12px', borderRadius: 6,
          background: 'var(--accent)', color: '#0d0d1a', fontWeight: 700, fontSize: 12,
        }}
      >确认执行</button>
      <button
        onClick={onDeny}
        style={{
          flex: 1, padding: '6px 12px', borderRadius: 6,
          background: 'rgba(255,107,107,0.15)', color: 'var(--fail)',
          border: '1px solid rgba(255,107,107,0.3)', fontSize: 12,
        }}
      >取消</button>
    </div>
  )
}

const QUICK_ACTIONS = [
  '测一下Tx功率', '读取模块DDM信息', '测TDECQ',
  '测高低温光性能', '识别模块型号', '测接收灵敏度',
]

export default function ChatBox({ userId, selectedStation, onProgress, onResult, onSessionUpdate }) {
  const [messages, setMessages] = useState([
    {
      role: 'assistant',
      content: '你好！我是 OptiAgent 光测智能体 🔬\n\n我可以帮你：\n• 测量光模块各项光电参数\n• 读取模块 DDM / MSA 信息\n• 执行温度扫描、老化测试等复杂测试套件\n• 生成测试报告\n\n请用自然语言描述你想做的测试，例如「测一下Tx功率」',
    }
  ])
  const [input, setInput] = useState('')
  const [isConnected, setIsConnected] = useState(false)
  const [isSending, setIsSending] = useState(false)
  const [pendingConfirm, setPendingConfirm] = useState(null)
  const bottomRef = useRef(null)
  const wsRef = useRef(null)
  const inputRef = useRef(null)

  const scrollToBottom = useCallback(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [])

  useEffect(() => { scrollToBottom() }, [messages, scrollToBottom])

  // WebSocket connection
  useEffect(() => {
    const connect = () => {
      const ws = new WebSocket(`${WS_URL}/${userId}`)
      wsRef.current = ws

      ws.onopen = () => {
        setIsConnected(true)
        console.log('[WS] Connected')
      }

      ws.onclose = () => {
        setIsConnected(false)
        console.log('[WS] Disconnected, retrying in 3s...')
        setTimeout(connect, 3000)
      }

      ws.onerror = (e) => {
        console.warn('[WS] Error', e)
        setIsConnected(false)
      }

      ws.onmessage = (event) => {
        try {
          const msg = JSON.parse(event.data)
          handleWsMessage(msg)
        } catch (e) {
          console.error('[WS] Parse error', e)
        }
      }
    }

    connect()
    return () => {
      wsRef.current?.close()
    }
  }, [userId])

  const handleWsMessage = useCallback((msg) => {
    const { type, data } = msg

    if (type === 'progress') {
      onProgress?.({ ...data, ts: Date.now() })
    } else if (type === 'result') {
      onResult?.(data)
      setMessages(prev => {
        const last = prev[prev.length - 1]
        const result = { ...data, measurement_name: data.measurement_name || data.skill_name }
        if (last?.role === 'assistant' && last?.results) {
          return [...prev.slice(0, -1), { ...last, results: [...last.results, result] }]
        }
        return [...prev, {
          role: 'assistant',
          content: `✅ ${data.measurement_name || data.skill_name}: **${
            data.value != null ? Number(data.value).toFixed(3) : '—'
          }** ${data.unit || ''} — ${data.status || 'PASS'}`,
          results: [result],
        }]
      })
    } else if (type === 'question') {
      const questionMsg = {
        role: 'assistant',
        content: data.message,
        question: data,
        onConfirm: () => sendMessage('是，确认执行'),
        onDeny: () => sendMessage('取消'),
      }
      setPendingConfirm(data)
      setMessages(prev => [...prev, questionMsg])
      setIsSending(false)
    } else if (type === 'done') {
      setIsSending(false)
      if (data.message) {
        setMessages(prev => [...prev, { role: 'system', content: data.message }])
      }
    } else if (type === 'error') {
      setIsSending(false)
      setMessages(prev => [...prev, {
        role: 'assistant',
        content: `❌ ${data.message}`,
      }])
    }
  }, [onProgress, onResult])

  const sendMessage = useCallback(async (text) => {
    const msg = (text || input).trim()
    if (!msg || isSending) return

    setInput('')
    setIsSending(true)
    setMessages(prev => [...prev, { role: 'user', content: msg }])
    onProgress?.({ step: 'sending', message: `发送: ${msg}`, ts: Date.now() })

    // Prepend station selection if selected
    const finalMsg = selectedStation && !msg.includes('工位') && !msg.includes('STATION')
      ? msg  // don't auto-prepend, user can select from sidebar
      : msg

    if (wsRef.current?.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify({ message: finalMsg, user_id: userId }))
    } else {
      // Fallback to REST
      try {
        const resp = await fetch(API_URL, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ user_id: userId, message: finalMsg }),
        })
        const data = await resp.json()
        setMessages(prev => [...prev, { role: 'assistant', content: data.response || data.message || '处理完成' }])
        setIsSending(false)
      } catch (e) {
        setMessages(prev => [...prev, { role: 'assistant', content: `连接失败: ${e.message}` }])
        setIsSending(false)
      }
    }
  }, [input, isSending, selectedStation, userId, onProgress])

  const handleKeyDown = useCallback((e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      sendMessage()
    }
  }, [sendMessage])

  return (
    <div style={{ display: 'flex', flexDirection: 'column', height: '100%', overflow: 'hidden' }}>
      {/* Connection status bar */}
      <div style={{
        padding: '6px 16px', fontSize: 11,
        background: isConnected ? 'rgba(78,205,196,0.07)' : 'rgba(255,107,107,0.07)',
        borderBottom: '1px solid var(--border)',
        display: 'flex', alignItems: 'center', gap: 6, color: 'var(--text-muted)',
      }}>
        <div style={{
          width: 7, height: 7, borderRadius: '50%',
          background: isConnected ? 'var(--pass)' : 'var(--fail)',
        }} />
        {isConnected ? 'WebSocket 已连接' : '正在连接...'}
        {selectedStation && (
          <span style={{ marginLeft: 'auto', color: 'var(--accent)' }}>
            当前工位: {selectedStation.station_id}
          </span>
        )}
      </div>

      {/* Messages */}
      <div style={{ flex: 1, overflowY: 'auto', padding: '16px 20px' }}>
        {messages.map((msg, i) => (
          <MessageBubble key={i} msg={msg} />
        ))}
        {isSending && (
          <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 12 }}>
            <div style={{
              width: 28, height: 28, borderRadius: '50%',
              background: 'linear-gradient(135deg, #4ECDC4, #74B9FF)',
              display: 'flex', alignItems: 'center', justifyContent: 'center',
              fontSize: 11, fontWeight: 700, color: '#0d0d1a',
            }}>AI</div>
            <div style={{
              padding: '10px 14px', borderRadius: '4px 14px 14px 14px',
              background: 'var(--bg-tertiary)', border: '1px solid var(--border)',
              display: 'flex', gap: 4, alignItems: 'center',
            }}>
              {[0, 1, 2].map(i => (
                <div key={i} style={{
                  width: 6, height: 6, borderRadius: '50%', background: 'var(--accent)',
                  animation: `pulse 1.2s infinite ${i * 0.2}s`,
                }} />
              ))}
            </div>
          </div>
        )}
        <div ref={bottomRef} />
      </div>

      {/* Quick actions */}
      <div style={{
        padding: '6px 16px', borderTop: '1px solid var(--border)',
        display: 'flex', gap: 6, flexWrap: 'wrap',
      }}>
        {QUICK_ACTIONS.map(action => (
          <button
            key={action}
            onClick={() => sendMessage(action)}
            disabled={isSending}
            style={{
              padding: '3px 10px', borderRadius: 12,
              background: 'var(--bg-tertiary)', color: 'var(--text-secondary)',
              border: '1px solid var(--border)', fontSize: 11,
              opacity: isSending ? 0.5 : 1,
            }}
          >
            {action}
          </button>
        ))}
      </div>

      {/* Input area */}
      <div style={{
        padding: '10px 16px',
        borderTop: '1px solid var(--border)',
        background: 'var(--bg-secondary)',
        display: 'flex', gap: 10, alignItems: 'flex-end',
      }}>
        <textarea
          ref={inputRef}
          value={input}
          onChange={e => setInput(e.target.value)}
          onKeyDown={handleKeyDown}
          placeholder="描述你要做的测试，例如「帮我测TDECQ」… (Enter 发送, Shift+Enter 换行)"
          rows={1}
          style={{
            flex: 1, resize: 'none', background: 'var(--bg-tertiary)',
            border: '1px solid var(--border)', borderRadius: 8,
            padding: '10px 14px', color: 'var(--text-primary)', fontSize: 13,
            maxHeight: 120, lineHeight: 1.5,
          }}
          onInput={e => {
            e.target.style.height = 'auto'
            e.target.style.height = Math.min(e.target.scrollHeight, 120) + 'px'
          }}
        />
        <button
          onClick={() => sendMessage()}
          disabled={!input.trim() || isSending}
          style={{
            width: 40, height: 40, borderRadius: 8, flexShrink: 0,
            background: input.trim() && !isSending
              ? 'linear-gradient(135deg, var(--accent), #74B9FF)'
              : 'var(--bg-tertiary)',
            color: input.trim() && !isSending ? '#0d0d1a' : 'var(--text-muted)',
            fontSize: 16, display: 'flex', alignItems: 'center', justifyContent: 'center',
            transition: 'all 0.15s',
            border: '1px solid var(--border)',
          }}
        >
          {isSending ? <span className="spinner" style={{ width: 14, height: 14 }} /> : '↑'}
        </button>
      </div>
    </div>
  )
}
