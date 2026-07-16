import { Card, Collapse, Tag, Typography, Progress } from 'antd'
import { CheckCircleOutlined, CloseCircleOutlined, CaretRightOutlined } from '@ant-design/icons'

const { Title, Text } = Typography

const DIM_LABELS = {
  structure_check: '结构完整性',
  content_quality: '内容质量',
  format_check: '格式规范',
  reference_check: '参考文献',
}

const DIM_COLORS = {
  structure_check: '#6366f1',
  content_quality: '#10b981',
  format_check: '#ec4899',
  reference_check: '#f59e0b',
}

export default function RuleCheckPanel({ result }) {
  const details = result?.agent_details || {}

  const items = Object.entries(details)
    .filter(([k]) => DIM_LABELS[k])
    .map(([key, detail]) => {
      const rules = detail?.rule_checks || []
      if (!rules.length) return null
      const passed = rules.filter(r => r.pass).length
      const total = rules.length
      const pct = Math.round((passed / total) * 100)
      const color = DIM_COLORS[key] || '#4f46e5'

      return {
        key,
        label: (
          <div style={{ display: 'flex', alignItems: 'center', gap: 12, width: '100%' }}>
            <Text strong style={{ fontSize: 14, minWidth: 80 }}>{DIM_LABELS[key]}</Text>
            <Progress
              percent={pct} size="small" strokeColor={color}
              style={{ flex: 1, maxWidth: 300 }}
              format={() => `${passed}/${total}`}
            />
            <Tag color={pct === 100 ? 'success' : pct >= 70 ? 'warning' : 'error'}>
              {pct}%
            </Tag>
          </div>
        ),
        children: (
          <div style={{ maxHeight: 400, overflow: 'auto' }}>
            {rules.map((r, i) => (
              <div key={i} style={{
                display: 'flex', alignItems: 'flex-start', gap: 8,
                padding: '6px 0', borderBottom: '1px solid #f5f5f5',
                fontSize: 13,
              }}>
                {r.pass
                  ? <CheckCircleOutlined style={{ color: '#10b981', marginTop: 2 }} />
                  : <CloseCircleOutlined style={{ color: '#ef4444', marginTop: 2 }} />
                }
                <div style={{ flex: 1 }}>
                  <Text style={{ color: r.pass ? '#374151' : '#ef4444' }}>
                    [{r.rule_id || '?'}] {r.rule || r.section || ''}
                  </Text>
                  {r.detail && (
                    <Text type="secondary" style={{ display: 'block', fontSize: 12, marginTop: 2 }}>
                      {r.detail}
                    </Text>
                  )}
                </div>
              </div>
            ))}
          </div>
        ),
      }
    }).filter(Boolean)

  if (!items.length) return null

  return (
    <Card style={{ marginBottom: 20, borderRadius: 16, boxShadow: '0 4px 24px rgba(0,0,0,0.06)', border: 'none' }}
      title={
        <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
          <span style={{ fontSize: 18 }}>📋</span>
          <span style={{ fontSize: 16, fontWeight: 600, color: '#334155' }}>规范逐条检查清单</span>
        </div>
      }>
      <Collapse
        items={items}
        expandIcon={({ isActive }) => <CaretRightOutlined rotate={isActive ? 90 : 0} />}
        defaultActiveKey={items.filter(i => {
          const rules = details[i.key]?.rule_checks || []
          return rules.some(r => !r.pass)
        }).map(i => i.key)}
        style={{ background: 'transparent', border: 'none' }}
      />
    </Card>
  )
}
