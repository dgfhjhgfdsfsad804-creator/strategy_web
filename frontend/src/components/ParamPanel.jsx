import React from 'react'
import { Card, Row, Col, DatePicker, InputNumber, Slider, Button, Space, Tag, Tooltip, Select } from 'antd'
import dayjs from 'dayjs'

export default function ParamPanel({
  loading,
  simId,
  params,
  onParamsChange,
  onInit,
  onStep,
  onAuto,
  onExport
}) {
  const { RangePicker } = DatePicker
  const rangeVal = [dayjs(params.startDate), dayjs(params.endDate)]

  return (
    <Card className="glass" bordered={false} style={{ marginBottom: 16 }}>
      <Row gutter={[16, 12]} align="middle">
        <Col xs={24} lg={11}>
          <Space wrap>
            <Tooltip title="回测日期范围（按数据库交易日切片）"><span>日期范围</span></Tooltip>
            <RangePicker
              value={rangeVal}
              onChange={(v) => {
                if (!v) return
                onParamsChange({
                  ...params,
                  startDate: v[0].format('YYYY-MM-DD'),
                  endDate: v[1].format('YYYY-MM-DD')
                })
              }}
              allowClear={false}
            />
            <Tooltip title="初始资金（人民币）"><span>初始资金</span></Tooltip>
            <InputNumber
              value={params.initialCash}
              min={10000}
              step={10000}
              style={{ width: 160 }}
              onChange={(v) => onParamsChange({ ...params, initialCash: v || 0 })}
            />
          </Space>
        </Col>

        <Col xs={24} lg={9}>
          <Row gutter={[16, 8]}>
            <Col xs={24} md={8}>
              <div style={{ opacity: 0.9, marginBottom: 6 }}>持仓只数</div>
              <Slider min={1} max={50} value={params.numStocks} onChange={(v) => onParamsChange({ ...params, numStocks: v })} />
            </Col>
            <Col xs={24} md={8}>
              <div style={{ opacity: 0.9, marginBottom: 6 }}>持有天数</div>
              <Slider min={1} max={120} value={params.holdDays} onChange={(v) => onParamsChange({ ...params, holdDays: v })} />
            </Col>
            <Col xs={24} md={8}>
              <div style={{ opacity: 0.9, marginBottom: 6 }}>排名阈值</div>
              <Slider min={0} max={500} value={params.rankBoost} onChange={(v) => onParamsChange({ ...params, rankBoost: v })} />
            </Col>
          </Row>
        </Col>

        <Col xs={24} lg={4} style={{ textAlign: 'right' }}>
          <Space direction="vertical" size={8} style={{ width: '100%' }}>
            <Select
              value={params.riskMode || 'none'}
              onChange={(v) => onParamsChange({ ...params, riskMode: v })}
              style={{ width: '100%' }}
              options={[
                { value: 'microcap_ma', label: '微盘均线风控（MA5<MA20空仓）' },
                { value: 'jan_apr', label: '1月&4月空仓风控' },
                { value: 'none', label: '无风控' }
              ]}
            />
            <Space wrap style={{ justifyContent: 'flex-end' }}>
              {simId ? <Tag color="geekblue">Sim: {simId.slice(0, 8)}</Tag> : <Tag>未开始</Tag>}
              <Button type="primary" loading={loading} onClick={onInit}>开始历史模拟</Button>
              <Button loading={loading} disabled={!simId} onClick={onStep}>前进一天</Button>
              <Button loading={loading} disabled={!simId} onClick={onAuto}>自动演变</Button>
              <Button disabled={!simId} onClick={onExport}>导出交易</Button>
            </Space>
          </Space>
        </Col>
      </Row>
    </Card>
  )
}
