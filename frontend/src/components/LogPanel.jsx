import React, { useEffect, useRef } from 'react'
import { Card, Typography } from 'antd'

export default function LogPanel({ text }) {
  const ref = useRef(null)
  useEffect(() => {
    if (!ref.current) return
    ref.current.scrollTop = ref.current.scrollHeight
  }, [text])

  return (
    <Card className="glass" bordered={false} style={{ height: '100%' }}>
      <Typography.Title level={5} style={{ marginTop: 0 }}>日志</Typography.Title>
      <div ref={ref} className="log-box mono">{text || '—'}</div>
    </Card>
  )
}
