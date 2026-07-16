import { useState, useEffect, useRef } from 'react'
import { ConfigProvider, Layout, Typography, Button, Card, Upload, Progress, Row, Col, Tag, Collapse, List, Space, Divider, Tabs } from 'antd'
import {
  AuditOutlined, CloudUploadOutlined, HistoryOutlined,
  InboxOutlined, LoadingOutlined, FileTextOutlined, BookOutlined,
  BulbOutlined, TrophyOutlined, FormatPainterOutlined,
  DownloadOutlined, MessageOutlined, CaretRightOutlined, WarningOutlined,
  EyeOutlined, ArrowLeftOutlined, CheckCircleOutlined,
  ClockCircleOutlined
} from '@ant-design/icons'
import { PieChart, Pie, Cell, RadarChart, PolarGrid, PolarAngleAxis, PolarRadiusAxis, Radar, BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts'
import zhCN from 'antd/locale/zh_CN'

const { Content } = Layout
const { Title, Text, Paragraph } = Typography
const { Dragger } = Upload
const STORAGE_KEY = 'openproposal_history'

function loadHistory() { try { return JSON.parse(localStorage.getItem(STORAGE_KEY) || '[]') } catch { return [] } }
function saveHistory(items) { localStorage.setItem(STORAGE_KEY, JSON.stringify(items.slice(0, 50))) }

// ── 六维定义 ──
const DIMS = [
  { k: 'structure', label: '结构完整性', icon: <FileTextOutlined />, color: '#2563eb', bg: '#eff6ff', border: '#dbeafe', weight: '20%' },
  { k: 'content', label: '内容质量', icon: <CheckCircleOutlined />, color: '#059669', bg: '#ecfdf5', border: '#d1fae5', weight: '30%' },
  { k: 'reference', label: '参考文献', icon: <BookOutlined />, color: '#b8860b', bg: '#fef9f0', border: '#e8d5a3', weight: '15%' },
  { k: 'innovation', label: '创新性', icon: <BulbOutlined />, color: '#7c3aed', bg: '#f5f3ff', border: '#ede9fe', weight: '15%' },
  { k: 'feasibility', label: '可行性', icon: <TrophyOutlined />, color: '#0891b2', bg: '#ecfeff', border: '#cffafe', weight: '10%' },
  { k: 'format', label: '格式规范', icon: <FormatPainterOutlined />, color: '#be185d', bg: '#fdf2f8', border: '#fce7f3', weight: '10%' },
]
const DIM_LABELS = { structure_check: '结构完整性', content_quality: '内容质量', format_check: '格式规范', reference_check: '参考文献', innovation: '创新性', feasibility: '可行性' }

// ── 环形仪表盘 ──
function GaugeChart({ value, color }) {
  const data = [
    { name: '得分', value: Math.max(value, 1) },
    { name: '剩余', value: Math.max(100 - value, 1) },
  ]
  return (
    <div style={{ position: 'relative', width: 220, height: 190, margin: '0 auto' }}>
      <ResponsiveContainer>
        <PieChart>
          <Pie data={data} cx="50%" cy="95%" innerRadius={72} outerRadius={100}
            startAngle={180} endAngle={0} dataKey="value" stroke="none"
            cornerRadius={10} paddingAngle={2}>
            <Cell fill={color} />
            <Cell fill="#f1f5f9" />
          </Pie>
        </PieChart>
      </ResponsiveContainer>
      <div style={{ position: 'absolute', bottom: 8, left: '50%', transform: 'translateX(-50%)', textAlign: 'center' }}>
        <div className="score-number" style={{ fontSize: 46, fontWeight: 800, color, lineHeight: 1, letterSpacing: -1 }}>{value}</div>
        <div style={{ fontSize: 12, color: '#94a3b8', fontWeight: 500 }}>综合得分</div>
      </div>
      <div style={{ position: 'absolute', left: 4, bottom: -4, fontSize: 10, color: '#cbd5e1' }}>0</div>
      <div style={{ position: 'absolute', right: 4, bottom: -4, fontSize: 10, color: '#cbd5e1' }}>100</div>
    </div>
  )
}

// ── 雷达图 ──
function RadarChartView({ scores }) {
  const data = DIMS.map(d => ({
    dimension: d.label,
    score: scores[d.k] || 0,
    baseline: 60,
  }))
  return (
    <ResponsiveContainer width="100%" height={300}>
      <RadarChart data={data} cx="50%" cy="50%" outerRadius="65%">
        <PolarGrid stroke="#e2e8f0" strokeWidth={1} />
        <PolarAngleAxis dataKey="dimension" tick={{ fontSize: 13, fill: '#475569', fontWeight: 500 }} />
        <PolarRadiusAxis domain={[0, 100]} tick={{ fontSize: 10, fill: '#94a3b8' }} tickCount={6} stroke="none" />
        <Radar name="得分" dataKey="score" stroke="#b8860b" fill="#b8860b" fillOpacity={0.2} strokeWidth={2.5} dot={{ r: 4, fill: '#b8860b' }} />
        <Radar name="合格线(60)" dataKey="baseline" stroke="#d97706" fill="none" strokeWidth={2} strokeDasharray="6 6" dot={false} />
      </RadarChart>
    </ResponsiveContainer>
  )
}

// ── 柱状图 ──
function BarChartView({ scores }) {
  const data = DIMS.map(d => {
    const s = scores[d.k] || 0
    return {
      name: d.label,
      score: s / 10,
      fill: s >= 85 ? '#16a34a' : s >= 60 ? '#d97706' : '#dc2626',
    }
  })
  return (
    <ResponsiveContainer width="100%" height={280}>
      <BarChart data={data} layout="vertical" margin={{ left: 80, right: 40 }}>
        <CartesianGrid strokeDasharray="3 3" stroke="#f1f5f9" />
        <XAxis type="number" domain={[0, 10]} tick={{ fontSize: 12 }} />
        <YAxis type="category" dataKey="name" tick={{ fontSize: 13, fill: '#475569' }} width={80} />
        <Tooltip formatter={v => [`${v.toFixed(1)}`, '得分']} />
        <Bar dataKey="score" radius={[0, 6, 6, 0]} barSize={24}>
          {data.map((entry, i) => <Cell key={i} fill={entry.fill} />)}
        </Bar>
      </BarChart>
    </ResponsiveContainer>
  )
}

// ── 逐条检查卡片 ──
function ChecklistCards({ details }) {
  const allRules = []
  Object.entries(details).forEach(([key, detail]) => {
    if (typeof detail === 'object' && detail.rule_checks) {
      detail.rule_checks.forEach(r => allRules.push({ ...r, agent: key }))
    }
  })
  if (!allRules.length) return null
  return (
    <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(280px, 1fr))', gap: 10 }}>
      {allRules.map((r, i) => {
        const ok = r.pass
        return (
          <div key={i} style={{
            background: ok ? '#ecfdf5' : '#fef2f2',
            borderLeft: `3px solid ${ok ? '#16a34a' : '#dc2626'}`,
            borderRadius: '0 10px 10px 0', padding: '16px 20px', fontSize: 14, lineHeight: 1.7,
          }}>
            <div style={{ fontSize: 15, fontWeight: 700, marginBottom: 4 }}>
              {ok ? '✅' : '❌'} [{r.rule_id || '?'}]
            </div>
            <div style={{ fontWeight: 600, color: '#334155', marginBottom: 4, fontSize: 14 }}>{r.rule || r.section || ''}</div>
            {r.detail && <div style={{ fontSize: 13, color: '#475569', lineHeight: 1.7 }}>{r.detail.slice(0, 200)}</div>}
          </div>
        )
      })}
    </div>
  )
}

