import React from 'react'
import { Card, Table, Typography } from 'antd'
const { Text } = Typography

function num(v, d = 2) {
  if (v === null || v === undefined || Number.isNaN(v)) return '—'
  return Number(v).toFixed(d)
}

export default function PositionTable({ data }) {
  const columns = [
    { title: '代码', dataIndex: 'code', width: 90, fixed: 'left' },
    { title: '名称', dataIndex: 'name', width: 120, fixed: 'left' },
    { title: '股数', dataIndex: 'shares', width: 90, align: 'right' },
    { title: '成本价', dataIndex: 'cost', width: 90, align: 'right', render: (v) => num(v) },
    { title: '开盘价', dataIndex: 'open', width: 90, align: 'right', render: (v) => num(v) },
    { title: '收盘价', dataIndex: 'close', width: 90, align: 'right', render: (v) => num(v) },
    { title: '持仓市值', dataIndex: 'marketValue', width: 120, align: 'right', render: (v) => num(v) },
    { title: '市值(亿)', dataIndex: 'mcapYi', width: 100, align: 'right', render: (v) => num(v, 2) },
    { title: '天数', dataIndex: 'daysHeld', width: 70, align: 'right' },
    { title: '盈亏率', dataIndex: 'pnlPct', width: 90, align: 'right',
      render: (v) => {
        if (v === null || v === undefined || Number.isNaN(v)) return '—'
        const t = `${v.toFixed(2)}%`
        return v >= 0 ? <Text type="danger">{t}</Text> : <Text type="success">{t}</Text>
      }
    },
    { title: '买入排名', dataIndex: 'buyRank', width: 90, align: 'right' },
    { title: '当前排名', dataIndex: 'curRank', width: 90, align: 'right' },
    { title: '最低排名', dataIndex: 'lowestRank', width: 90, align: 'right' }
  ]

  return (
    <Card className="glass" bordered={false} style={{ height: '100%' }} bodyStyle={{ padding: 0 }}>
      <div style={{ padding: 14, fontWeight: 600, letterSpacing: 0.2 }}>历史模拟持仓快照</div>
      <Table
        size="small"
        rowKey="code"
        columns={columns}
        dataSource={data || []}
        pagination={{ pageSize: 12, showSizeChanger: true }}
        scroll={{ x: 1100 }}
      />
    </Card>
  )
}
