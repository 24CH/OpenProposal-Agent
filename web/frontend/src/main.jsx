import React from 'react'
import ReactDOM from 'react-dom/client'
import App from './App'
import './App.css'

const root = document.getElementById('root')
if (!root) {
  const h1 = document.createElement('h1')
  h1.textContent = 'Error: #root not found'
  document.body.appendChild(h1)
} else {
  try {
    ReactDOM.createRoot(root).render(
      <React.StrictMode>
        <App />
      </React.StrictMode>
    )
  } catch (e) {
    console.error(e)
    // 使用 textContent 防止 XSS，创建 ErrorBoundary 替代直接替换
    const errorDiv = document.createElement('div')
    errorDiv.style.cssText = 'padding:40px;font-family:sans-serif;text-align:center'
    const h1 = document.createElement('h1')
    h1.textContent = '应用加载失败'
    const pre = document.createElement('pre')
    pre.textContent = e.message
    const btn = document.createElement('button')
    btn.textContent = '刷新页面'
    btn.style.cssText = 'margin-top:16px;padding:8px 20px;border-radius:8px;cursor:pointer'
    btn.onclick = () => window.location.reload()
    errorDiv.appendChild(h1)
    errorDiv.appendChild(pre)
    errorDiv.appendChild(btn)
    root.innerHTML = ''
    root.appendChild(errorDiv)
  }
}
