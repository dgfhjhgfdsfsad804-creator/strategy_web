import React from 'react'
import { ConfigProvider, theme } from 'antd'
import Simulator from './pages/Simulator.jsx'

export default function App() {
  return (
    <ConfigProvider
      theme={{
        algorithm: theme.darkAlgorithm,
        token: { colorPrimary: '#4f46e5', borderRadius: 12 }
      }}
    >
      <div className="app-shell">
        <Simulator />
      </div>
    </ConfigProvider>
  )
}
