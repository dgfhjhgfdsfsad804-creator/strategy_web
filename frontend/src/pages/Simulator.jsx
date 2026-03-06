import React, { useState } from 'react'
import { Layout, Row, Col, Tabs, message } from 'antd'
import dayjs from 'dayjs'
import ParamPanel from '../components/ParamPanel.jsx'
import AssetPanel from '../components/AssetPanel.jsx'
import PositionTable from '../components/PositionTable.jsx'
import LogPanel from '../components/LogPanel.jsx'
import EquityChart from '../components/EquityChart.jsx'
import RulePanel from '../components/RulePanel.jsx'
import { initSim, stepSim, autoSim, exportSimUrl } from '../api/simulator.js'

const { Content } = Layout

export default function Simulator() {
  const [loading, setLoading] = useState(false)
  const [simId, setSimId] = useState(null)
  const [snapshot, setSnapshot] = useState(null)

  const [params, setParams] = useState(() => ({
    startDate: dayjs().subtract(365, 'day').format('YYYY-MM-DD'),
    endDate: dayjs().format('YYYY-MM-DD'),
    initialCash: 1000000,
    numStocks: 10,
    holdDays: 20,
    rankBoost: 50,
    lotSize: 100,
    blacklist: [],
    riskMode: 'none'
  }))

  const onInit = async () => {
    setLoading(true)
    try {
      const res = await initSim(params)
      setSimId(res.simId)
      setSnapshot(null)
      message.success('已初始化历史模拟（参数已应用）')
    } catch (e) {
      message.error(e?.response?.data?.detail || e.message)
    } finally {
      setLoading(false)
    }
  }

  const onStep = async () => {
    if (!simId) return
    setLoading(true)
    try {
      const res = await stepSim(simId)
      setSnapshot(res)
    } catch (e) {
      message.error(e?.response?.data?.detail || e.message)
    } finally {
      setLoading(false)
    }
  }

  const onAuto = async () => {
    if (!simId) return
    setLoading(true)
    try {
      const res = await autoSim(simId, 999999)
      setSnapshot(res)
      message.success('自动演变完成/到达终点')
    } catch (e) {
      message.error(e?.response?.data?.detail || e.message)
    } finally {
      setLoading(false)
    }
  }

  const onExport = () => {
    if (!simId) return
    window.open(exportSimUrl(simId), '_blank')
  }

  return (
    <Layout style={{ background: 'transparent' }}>
      <Content style={{ padding: 18, maxWidth: 1400, margin: '0 auto' }}>
        <div style={{ fontSize: 18, fontWeight: 700, marginBottom: 12, letterSpacing: 0.2 }}>
          量化轮动策略 · 历史模拟工作台
        </div>

        <ParamPanel
          loading={loading}
          simId={simId}
          params={params}
          onParamsChange={setParams}
          onInit={onInit}
          onStep={onStep}
          onAuto={onAuto}
          onExport={onExport}
        />

        <Row gutter={[16, 16]}>
          <Col xs={24} lg={6}><AssetPanel snapshot={snapshot} /></Col>
          <Col xs={24} lg={18}><PositionTable data={snapshot?.positionsSnapshot || []} /></Col>

          <Col xs={24}>
            <Tabs
              defaultActiveKey="log"
              items={[
                { key: 'log', label: '日志', children: <LogPanel text={snapshot?.logText || ''} /> },
                { key: 'equity', label: '净值曲线', children: <EquityChart curve={snapshot?.equityCurve || []} /> },
                { key: 'rules', label: '策略说明', children: <RulePanel params={params} /> }
              ]}
            />
          </Col>
        </Row>
      </Content>
    </Layout>
  )
}
