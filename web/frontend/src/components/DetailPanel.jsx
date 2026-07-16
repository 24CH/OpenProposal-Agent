import { Card, Collapse, Tag, Typography, List } from 'antd'
import { CaretRightOutlined, WarningOutlined, BulbOutlined } from '@ant-design/icons'

const { Title, Text, Paragraph } = Typography

const DIM_LABELS = {
  structure_check: '结构完整性',
  content_quality: '内容质量',
  format_check: '格式规范',
  reference_check: '参考文献',
  innovation: '创新性评估',
  feasibility: '可行性分析',
}

const DIM_ICONS = {
  structure_check: '📋',
  content_quality: '✅',
  format_check: '🎨',
  reference_check: '📚',
  innovation: '💡',
  feasibility: '🏆',
}

const DIM_COLORS = {
  structure_check: '#6366f1',
  content_quality: '#10b981',
  format_check: '#ec4899',
  reference_check: '#f59e0b',
  innovation: '#8b5cf6',
  feasibility: '#06b6d4',
}

export default function DetailPanel({ result }) {
  const details = result?.agent_details || {}

  const items = Object.entries(details)
    .filter(([k]) => DIM_LABELS[k])
    .map(([key, detail]) => {
      if (!detail || typeof detail !== 'object') return null
      const score = detail.score || 0
      const summary = detail.summary || ''
      const issues = detail.issues || detail.weaknesses || detail.concerns || []
      const suggestions = detail.suggestions || []
      const color = DIM_COLORS[key] || '#4f46e5'

      return {
        key,
        label: (
          <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
            <span style={{ fontSize: 20 }}>{DIM_ICONS[key]}</span>
            <Text strong style={{ fontSize: 15, color: '#334155' }}>{DIM_LABELS[key]}</Text>
            <Tag color={score >= 85 ? 'success' : score >= 70 ? 'warning' : 'error'}>
              {score} 分
            </Tag>
          </div>
        ),
        children: (
          <div style={{ paddingLeft: 30 }}>
            {summary && (
              <Paragraph style={{
                background: '#f8fafc', padding: '12px 16px', borderRadius: 8,
                borderLeft: `3px solid ${color}`, color: '#475569', lineHeight: 1.8,
              }}>
                {summary}
              </Paragraph>
            )}
            {issues.length > 0 && (
              <div style={{ marginTop: 12 }}>
                <Text strong style={{ color: '#ef4444' }}><WarningOutlined /> 存在的问题</Text>
                <List
                  size="small"
                  dataSource={issues}
                  renderItem={i => (
                    <List.Item style={{ padding: '4px 0', border: 'none', color: '#64748b' }}>
                      <span style={{ color: '#ef4444', marginRight: 6 }}>⚠</span> {i}
                    </List.Item>
                  )}
                />
              </div>
            )}
            {suggestions.length > 0 && (
              <div style={{ marginTop: 12 }}>
                <Text strong style={{ color: color }}><BulbOutlined /> 修改建议</Text>
                <List
                  size="small"
                  dataSource={suggestions}
                  renderItem={s => (
                    <List.Item style={{ padding: '4px 0', border: 'none', color: '#64748b' }}>
                      <span style={{ color, marginRight: 6 }}>💡</span> {s}
                    </List.Item>
                  )}
                />
              </div>
            )}
          </div>
        ),
      }
    }).filter(Boolean)

  return (
    <Card
      style={{
        marginBottom: 20, borderRadius: 16,
        boxShadow: '0 4px 24px rgba(0,0,0,0.06)', border: 'none',
      }}
      title={
        <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
          <span style={{ fontSize: 18 }}>📊</span>
          <span style={{ fontSize: 16, fontWeight: 600, color: '#334155' }}>各维度审核详情</span>
        </div>
      }
    >
      <Collapse
        items={items}
        expandIcon={({ isActive }) => <CaretRightOutlined rotate={isActive ? 90 : 0} />}
        defaultActiveKey={items.map(i => i.key)}
        style={{ background: 'transparent', border: 'none' }}
      />
    </Card>
  )
}
