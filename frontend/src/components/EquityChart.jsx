import React from 'react'
import { Card } from 'antd'
import ReactECharts from 'echarts-for-react'

export default function EquityChart({ curve }) {
  const dates = (curve || []).map(x => x.date)
  const values = (curve || []).map(x => x.equity)

  const option = {
    tooltip: { trigger: 'axis' },
    grid: { left: 50, right: 20, top: 30, bottom: 35 },
    xAxis: { type: 'category', data: dates },
    yAxis: { type: 'value', scale: true },
    dataZoom: [{ type: 'inside' }, { type: 'slider', height: 18 }],
    series: [{ type: 'line', data: values, smooth: true, showSymbol: false, lineStyle: { width: 2 } }]
  }

  return (
    <Card className="glass" bordered={false} style={{ height: '100%' }}>
      <div style={{ fontWeight: 600, marginBottom: 10 }}>净值曲线（总资产）</div>
      <ReactECharts option={option} style={{ height: 360 }} />
    </Card>
  )
}
