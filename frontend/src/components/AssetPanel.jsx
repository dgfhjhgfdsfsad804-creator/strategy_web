import React from 'react'
import { Card, Statistic, Row, Col, Tag } from 'antd'

function fmtPct(x) {
  if (x === null || x === undefined || Number.isNaN(x)) return '—'
  return `${(x * 100).toFixed(2)}%`
}

export default function AssetPanel({ snapshot }) {
  return (
    <Card className="glass" bordered={false} style={{ height: '100%' }}>
      <Row gutter={[12, 12]}>
        <Col span={24}>
          <Tag color="cyan">{snapshot?.date || '—'}</Tag>
          {snapshot?.done ? <Tag color="gold">Done</Tag> : <Tag color="green">Running</Tag>}
        </Col>

        <Col span={12}><Statistic title="现金" value={snapshot?.cash || 0} precision={2} /></Col>
        <Col span={12}><Statistic title="持仓市值" value={snapshot?.marketValue || 0} precision={2} /></Col>
        <Col span={24}><Statistic title="总资产" value={snapshot?.totalAssets || 0} precision={2} /></Col>

        <Col span={12}><Statistic title="总收益" value={fmtPct(snapshot?.metrics?.totalReturn)} /></Col>
        <Col span={12}><Statistic title="最大回撤" value={fmtPct(snapshot?.metrics?.maxDrawdown)} /></Col>
        <Col span={12}><Statistic title="年化收益" value={fmtPct(snapshot?.metrics?.cagr)} /></Col>
        <Col span={12}><Statistic title="Sharpe" value={(snapshot?.metrics?.sharpe ?? 0).toFixed(2)} /></Col>
        <Col span={24}><Statistic title="年化波动" value={fmtPct(snapshot?.metrics?.vol)} /></Col>
      </Row>
    </Card>
  )
}
