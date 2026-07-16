import { Card, List, Tag, Typography, Empty, Button, Popconfirm } from 'antd'
import {
  HistoryOutlined, EyeOutlined, DeleteOutlined,
  FileTextOutlined, ClockCircleOutlined,
} from '@ant-design/icons'

const { Title, Text } = Typography

const conclusionColors = {
  '同意开题': 'success',
  '修改后开题': 'warning',
  '重新开题': 'error',
}

export default function HistoryList({ history, onView }) {
  if (!history.length) {
    return (
      <Card style={{
        borderRadius: 16, boxShadow: '0 4px 24px rgba(0,0,0,0.06)',
        border: 'none', maxWidth: 600, margin: '80px auto 0',
      }}>
        <Empty
          image={<HistoryOutlined style={{ fontSize: 64, color: '#cbd5e1' }} />}
          description={<Text type="secondary">暂无审核记录，去上传一份开题报告吧</Text>}
        />
      </Card>
    )
  }

  return (
    <Card
      style={{
        borderRadius: 16, boxShadow: '0 4px 24px rgba(0,0,0,0.06)',
        border: 'none', maxWidth: 900, margin: '0 auto',
      }}
      title={
        <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
          <HistoryOutlined style={{ color: '#4f46e5' }} />
          <span>审核历史记录</span>
          <Tag>{history.length} 条</Tag>
        </div>
      }
    >
      <List
        dataSource={history}
        renderItem={(item) => (
          <List.Item
            style={{
              padding: '16px 20px', borderRadius: 12, marginBottom: 8,
              background: '#fafbfc', border: '1px solid #f1f5f9',
              cursor: 'pointer', transition: 'all 0.2s',
            }}
            onMouseEnter={e => {
              e.currentTarget.style.background = '#f0f4ff'
              e.currentTarget.style.borderColor = '#c7d2fe'
            }}
            onMouseLeave={e => {
              e.currentTarget.style.background = '#fafbfc'
              e.currentTarget.style.borderColor = '#f1f5f9'
            }}
            onClick={() => onView(item)}
          >
            <List.Item.Meta
              avatar={
                <div style={{
                  width: 44, height: 44, borderRadius: 10,
                  background: 'linear-gradient(135deg, #4f46e5, #7c3aed)',
                  display: 'flex', alignItems: 'center', justifyContent: 'center',
                  color: '#fff', fontSize: 18,
                }}>
                  <FileTextOutlined />
                </div>
              }
              title={
                <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                  <Text strong style={{ fontSize: 15 }}>{item.filename}</Text>
                  <Tag color={conclusionColors[item.review_conclusion]}>
                    {item.review_conclusion}
                  </Tag>
                </div>
              }
              description={
                <div style={{ display: 'flex', gap: 16, marginTop: 4 }}>
                  <Text type="secondary">
                    <ClockCircleOutlined style={{ marginRight: 4 }} />
                    {new Date(item.time).toLocaleString('zh-CN')}
                  </Text>
                  <Text strong style={{ color: item.total_score >= 85 ? '#10b981' : item.total_score >= 60 ? '#f59e0b' : '#ef4444' }}>
                    总分: {item.total_score} · {item.score_level}
                  </Text>
                </div>
              }
            />
            <Button type="primary" ghost icon={<EyeOutlined />} size="small">
              查看详情
            </Button>
          </List.Item>
        )}
      />
    </Card>
  )
}
