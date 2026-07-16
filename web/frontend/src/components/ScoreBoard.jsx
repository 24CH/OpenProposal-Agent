import { Card, Row, Col, Statistic, Tag, Typography, Button, Progress, Tooltip } from 'antd'
import {
  FileTextOutlined, CheckCircleOutlined, BookOutlined,
  BulbOutlined, TrophyOutlined, FormatPainterOutlined,
  ArrowLeftOutlined, DownloadOutlined, SafetyCertificateOutlined,
} from '@ant-design/icons'

const { Title, Text } = Typography

const DIMENSIONS = [
  { key: 'structure', label: '结构完整性', icon: <FileTextOutlined />, color: '#6366f1', gradient: 'linear-gradient(135deg, #6366f1, #818cf8)' },
  { key: 'content', label: '内容质量', icon: <CheckCircleOutlined />, color: '#10b981', gradient: 'linear-gradient(135deg, #10b981, #34d399)' },
  { key: 'reference', label: '参考文献', icon: <BookOutlined />, color: '#f59e0b', gradient: 'linear-gradient(135deg, #f59e0b, #fbbf24)' },
  { key: 'innovation', label: '创新性', icon: <BulbOutlined />, color: '#8b5cf6', gradient: 'linear-gradient(135deg, #8b5cf6, #a78bfa)' },
  { key: 'feasibility', label: '可行性', icon: <TrophyOutlined />, color: '#06b6d4', gradient: 'linear-gradient(135deg, #06b6d4, #22d3ee)' },
  { key: 'format', label: '格式规范', icon: <FormatPainterOutlined />, color: '#ec4899', gradient: 'linear-gradient(135deg, #ec4899, #f472b6)' },
]

const conclusionConfig = {
  '同意开题': { color: '#10b981', bg: '#ecfdf5', icon: '✅' },
  '修改后开题': { color: '#f59e0b', bg: '#fffbeb', icon: '📝' },
  '重新开题': { color: '#ef4444', bg: '#fef2f2', icon: '🔄' },
}

export default function ScoreBoard({ result, filename, taskId, onBack }) {
  const scores = result?.dimension_scores || {}
  const total = result?.total_score || 0
  const conclusion = result?.review_conclusion || ''
  const risk = result?.overall_risk || ''
  const level = result?.score_level || ''
  const cfg = conclusionConfig[conclusion] || conclusionConfig['修改后开题']

  const totalColor = total >= 85 ? '#10b981' : total >= 60 ? '#f59e0b' : '#ef4444'
  const totalBg = total >= 85 ? '#ecfdf5' : total >= 60 ? '#fffbeb' : '#fef2f2'

  return (
    <Card
      style={{
        marginBottom: 20, borderRadius: 16, overflow: 'hidden',
        boxShadow: '0 4px 24px rgba(0,0,0,0.06)', border: 'none',
      }}
      bodyStyle={{ padding: 0 }}
    >
      {/* 头部总分区 */}
      <div style={{
        background: `linear-gradient(135deg, #1e1b4b 0%, #312e81 50%, #4338ca 100%)`,
        padding: '32px 40px', color: '#fff',
      }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
          <div>
            <Button icon={<ArrowLeftOutlined />} type="text" onClick={onBack}
              style={{ color: 'rgba(255,255,255,0.7)', marginBottom: 16, padding: 0 }}>
              返回上传
            </Button>
            <Title level={2} style={{ color: '#fff', margin: '0 0 4px' }}>
              {filename || '审核报告'}
            </Title>
            <Text style={{ color: 'rgba(255,255,255,0.6)', fontSize: 14 }}>
              OpenProposal-Agent 智能审核
            </Text>
          </div>
          <div style={{ textAlign: 'center' }}>
            <div style={{
              width: 120, height: 120, borderRadius: '50%',
              background: totalBg, display: 'flex', flexDirection: 'column',
              alignItems: 'center', justifyContent: 'center',
              boxShadow: '0 8px 32px rgba(0,0,0,0.3)',
            }}>
              <span style={{ fontSize: 42, fontWeight: 800, color: totalColor }}>{total}</span>
              <span style={{ fontSize: 12, color: '#64748b' }}>/ 100 分</span>
            </div>
            <div style={{ marginTop: 8 }}>
              <Tag color={totalColor} style={{ fontSize: 14, padding: '2px 16px', borderRadius: 20 }}>
                {level}
              </Tag>
            </div>
          </div>
        </div>

        {/* 结论标签 */}
        <div style={{
          display: 'flex', gap: 12, marginTop: 20,
          background: 'rgba(255,255,255,0.1)', borderRadius: 12, padding: '12px 20px',
        }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
            <span style={{ fontSize: 20 }}>{cfg.icon}</span>
            <span style={{ fontSize: 16, fontWeight: 600 }}>{conclusion}</span>
          </div>
          <div style={{ width: 1, background: 'rgba(255,255,255,0.2)' }} />
          <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
            <SafetyCertificateOutlined />
            <span>风险等级: {risk === 'low' ? '🟢 低' : risk === 'medium' ? '🟡 中' : '🔴 高'}</span>
          </div>
          <div style={{ flex: 1 }} />
          <Button ghost size="small" icon={<DownloadOutlined />}
            onClick={() => window.open(`/api/review/${taskId}/report`)}>
            Markdown
          </Button>
          <Button ghost size="small" icon={<DownloadOutlined />}
            onClick={() => window.open(`/api/review/${taskId}/report/json`)}>
            JSON
          </Button>
        </div>
      </div>

      {/* 六维评分卡片 */}
      <div style={{ padding: '24px 40px 32px' }}>
        <Title level={5} style={{ marginBottom: 20, color: '#334155' }}>各维度评分</Title>
        <Row gutter={[16, 16]}>
          {DIMENSIONS.map(({ key, label, icon, color, gradient }) => (
            <Col span={4} key={key}>
              <div style={{
                background: '#fff',
                borderRadius: 12,
                padding: '20px 12px',
                textAlign: 'center',
                border: '1px solid #f1f5f9',
                transition: 'all 0.2s',
                cursor: 'default',
              }}
                onMouseEnter={e => e.currentTarget.style.boxShadow = '0 8px 25px rgba(0,0,0,0.1)'}
                onMouseLeave={e => e.currentTarget.style.boxShadow = 'none'}
              >
                <div style={{
                  width: 48, height: 48, borderRadius: 12,
                  background: gradient,
                  display: 'flex', alignItems: 'center', justifyContent: 'center',
                  margin: '0 auto 12px',
                  fontSize: 22, color: '#fff',
                }}>
                  {icon}
                </div>
                <Text style={{ fontSize: 12, color: '#64748b', display: 'block', marginBottom: 8 }}>
                  {label}
                </Text>
                <Progress
                  type="circle"
                  percent={scores[key] || 0}
                  size={64}
                  strokeColor={color}
                  trailColor="#f1f5f9"
                  format={v => <span style={{ fontSize: 16, fontWeight: 700, color }}>{v}</span>}
                />
              </div>
            </Col>
          ))}
        </Row>
      </div>
    </Card>
  )
}
