import { Card, Typography, Button, Space, Divider, Tag } from 'antd'
import { DownloadOutlined, MessageOutlined, BulbOutlined } from '@ant-design/icons'

const { Title, Paragraph, Text } = Typography

export default function AdvisorOpinion({ result, taskId }) {
  const opinion = result?.advisor_opinion || ''
  const suggestions = result?.key_suggestions || []

  return (
    <Card
      style={{
        marginBottom: 20, borderRadius: 16,
        boxShadow: '0 4px 24px rgba(0,0,0,0.06)', border: 'none',
      }}
      title={
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
            <MessageOutlined style={{ color: '#4f46e5', fontSize: 18 }} />
            <span style={{ fontSize: 16, fontWeight: 600, color: '#334155' }}>导师评审意见</span>
          </div>
          <Space>
            <Button icon={<DownloadOutlined />} onClick={() => window.open(`/api/review/${taskId}/report`)}
              style={{ borderRadius: 8 }}>
              下载 Markdown
            </Button>
            <Button icon={<DownloadOutlined />} onClick={() => window.open(`/api/review/${taskId}/report/json`)}
              style={{ borderRadius: 8 }}>
              下载 JSON
            </Button>
          </Space>
        </div>
      }
    >
      {opinion ? (
        <div style={{
          background: 'linear-gradient(135deg, #faf5ff 0%, #f0f4ff 100%)',
          padding: 28, borderRadius: 12,
          borderLeft: '4px solid #4f46e5',
          lineHeight: 2.2, fontSize: 14, color: '#475569',
          whiteSpace: 'pre-wrap',
          fontFamily: '"PingFang SC", "Microsoft YaHei", sans-serif',
        }}>
          {opinion}
        </div>
      ) : (
        <Text type="secondary">暂无评审意见</Text>
      )}

      {suggestions.length > 0 && (
        <div style={{ marginTop: 20 }}>
          <Divider />
          <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 12 }}>
            <BulbOutlined style={{ color: '#f59e0b' }} />
            <Text strong style={{ fontSize: 15, color: '#334155' }}>关键修改建议</Text>
          </div>
          <div style={{ display: 'flex', flexWrap: 'wrap', gap: 10 }}>
            {suggestions.map((s, i) => (
              <div key={i} style={{
                background: '#fffbeb', border: '1px solid #fde68a',
                borderRadius: 10, padding: '10px 16px', display: 'flex',
                gap: 8, alignItems: 'flex-start', maxWidth: '100%',
                lineHeight: 1.6, fontSize: 13,
              }}>
                <span style={{
                  background: '#f59e0b', color: '#fff', borderRadius: '50%',
                  width: 22, height: 22, display: 'inline-flex',
                  alignItems: 'center', justifyContent: 'center',
                  fontSize: 12, flexShrink: 0, marginTop: 1,
                }}>
                  {i + 1}
                </span>
                <span style={{ color: '#78350f' }}>{s}</span>
              </div>
            ))}
          </div>
        </div>
      )}
    </Card>
  )
}
