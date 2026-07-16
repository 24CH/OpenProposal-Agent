import { useState } from 'react'
import { Card, Upload, Typography, Progress, Alert, Button, Space } from 'antd'
import {
  InboxOutlined, LoadingOutlined, CheckCircleOutlined,
  CloudUploadOutlined, FileTextOutlined,
} from '@ant-design/icons'

const { Dragger } = Upload
const { Title, Text, Paragraph } = Typography

export default function UploadPanel({ onSuccess, status, progress }) {
  const [uploading, setUploading] = useState(false)
  const [filename, setFilename] = useState('')
  const isRunning = status === 'running' || status === 'pending'
  const isDone = status === 'completed'
  const isFailed = status === 'failed'

  // 外部状态优先：如果 status 表明正在运行，显示加载状态
  const showUpload = !isRunning && !isDone && !isFailed && !uploading
  const showLoading = uploading || isRunning

  const handleUpload = async (options) => {
    const { file, onSuccess: onOk } = options
    setUploading(true)
    setFilename(file.name)
    const form = new FormData()
    form.append('file', file)
    try {
      const r = await fetch('/api/upload', { method: 'POST', body: form })
      const data = await r.json()
      if (data.task_id) {
        onSuccess(data.task_id, file.name)
        onOk()
      } else {
        setUploading(false)
      }
    } catch (e) {
      console.error('Upload error:', e)
      setUploading(false)
    }
  }

  if (isFailed) {
    return (
      <Card style={{ borderRadius: 16, maxWidth: 560, margin: '60px auto 0', textAlign: 'center',
        boxShadow: '0 4px 24px rgba(0,0,0,0.06)', border: 'none' }}>
        <Alert type="error" message="审核失败" description={progress}
          style={{ marginBottom: 20, textAlign: 'left' }} showIcon />
        <Button type="primary" onClick={() => setUploading(false)}>重新上传</Button>
      </Card>
    )
  }

  if (showLoading) {
    return (
      <Card style={{ borderRadius: 16, maxWidth: 560, margin: '60px auto 0', textAlign: 'center',
        boxShadow: '0 4px 24px rgba(0,0,0,0.06)', border: 'none' }}>
        <div style={{ padding: '30px 0' }}>
          <LoadingOutlined style={{ fontSize: 56, color: '#4f46e5', marginBottom: 16 }} />
          <Title level={4} style={{ color: '#334155' }}>{filename || '文件上传中...'}</Title>
          <Text type="secondary" style={{ display: 'block', marginBottom: 20 }}>{progress || '正在上传并启动审核...'}</Text>
          <Progress percent={99} status="active" strokeColor="#4f46e5" style={{ maxWidth: 400, margin: '0 auto' }} />
        </div>
      </Card>
    )
  }

  return (
    <div style={{ maxWidth: 640, margin: '40px auto 0' }}>
      <div style={{ textAlign: 'center', marginBottom: 32 }}>
        <div style={{ width: 80, height: 80, borderRadius: 20,
          background: 'linear-gradient(135deg, #4f46e5, #7c3aed)',
          display: 'flex', alignItems: 'center', justifyContent: 'center',
          margin: '0 auto 20px', fontSize: 36, color: '#fff',
          boxShadow: '0 12px 40px rgba(79,70,229,0.3)' }}>
          <CloudUploadOutlined />
        </div>
        <Title level={2} style={{ marginBottom: 8, color: '#1e293b' }}>本科毕业论文开题报告智能审核</Title>
        <Paragraph type="secondary" style={{ fontSize: 16, maxWidth: 480, margin: '0 auto' }}>
          上传你的开题报告，AI 将从结构、内容、格式、文献、创新性、可行性六个维度进行全面审核
        </Paragraph>
      </div>
      <Card style={{ borderRadius: 16, boxShadow: '0 4px 24px rgba(0,0,0,0.06)', border: 'none' }}>
        <Dragger accept=".docx,.pdf" maxCount={1} customRequest={handleUpload}
          style={{ border: '2px dashed #e2e8f0', borderRadius: 12, background: '#fafbfc' }}>
          <p className="ant-upload-drag-icon" style={{ marginBottom: 16 }}>
            <InboxOutlined style={{ fontSize: 48, color: '#4f46e5' }} />
          </p>
          <p style={{ fontSize: 16, fontWeight: 600, color: '#334155' }}>点击或拖拽文件到此区域上传</p>
          <p style={{ color: '#94a3b8', marginTop: 4 }}>支持 .docx 和 .pdf 格式</p>
        </Dragger>
        <div style={{ display: 'flex', gap: 24, marginTop: 24, justifyContent: 'center' }}>
          {[{ icon: <FileTextOutlined />, label: '六维审核', desc: '结构·内容·格式·文献·创新·可行性' },
            { icon: <CheckCircleOutlined />, label: '智能评分', desc: '加权评分 + 风险判定' },
            { icon: <CloudUploadOutlined />, label: '规则检查', desc: '逐条对照开题报告规范' }]
            .map((item, i) => (
              <div key={i} style={{ textAlign: 'center', flex: 1, maxWidth: 180 }}>
                <div style={{ width: 40, height: 40, borderRadius: 10,
                  background: '#f0f4ff', color: '#4f46e5', display: 'flex',
                  alignItems: 'center', justifyContent: 'center', margin: '0 auto 8px', fontSize: 18 }}>
                  {item.icon}
                </div>
                <Text strong style={{ fontSize: 13 }}>{item.label}</Text><br />
                <Text type="secondary" style={{ fontSize: 11 }}>{item.desc}</Text>
              </div>
            ))}
        </div>
      </Card>
    </div>
  )
}
