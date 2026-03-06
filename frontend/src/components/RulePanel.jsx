import React from 'react'
import { Card, Descriptions, Divider, Tag } from 'antd'

function riskLabel(mode) {
  if (mode === 'microcap_ma') return '微盘均线风控（MA5<MA20空仓）'
  if (mode === 'jan_apr') return '1月&4月空仓风控'
  return '无风控'
}

export default function RulePanel({ params }) {
  return (
    <Card className="glass" bordered={false}>
      <div style={{ fontWeight: 700, marginBottom: 8 }}>策略说明</div>

      <Descriptions size="small" column={1}>
        <Descriptions.Item label="选股逻辑">
          按 <strong>总市值 total_mv</strong> 从小到大排序，取靠前股票补齐持仓
        </Descriptions.Item>
        <Descriptions.Item label="交易节奏">
          T 日收盘数据产生信号 → T+1 开盘成交（买入执行会自动缩量，尽量不失败）
        </Descriptions.Item>
      </Descriptions>

      <Divider style={{ margin: '10px 0' }} />

      <Descriptions size="small" column={1}>
        <Descriptions.Item label="持仓只数">
          <Tag color="geekblue">{params?.numStocks}</Tag>
        </Descriptions.Item>
        <Descriptions.Item label="持有天数">
          <Tag color="gold">{params?.holdDays}</Tag>
        </Descriptions.Item>
        <Descriptions.Item label="排名阈值">
          <Tag color="purple">{params?.rankBoost}</Tag>
          <span style={{ opacity: 0.75, marginLeft: 8 }}>（cur_rank - buy_rank ≥ 阈值触发卖出）</span>
        </Descriptions.Item>
        <Descriptions.Item label="风控选择">
          <Tag>{riskLabel(params?.riskMode || 'none')}</Tag>
        </Descriptions.Item>
      </Descriptions>

      <Divider style={{ margin: '10px 0' }} />

      <Descriptions size="small" column={1}>
        <Descriptions.Item label="过滤条件">
          收盘价 &gt; 2；剔除代码前缀 688/30/8/9；剔除名称含 ST/退/PT
        </Descriptions.Item>
        <Descriptions.Item label="买入资金">
          单股资金≈(现金×0.99)/持仓数；按 100 股整数倍下单；若次日开盘价跳空导致现金不足，执行时自动缩量
        </Descriptions.Item>
        <Descriptions.Item label="卖出规则">
          ① 风控触发空仓则全部换出；② 不在股票池强制换出；③ 持有天数≥上限；④ 排名变差超过阈值
        </Descriptions.Item>
      </Descriptions>
    </Card>
  )
}