// ── 六维分数卡片行 ──
function ScoreCards({ scores }) {
  return (
    <div style={{ display: 'grid', gridTemplateColumns: 'repeat(6, 1fr)', gap: 12 }}>
      {DIMS.map(d => {
        const v = scores[d.k] || 0
        return (
          <div key={d.k} style={{
            background: d.bg, borderRadius: 14, padding: '18px 14px', textAlign: 'center',
            border: `1px solid ${d.border}`,
          }}>
            <div style={{ fontSize: 11, color: '#64748b', marginBottom: 6, fontWeight: 500 }}>{d.label}</div>
            <div className="score-number" style={{ fontSize: 32, fontWeight: 700, color: d.color, marginBottom: 8, lineHeight: 1 }}>{v}</div>
            <div style={{ height: 4, background: '#e2e8f0', borderRadius: 2, overflow: 'hidden' }}>
              <div style={{ width: `${Math.min(v, 100)}%`, height: '100%', background: d.color, borderRadius: 2, transition: 'width 0.8s ease' }} />
            </div>
          </div>
        )
      })}
    </div>
  )
}

function ReferenceAuthenticityPanel({ summary, checks }) {
  if (!summary || !checks?.length) return null

  const statusMeta = {
    verified: { label: '已验证', color: '#16a34a', bg: '#ecfdf5', border: '#bbf7d0' },
    mismatch: { label: '疑似不一致', color: '#d97706', bg: '#fffbeb', border: '#fde68a' },
    not_found: { label: '未检索到', color: '#dc2626', bg: '#fef2f2', border: '#fecaca' },
  }

  return (
    <div style={{ marginTop: 16, display: 'grid', gap: 12 }}>
      <div style={{ background: '#fffaf0', border: '1px solid #f3e1b2', borderRadius: 12, padding: '14px 16px' }}>
        <div style={{ fontWeight: 700, fontSize: 15, color: '#334155', marginBottom: 10 }}>真实性核验汇总</div>
        <Space wrap size={[8, 8]}>
          <Tag color="success">已验证 {summary.verified || 0}</Tag>
          <Tag color="warning">疑似不一致 {summary.mismatch || 0}</Tag>
          <Tag color="error">未检索到 {summary.not_found || 0}</Tag>
          <Text type="secondary">已核验总数 {summary.checked || 0} 条</Text>
        </Space>
      </div>

      <div style={{ display: 'grid', gap: 10 }}>
        {checks.slice(0, 5).map((item, index) => {
          const meta = statusMeta[item?.status] || statusMeta.not_found
          const refIndex = item?.ref_index ?? item?.index ?? '?'
          const detail = item?.detail || '暂无核验说明'
          const doi = item?.doi || ''
          return (
            <div key={`${refIndex}-${item?.status || 'unknown'}-${index}`} style={{
              background: meta.bg,
              border: `1px solid ${meta.border}`,
              borderRadius: 10,
              padding: '12px 14px',
            }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', gap: 12, marginBottom: 6, flexWrap: 'wrap' }}>
                <Text strong style={{ color: '#1e293b' }}>[{refIndex}] {meta.label}</Text>
                {doi ? <Text type="secondary">DOI: {doi}</Text> : null}
              </div>
              <div style={{ fontSize: 13, color: '#475569', lineHeight: 1.7 }}>{detail}</div>
            </div>
          )
        })}
      </div>
    </div>
  )
}

// ══════════════════════════════════════════════════
// 主应用
// ══════════════════════════════════════════════════
export default function App() {
  const [sidebarKey, setSidebarKey] = useState('upload')
  const [taskId, setTaskId] = useState(null)
  const [result, setResult] = useState(null)
  const [status, setStatus] = useState('')
  const [progress, setProgress] = useState('')
  const [filename, setFilename] = useState('')
  const [history, setHistory] = useState(loadHistory)
  const [fromHistory, setFromHistory] = useState(false)
  const [dimTab, setDimTab] = useState('charts')
  const [elapsedSeconds, setElapsedSeconds] = useState(null)
  const elapsedTimerRef = useRef(null)
  const pollingRef = useRef(null)  // 追踪轮询 interval，防止泄漏

  useEffect(() => { saveHistory(history) }, [history])

  // ── 上传 ──
  const handleUpload = async (options) => {
    const { file, onSuccess: onOk } = options
    setFilename(file.name); setStatus('running'); setProgress('上传中…'); setResult(null); setFromHistory(false)
    const form = new FormData(); form.append('file', file)
    try {
      const r = await fetch('/api/upload', { method: 'POST', body: form })
      const data = await r.json()
      if (data.task_id) { setTaskId(data.task_id); onOk(); pollStatus(data.task_id, file.name) }
      else { setStatus('failed'); setProgress(data.detail || '上传失败') }
    } catch { setStatus('failed'); setProgress('网络请求失败，请检查连接') }
  }

  // ── 轮询状态 ──
  const pollStatus = (tid, fname) => {
    // 清除旧轮询和计时器
    if (pollingRef.current) { clearInterval(pollingRef.current); pollingRef.current = null }
    if (elapsedTimerRef.current) { clearInterval(elapsedTimerRef.current); elapsedTimerRef.current = null }
    setElapsedSeconds(null)

    const check = async () => {
      try {
        const r = await fetch(`/api/review/${tid}/status`)
        const s = await r.json(); setStatus(s.status); setProgress(s.progress)
        if (s.elapsed_seconds != null) {
          setElapsedSeconds(s.elapsed_seconds)
        }
        if (s.status === 'completed') {
          if (elapsedTimerRef.current) { clearInterval(elapsedTimerRef.current); elapsedTimerRef.current = null }
          const rr = await fetch(`/api/review/${tid}/result`)
          const res = await rr.json()
          if (res.total_score !== undefined) {
            setResult(res)
            setHistory(prev => {
              if (prev.find(h => h.task_id === tid)) return prev
              return [{ task_id: tid, filename: fname, total_score: res.total_score, review_conclusion: res.review_conclusion, score_level: res.score_level, time: new Date().toISOString() }, ...prev]
            })
          }
          return true
        }
        if (s.status === 'failed') {
          if (elapsedTimerRef.current) { clearInterval(elapsedTimerRef.current); elapsedTimerRef.current = null }
          return true
        }
      } catch {}
      return false
    }
    pollingRef.current = setInterval(async () => { if (await check()) { clearInterval(pollingRef.current); pollingRef.current = null } }, 2000)
    check()
  }

  // ── 查看历史 ──
  const handleViewHistory = (item) => {
    if (item.result) { setResult(item.result); setFilename(item.filename); setTaskId(item.task_id); setStatus('completed'); setFromHistory(true); return }
    // 清除旧的轮询
    if (pollingRef.current) { clearInterval(pollingRef.current); pollingRef.current = null }
    setFilename(item.filename); setTaskId(item.task_id); setStatus('running'); setProgress('加载中…'); setResult(null); setFromHistory(true)
    let retries = 0
    const MAX_HISTORY_RETRIES = 45  // 45s 超时（1s 间隔）
    pollingRef.current = setInterval(async () => {
      try {
        const r = await fetch(`/api/review/${item.task_id}/result`)
        const res = await r.json()
        if (res.total_score !== undefined) {
          setResult(res); setStatus('completed')
          setHistory(prev => prev.map(h => h.task_id === item.task_id ? { ...h, result: res } : h))
          clearInterval(pollingRef.current); pollingRef.current = null
        } else if (res.status === 'failed') {
          setStatus('failed'); setProgress(res.error || res.progress || '审核失败')
          clearInterval(pollingRef.current); pollingRef.current = null
        }
      } catch {}
      retries++
      if (retries >= MAX_HISTORY_RETRIES) {
        clearInterval(pollingRef.current); pollingRef.current = null
        setStatus('failed'); setProgress('加载超时，请刷新重试')
      }
    }, 1000)
  }

  const goBack = () => { setResult(null); setStatus(''); setProgress(''); setFilename(''); setTaskId(null); setFromHistory(false); setElapsedSeconds(null); if (elapsedTimerRef.current) { clearInterval(elapsedTimerRef.current); elapsedTimerRef.current = null }; if (pollingRef.current) { clearInterval(pollingRef.current); pollingRef.current = null }; setSidebarKey(fromHistory ? 'history' : 'upload') }

  const scores = result?.dimension_scores || {}
  const total = result?.total_score || 0
  const conclusion = result?.review_conclusion || ''
  const risk = result?.overall_risk || ''
  const level = result?.score_level || ''
  const details = result?.agent_details || {}
  const referenceDetail = details?.reference_check || {}
  const referenceAuthenticitySummary = result?.reference_authenticity_summary || referenceDetail?.authenticity_summary || null
  const referenceAuthenticityChecks = result?.reference_authenticity_checks || referenceDetail?.authenticity_checks || []
  const totalColor = total >= 85 ? '#16a34a' : total >= 60 ? '#d97706' : '#dc2626'
  const showUploadArea = sidebarKey === 'upload' && status === ''

  return (
    <ConfigProvider locale={zhCN} theme={{
      token: {
        colorPrimary: '#b8860b',
        borderRadius: 8,
        fontFamily: '-apple-system, BlinkMacSystemFont, "Segoe UI", "PingFang SC", "Microsoft YaHei", sans-serif',
        colorBgContainer: '#ffffff',
        colorBorderSecondary: '#f1f5f9',
      },
    }}>
      {/* ═══ 侧边栏 ═══ */}
      <Layout style={{ minHeight: '100vh', background: '#faf9f6' }}>
        <Layout.Sider width={220} breakpoint="lg" collapsedWidth={60}
          style={{ background: '#0f172a', borderRight: '1px solid rgba(184,134,11,0.08)' }}>
          {/* Logo */}
          <div style={{ padding: '24px 20px', display: 'flex', alignItems: 'center', gap: 10, borderBottom: '1px solid rgba(255,255,255,0.06)' }}>
            <div style={{
              width: 34, height: 34, borderRadius: 10,
              background: 'linear-gradient(135deg, #b8860b, #d4a853)',
              display: 'flex', alignItems: 'center', justifyContent: 'center',
              fontSize: 16, color: '#fff', fontWeight: 700,
            }}>文</div>
            <span className="serif-title" style={{ color: '#e5d5b0', fontWeight: 700, fontSize: 15, letterSpacing: 1 }}>论文评审系统</span>
          </div>

          {/* 导航 tabs */}
          <div style={{ padding: '20px 16px', display: 'flex', flexDirection: 'column', gap: 4 }}>
            <div
              onClick={() => { setSidebarKey('upload'); setResult(null); setStatus(''); setProgress(''); setFilename(''); setTaskId(null); setFromHistory(false) }}
              style={{
                padding: '10px 16px', borderRadius: 10, cursor: 'pointer',
                background: sidebarKey === 'upload' ? 'rgba(184,134,11,0.12)' : 'transparent',
                color: sidebarKey === 'upload' ? '#d4a853' : 'rgba(255,255,255,0.5)',
                fontWeight: sidebarKey === 'upload' ? 600 : 400,
                fontSize: 14, display: 'flex', alignItems: 'center', gap: 10,
                transition: 'all 0.15s ease',
              }}>
              <CloudUploadOutlined /> 上传审核
            </div>
            <div
              onClick={() => { setSidebarKey('history'); setResult(null); setStatus(''); setFromHistory(false) }}
              style={{
                padding: '10px 16px', borderRadius: 10, cursor: 'pointer',
                background: sidebarKey === 'history' ? 'rgba(184,134,11,0.12)' : 'transparent',
                color: sidebarKey === 'history' ? '#d4a853' : 'rgba(255,255,255,0.5)',
                fontWeight: sidebarKey === 'history' ? 600 : 400,
                fontSize: 14, display: 'flex', alignItems: 'center', gap: 10,
                transition: 'all 0.15s ease',
              }}>
              <HistoryOutlined /> 历史记录
              {history.length > 0 && (
                <span style={{
                  marginLeft: 'auto', background: 'rgba(255,255,255,0.1)', borderRadius: 10,
                  padding: '1px 8px', fontSize: 11,
                }}>{history.length}</span>
              )}
            </div>
          </div>
        </Layout.Sider>

        <Layout style={{ background: '#faf9f6' }}>
          {/* ═══ 顶部栏 ═══ */}
          <Layout.Header style={{
            background: '#fff', padding: '0 32px', display: 'flex', alignItems: 'center', justifyContent: 'space-between',
            height: 52, borderBottom: '1px solid #ede4d3', boxShadow: '0 1px 4px rgba(0,0,0,0.03)',
          }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
              {result ? (
                <Button type="text" icon={<ArrowLeftOutlined />} onClick={goBack}
                  style={{ color: '#64748b', fontWeight: 500, fontSize: 13 }}>
                  {fromHistory ? '返回历史' : '返回上传'}
                </Button>
              ) : (
                <Text strong style={{ fontSize: 15, color: '#0f172a' }}>
                  {sidebarKey === 'history' ? '审核历史' : status === 'running' ? '审核中…' : '上传开题报告'}
                </Text>
              )}
            </div>
            {result && (
              <Space>
                <Button size="small" icon={<DownloadOutlined />} onClick={async () => {
                  try {
                    const r = await fetch(`/api/review/${taskId}/report`)
                    const data = await r.json()
                    const blob = new Blob([data.report], { type: 'text/markdown;charset=utf-8' })
                    const url = URL.createObjectURL(blob)
                    const a = document.createElement('a')
                    a.href = url; a.download = data.filename || `审核报告.md`
                    a.click(); URL.revokeObjectURL(url)
                  } catch {}
                }}
                  style={{ borderRadius: 8 }}>下载报告</Button>
                <Button size="small" icon={<DownloadOutlined />} onClick={async () => {
                  try {
                    const r = await fetch(`/api/review/${taskId}/report/json`)
                    const data = await r.json()
                    const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' })
                    const url = URL.createObjectURL(blob)
                    const a = document.createElement('a')
                    a.href = url; a.download = `审核结果_${taskId}.json`
                    a.click(); URL.revokeObjectURL(url)
                  } catch {}
                }}
                  style={{ borderRadius: 8 }}>下载 JSON</Button>
              </Space>
            )}
          </Layout.Header>

          {/* ═══ 内容区 ═══ */}
          <Content style={{ padding: 28, maxWidth: 1200, margin: '0 auto', width: '100%' }}>

            {/* ──────── 上传页 ──────── */}
            {showUploadArea && (
              <div className="animate-fade-up" style={{ maxWidth: 680, margin: '48px auto 0' }}>
                {/* 标签 */}
                <div style={{ textAlign: 'center', marginBottom: 12 }}>
                  <span style={{
                    display: 'inline-block', background: '#fef9f0', border: '1px solid #e8d5a3',
                    padding: '5px 18px', borderRadius: 20, fontSize: 12, color: '#8b6914',
                    fontWeight: 500, letterSpacing: 0.5,
                  }}>✨ 8 个 AI Agent 协同审核 · 6 维度全面评估</span>
                </div>

                {/* 标题 */}
                <div style={{ textAlign: 'center', marginBottom: 40 }}>
                  <div className="serif-title" style={{ fontSize: 34, fontWeight: 700, color: '#0f172a', lineHeight: 1.3, marginBottom: 10 }}>
                    本科毕业论文<br />开题报告智能审核
                  </div>
                  <div style={{ fontSize: 15, color: '#64748b', lineHeight: 1.8, maxWidth: 460, margin: '0 auto' }}>
                    严格对齐《开题报告总体要求》与《撰写基本规范》<br />
                    为每一份开题报告提供<strong style={{ color: '#b8860b' }}>专业、客观、全面</strong>的审核意见
                  </div>
                </div>

                {/* 上传卡片 */}
                <Card style={{
                  borderRadius: 18, boxShadow: '0 1px 3px rgba(0,0,0,0.04), 0 12px 40px rgba(0,0,0,0.06)',
                  border: '1px solid #f1f5f9', marginBottom: 28,
                }} bodyStyle={{ padding: '36px 40px' }}>
                  <Dragger accept=".docx,.pdf" maxCount={1} customRequest={handleUpload}
                    style={{ border: '2px dashed #e2e8f0', borderRadius: 16, background: '#fafbfc', padding: '32px 0' }}>
                    <div style={{ width: 68, height: 68, borderRadius: 18, background: 'linear-gradient(135deg, #fef9f0, #fdf3d7)',
                      display: 'flex', alignItems: 'center', justifyContent: 'center', margin: '0 auto 18px',
                      fontSize: 30, border: '2px solid #e8d5a3' }}>📤</div>
                    <p style={{ fontSize: 16, fontWeight: 600, color: '#0f172a', marginBottom: 4 }}>点击或拖拽上传开题报告</p>
                    <p style={{ color: '#94a3b8', fontSize: 13 }}>支持 .docx / .pdf 格式</p>
                  </Dragger>
                </Card>

                {/* 六维图标 */}
                <div style={{ display: 'grid', gridTemplateColumns: 'repeat(6, 1fr)', gap: 12 }}>
                  {DIMS.map(d => (
                    <div key={d.k} style={{
                      background: d.bg, border: `1px solid ${d.border}`, borderRadius: 14,
                      padding: '16px 8px', textAlign: 'center',
                    }}>
                      <div style={{ fontSize: 22, marginBottom: 6 }}>{d.icon}</div>
                      <div style={{ fontSize: 12, color: '#475569', fontWeight: 500 }}>{d.label}</div>
                      <div style={{ fontSize: 11, color: '#94a3b8', marginTop: 2 }}>{d.weight}</div>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {/* ──────── 审核中 ──────── */}
            {status === 'running' && (
              <Card style={{ borderRadius: 16, maxWidth: 460, margin: '80px auto 0', textAlign: 'center', boxShadow: '0 1px 3px rgba(0,0,0,0.04), 0 12px 40px rgba(0,0,0,0.06)', border: '1px solid #f1f5f9' }}>
                <div style={{ padding: 36 }}>
                  <div style={{ fontSize: 44, marginBottom: 20 }}>⏳</div>
                  <div className="serif-title" style={{ fontSize: 17, fontWeight: 600, color: '#0f172a', marginBottom: 4 }}>{filename}</div>
                  <Text type="secondary" style={{ display: 'block', marginBottom: 24, fontSize: 13 }}>{progress}</Text>
                  <div style={{ height: 6, background: '#f1f5f9', borderRadius: 3, overflow: 'hidden', maxWidth: 320, margin: '0 auto' }}>
                    <div className="pulse-dot" style={{ width: '60%', height: '100%', background: 'linear-gradient(90deg, #b8860b, #d4a853)', borderRadius: 3 }} />
                  </div>
                  <div style={{ marginTop: 14, display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 8 }}>
                    <ClockCircleOutlined style={{ color: '#94a3b8', fontSize: 13 }} />
                    <Text type="secondary" style={{ fontSize: 13 }}>
                      {elapsedSeconds != null ? `已耗时 ${elapsedSeconds < 60 ? elapsedSeconds + ' 秒' : Math.floor(elapsedSeconds / 60) + ' 分 ' + Math.round(elapsedSeconds % 60) + ' 秒'}` : '预计剩余 15 秒'}
                    </Text>
                  </div>
                </div>
              </Card>
            )}

            {/* ──────── 失败 ──────── */}
            {status === 'failed' && (
              <Card style={{ borderRadius: 16, maxWidth: 460, margin: '80px auto 0', textAlign: 'center', boxShadow: '0 1px 3px rgba(0,0,0,0.04), 0 12px 40px rgba(0,0,0,0.06)', border: '1px solid #f1f5f9' }}>
                <div style={{ padding: 36 }}>
                  <div style={{ fontSize: 44, marginBottom: 16 }}>⚠️</div>
                  <Title level={4} style={{ color: '#dc2626', marginBottom: 8 }}>审核失败</Title>
                  <Text type="secondary" style={{ display: 'block', marginBottom: 24 }}>{progress}</Text>
                  <Button type="primary" onClick={goBack} style={{ borderRadius: 8, background: '#b8860b', borderColor: '#b8860b' }}>重新上传</Button>
                </div>
              </Card>
            )}

            {/* ──────── 历史记录 ──────── */}
            {sidebarKey === 'history' && !result && (
              <Card className="paper-card" style={{ borderRadius: 14, boxShadow: '0 1px 3px rgba(0,0,0,0.04), 0 8px 24px rgba(0,0,0,0.04)', maxWidth: 800, margin: '0 auto' }}
                title={<div style={{ display: 'flex', alignItems: 'center', gap: 10, fontSize: 15, fontWeight: 600 }}><HistoryOutlined style={{ color: '#b8860b' }} />审核历史<Tag style={{ marginLeft: 4 }}>{history.length} 条</Tag></div>}>
                {history.length === 0 ? (
                  <div style={{ textAlign: 'center', padding: 48 }}><Text type="secondary">暂无记录，去上传一份开题报告吧</Text></div>
                ) : (
                  <List dataSource={history} renderItem={item => (
                    <List.Item style={{
                      padding: '14px 16px', borderRadius: 12, marginBottom: 8, cursor: 'pointer',
                      border: '1px solid #f1f5f9', background: '#fafbfc',
                    }} onClick={() => { handleViewHistory(item); setSidebarKey('upload') }}
                      extra={<Button type="default" size="small" icon={<EyeOutlined />} style={{ borderRadius: 8 }}>查看</Button>}>
                      <List.Item.Meta
                        avatar={<div style={{
                          width: 40, height: 40, borderRadius: 10, background: '#fef9f0',
                          display: 'flex', alignItems: 'center', justifyContent: 'center',
                          fontSize: 18, border: '1px solid #e8d5a3',
                        }}>📄</div>}
                        title={<div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                          <Text strong style={{ fontSize: 14 }}>{item.filename}</Text>
                          <Tag color={item.review_conclusion === '修改后开题' ? 'warning' : item.review_conclusion === '同意开题' ? 'success' : 'error'}>{item.review_conclusion}</Tag>
                        </div>}
                        description={<div style={{ display: 'flex', gap: 16, fontSize: 12 }}>
                          <Text type="secondary"><ClockCircleOutlined /> {new Date(item.time).toLocaleString('zh-CN')}</Text>
                          <Text strong style={{ color: item.total_score >= 85 ? '#16a34a' : item.total_score >= 60 ? '#d97706' : '#dc2626' }}>
                            总分: {item.total_score} · {item.score_level}
                          </Text>
                        </div>}
                      />
                    </List.Item>
                  )} />
                )}
              </Card>
            )}

            {/* ═════════════ 审核结果 ═════════ */}
            {result && (
              <div className="animate-fade-up">
                {/* ── 概览顶栏 ── */}
                <Card style={{ borderRadius: 16, overflow: 'hidden', boxShadow: '0 1px 3px rgba(0,0,0,0.04), 0 12px 40px rgba(0,0,0,0.06)', border: '1px solid #f1f5f9', marginBottom: 20 }} bodyStyle={{ padding: 0 }}>
                  {/* 深色头部 */}
                  <div style={{
                    background: 'linear-gradient(135deg, #0f172a 0%, #1e293b 100%)',
                    padding: '36px 40px 28px', color: '#fff', position: 'relative', overflow: 'hidden',
                  }}>
                    {/* 装饰圆 */}
                    <div style={{ position: 'absolute', top: -80, right: -80, width: 260, height: 260, borderRadius: '50%', border: '1px solid rgba(184,134,11,0.1)', pointerEvents: 'none' }} />
                    <div style={{ position: 'absolute', bottom: -50, left: '35%', width: 140, height: 140, borderRadius: '50%', border: '1px solid rgba(184,134,11,0.06)', pointerEvents: 'none' }} />

                    <div style={{ position: 'relative', zIndex: 1 }}>
                      <div style={{ fontSize: 12, color: 'rgba(255,255,255,0.4)', marginBottom: 12 }}>
                        {fromHistory ? '← 返回历史' : '← 返回上传'}
                      </div>
                      <Row gutter={[32, 16]} align="middle" style={{ marginBottom: 0 }}>
                        <Col flex="auto">
                          <div className="serif-title" style={{ fontSize: 22, fontWeight: 700, marginBottom: 6 }}>{filename}</div>
                          {result?.proposal_info?.student_name && (
                            <div style={{ display: 'flex', gap: 16, flexWrap: 'wrap', color: 'rgba(255,255,255,0.45)', fontSize: 13, marginBottom: 14 }}>
                              <span>👤 {result.proposal_info.student_name}</span>
                              <span>🆔 {result.proposal_info.student_id}</span>
                              <span>📖 {result.proposal_info.major}</span>
                              <span>👨‍🏫 {result.proposal_info.advisor || '—'}</span>
                            </div>
                          )}
                          {/* 结论 + 风险 + 等级 */}
                          <div style={{ display: 'flex', gap: 10, flexWrap: 'wrap', alignItems: 'center' }}>
                            <Tag color={conclusion === '同意开题' ? 'success' : conclusion === '修改后开题' ? 'warning' : 'error'}
                              style={{ fontSize: 15, padding: '5px 22px', borderRadius: 10, fontWeight: 600 }}>
                              {conclusion}
                            </Tag>
                            <span style={{
                              padding: '5px 16px', borderRadius: 10, fontSize: 13,
                              background: risk === 'low' ? 'rgba(16,185,129,0.12)' : risk === 'medium' ? 'rgba(245,158,11,0.12)' : 'rgba(239,68,68,0.12)',
                              color: risk === 'low' ? '#4ade80' : risk === 'medium' ? '#fbbf24' : '#f87171',
                            }}>
                              {risk === 'low' ? '🟢 低风险' : risk === 'medium' ? '🟡 中风险' : '🔴 高风险'}
                            </span>
                            <span style={{ fontSize: 13, color: 'rgba(255,255,255,0.45)' }}>等级: {level}</span>
                            {elapsedSeconds != null && (
                              <span style={{ fontSize: 13, color: 'rgba(255,255,255,0.4)' }}>
                                <ClockCircleOutlined style={{ marginRight: 4 }} />
                                总耗时 {elapsedSeconds < 60 ? elapsedSeconds + ' 秒' : Math.floor(elapsedSeconds / 60) + ' 分 ' + Math.round(elapsedSeconds % 60) + ' 秒'}
                              </span>
                            )}
                            <span style={{ fontSize: 13, color: 'rgba(255,255,255,0.4)' }}>
                              {result?.proposal_info?.reference_count != null && `参考文献 ${result.proposal_info.reference_count} 篇`}
                              {result?.proposal_info?.foreign_reference_count != null && `（外文 ${result.proposal_info.foreign_reference_count} 篇）`}
                            </span>
                          </div>
                        </Col>
                        <Col>
                          <GaugeChart value={total} color={totalColor} />
                        </Col>
                      </Row>
                    </div>
                  </div>

                  {/* 六维得分卡片 */}
                  <div style={{ padding: '24px 40px', background: '#fafbfc' }}>
                    <Text strong style={{ display: 'block', marginBottom: 16, color: '#475569', fontSize: 13 }}>六维评分概览</Text>
                    <ScoreCards scores={scores} />
                  </div>

                  {/* 分隔条 */}
                  <div className="rainbow-bar" />

                  {/* 图表区 */}
                  <div style={{ padding: '24px 40px 28px', background: '#fff' }}>
                    <Tabs activeKey={dimTab} onChange={setDimTab}
                      tabBarStyle={{ marginBottom: 24 }}
                      items={[
                        {
                          key: 'charts', label: '可视化图表',
                          children: (
                            <Row gutter={[24, 16]}>
                              <Col span={12}>
                                <Card size="small" style={{ borderRadius: 12, border: '1px solid #f1f5f9' }}>
                                  <Text strong style={{ display: 'block', marginBottom: 4, color: '#0f172a', fontSize: 14 }}>🎯 六维评分雷达图</Text>
                                  <Text type="secondary" style={{ display: 'block', marginBottom: 14, fontSize: 12 }}>橙色虚线为 60 分合格线</Text>
                                  <RadarChartView scores={scores} />
                                </Card>
                              </Col>
                              <Col span={12}>
                                <Card size="small" style={{ borderRadius: 12, border: '1px solid #f1f5f9' }}>
                                  <Text strong style={{ display: 'block', marginBottom: 4, color: '#0f172a', fontSize: 14 }}>📊 各维度得分对比</Text>
                                  <Text type="secondary" style={{ display: 'block', marginBottom: 14, fontSize: 12 }}>绿 ≥85 · 黄 ≥60 · 红 &lt;60</Text>
                                  <BarChartView scores={scores} />
                                </Card>
                              </Col>
                            </Row>
                          ),
                        },
                        {
                          key: 'checklist', label: '📋 规范逐条检查',
                          children: <ChecklistCards details={details} />,
                        },
                      ]} />
                  </div>
                </Card>

                {/* ── 详情折叠面板 ── */}
                <Card className="hover-lift" style={{ marginBottom: 20, borderRadius: 16, boxShadow: '0 1px 3px rgba(0,0,0,0.04), 0 8px 24px rgba(0,0,0,0.04)', border: '1px solid #f1f5f9' }}
                  title={<div style={{ padding: '4px 0', fontWeight: 600, fontSize: 16, color: '#0f172a' }}>📊 各维度审核详情</div>}>
                  <Collapse expandIcon={({ isActive }) => <CaretRightOutlined rotate={isActive ? 90 : 0} />}
                    items={Object.entries(details).filter(([k]) => DIM_LABELS[k]).map(([key, detail]) => {
                      if (!detail || typeof detail !== 'object') return null
                      const s = detail.score || 0
                      return {
                        key, label: <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}><Text strong style={{ color: '#0f172a' }}>{DIM_LABELS[key]}</Text><Tag color={s >= 85 ? 'success' : s >= 70 ? 'warning' : 'error'}>{s}分</Tag></div>,
                        children: <div style={{ paddingLeft: 16 }}>
                          {detail.summary && <Paragraph style={{ background: '#fefdfb', padding: 18, borderRadius: 8, borderLeft: '3px solid #b8860b', color: '#4a3728', marginBottom: 12, fontSize: 15, lineHeight: 2, fontFamily: '"Noto Serif SC", "PingFang SC", "Microsoft YaHei", serif' }}>{detail.summary}</Paragraph>}
                          {(detail.issues || detail.weaknesses || detail.concerns || []).length > 0 && (
                            <div style={{ marginBottom: 14 }}><Text strong style={{ color: '#b91c1c', fontSize: 14 }}><WarningOutlined /> 问题</Text>
                              <List size="small" dataSource={detail.issues || detail.weaknesses || detail.concerns} renderItem={i => <List.Item style={{ border: 'none', padding: '3px 0', fontSize: 14, color: '#5c4a3a', lineHeight: 1.8 }}>⚠️ {i}</List.Item>} /></div>)}
                          {(detail.suggestions || []).length > 0 && (
                            <div><Text strong style={{ color: '#0f172a', fontSize: 14 }}>💡 建议</Text>
                              <List size="small" dataSource={detail.suggestions} renderItem={sg => <List.Item style={{ border: 'none', padding: '3px 0', fontSize: 14, color: '#5c4a3a', lineHeight: 1.8 }}>💡 {sg}</List.Item>} /></div>)}
                          {key === 'reference_check' ? (
                            <ReferenceAuthenticityPanel
                              summary={referenceAuthenticitySummary}
                              checks={referenceAuthenticityChecks}
                            />
                          ) : null}
                        </div>
                      }
                    }).filter(Boolean)} />
                </Card>

                {/* ── 导师评审意见 ── */}
                <Card className="hover-lift" style={{ borderRadius: 16, boxShadow: '0 1px 3px rgba(0,0,0,0.04), 0 8px 24px rgba(0,0,0,0.04)', border: '1px solid #ede4d3', marginBottom: 20 }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: 10, marginBottom: 18 }}>
                    <div style={{
                      width: 32, height: 32, borderRadius: 9,
                      background: 'linear-gradient(135deg, #b8860b, #d4a853)',
                      display: 'flex', alignItems: 'center', justifyContent: 'center',
                      color: '#fff', fontSize: 14,
                    }}>✎</div>
                    <span className="serif-title" style={{ fontSize: 16, fontWeight: 700, color: '#0f172a' }}>导师评审意见</span>
                  </div>
                  {result?.advisor_opinion ? (
                    <div style={{
                      background: 'linear-gradient(135deg, #fefdfb, #faf8f6)',
                      padding: 28, borderRadius: '0 10px 10px 0', borderLeft: '4px solid #b8860b',
                      lineHeight: 2.2, fontSize: 15, color: '#3d3226', whiteSpace: 'pre-wrap',
                      fontFamily: '"Noto Serif SC", "PingFang SC", "Microsoft YaHei", serif',
                      fontFamily: '"PingFang SC", "Microsoft YaHei", serif',
                    }}>{result.advisor_opinion}</div>
                  ) : <Text type="secondary">暂无</Text>}
                  {/* 关键建议 */}
                  {(result?.key_suggestions || []).length > 0 && (
                    <div style={{ marginTop: 20 }}>
                      <Text strong style={{ display: 'block', marginBottom: 14, color: '#0f172a', fontSize: 15 }}>🔑 关键修改建议</Text>
                      <div style={{ display: 'flex', flexWrap: 'wrap', gap: 12 }}>
                        {(result.key_suggestions || []).map((sg, i) => (
                          <div key={i} style={{
                            background: '#fef9f0', border: '1px solid #e8d5a3', borderRadius: 20,
                            padding: '10px 18px', display: 'flex', gap: 10, alignItems: 'center',
                            fontSize: 14, maxWidth: '100%', lineHeight: 1.7,
                          }}>
                            <span style={{
                              background: '#b8860b', color: '#fff', borderRadius: '50%',
                              width: 24, height: 24, display: 'inline-flex', alignItems: 'center',
                              justifyContent: 'center', fontSize: 12, flexShrink: 0, fontWeight: 600,
                            }}>{i + 1}</span>
                            <span style={{ color: '#5c4a3a', lineHeight: 1.7 }}>{sg}</span>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}
                </Card>
              </div>
            )}

          </Content>
        </Layout>
      </Layout>
    </ConfigProvider>
  )
}
