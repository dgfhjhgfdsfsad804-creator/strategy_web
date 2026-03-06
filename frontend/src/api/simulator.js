import axios from 'axios'

// 支持 .env 里配置：VITE_API_BASE=http://localhost:8000
const BASE_URL = import.meta.env.VITE_API_BASE || 'http://localhost:8000'

export async function health() {
  const { data } = await axios.get(`${BASE_URL}/api/health`)
  return data
}

// ✅ 关键：把 riskMode 也一起传给后端
export async function initSim(params) {
  const payload = {
    startDate: params.startDate,
    endDate: params.endDate,
    initialCash: params.initialCash,
    numStocks: params.numStocks,
    holdDays: params.holdDays,
    rankBoost: params.rankBoost,
    lotSize: params.lotSize ?? 100,
    blacklist: params.blacklist ?? [],
    riskMode: params.riskMode ?? 'none'
  }
  const { data } = await axios.post(`${BASE_URL}/api/sim/init`, payload)
  return data
}

export async function stepSim(simId) {
  const { data } = await axios.post(`${BASE_URL}/api/sim/step`, null, { params: { simId } })
  return data
}

export async function autoSim(simId, maxSteps = 999999) {
  const { data } = await axios.post(`${BASE_URL}/api/sim/auto`, null, { params: { simId, maxSteps } })
  return data
}

export function exportSimUrl(simId) {
  return `${BASE_URL}/api/sim/export?simId=${encodeURIComponent(simId)}`
}
