<template>
  <!-- 悬浮按钮 -->
  <button v-if="!open" class="chat-fab" @click="toggle" title="AI 客服 · 小宝">
    <el-icon :size="24"><Service /></el-icon>
    <span class="fab-badge" v-if="unread">1</span>
  </button>

  <!-- 聊天面板 -->
  <transition name="slide">
    <div v-show="open" class="chat-panel">
      <!-- 头部 -->
      <div class="chat-header">
        <div class="header-left">
          <div class="avatar">宝</div>
          <div>
            <div class="name">小宝 · AI 客服</div>
            <div class="status" :class="statusCls">
              <span class="dot"></span>
              {{ statusText }}
            </div>
          </div>
        </div>
        <div class="header-right">
          <el-button text size="small" @click="clear" title="清空对话">
            <el-icon><Delete /></el-icon>
          </el-button>
          <el-button text size="small" @click="toggle">
            <el-icon><Close /></el-icon>
          </el-button>
        </div>
      </div>

      <!-- 消息区 -->
      <div ref="msgBox" class="chat-messages" @click="onMsgClick">
        <div v-for="(m, i) in messages" :key="i" class="msg-row" :class="m.role">
          <div v-if="m.role === 'assistant'" class="avatar mini">宝</div>
          <div class="bubble">
            <div v-if="m.typing" class="typing-dots">
              <span></span><span></span><span></span>
            </div>
            <template v-else>
              <div
                class="bubble-text"
                :class="{ 'is-md': m.role === 'assistant' }"
                v-html="renderContent(m)"
              ></div>
              <div class="bubble-meta" v-if="m.meta">
                <span v-if="m.meta.intent">{{ intentLabel(m.meta.intent) }}</span>
                <span v-if="m.meta.elapsed_ms"> · {{ m.meta.elapsed_ms }}ms</span>
              </div>
            </template>
          </div>
          <div v-if="m.role === 'user'" class="avatar mini user">我</div>
        </div>
      </div>

      <!-- 快捷推荐 -->
      <div class="quick-row" v-if="messages.length <= 1">
        <button v-for="q in QUICK_QUESTIONS" :key="q" class="quick-btn" @click="send(q)">{{ q }}</button>
      </div>

      <!-- 输入区 -->
      <div class="chat-input">
        <el-input
          v-model="input"
          type="textarea"
          :rows="2"
          :autosize="{ minRows: 2, maxRows: 4 }"
          placeholder="问问小宝：&#10;· 发商品链接，帮你查详情&#10;· 说预算和需求，帮你推荐"
          resize="none"
          :disabled="loading"
          @keydown.enter.exact.prevent="send"
        />
        <el-button type="primary" :loading="loading" @click="send" class="send-btn">
          <el-icon><Promotion /></el-icon>发送
        </el-button>
      </div>
    </div>
  </transition>
</template>

<script setup lang="ts">
import { ref, computed, nextTick } from 'vue'
import { useRouter } from 'vue-router'
import request from '@/api'

type Msg = { role: 'user' | 'assistant'; content: string; typing?: boolean; meta?: any }

const QUICK_QUESTIONS = [
  '推荐一款适合送礼的礼物',
  '预算 200 以内有什么耳机？',
  '帮我看看商品 /product/57 怎么样',
  '你好，你是谁？',
]

const router = useRouter()
const open = ref(false)
const unread = ref(false)
const loading = ref(false)
const input = ref('')
const messages = ref<Msg[]>([
  { role: 'assistant', content: '你好！我是聚宝商城的 AI 客服小宝 🤖\n我可以帮你：\n· 解析商品链接，查看详情\n· 根据预算/场景推荐合适商品\n· 回答购物相关问题' },
])
const msgBox = ref<HTMLElement | null>(null)

const statusCls = computed(() => loading.value ? 'busy' : 'ok')
const statusText = computed(() => loading.value ? '思考中…' : '在线')
function intentLabel(i: string) {
  return ({ link: '商品查询', recommend: '推荐', general: '闲聊' } as Record<string, string>)[i] || i
}

function toggle() { open.value = !open.value; if (open.value) unread.value = false }
function clear() { messages.value = [messages.value[0]] }

// ----- 轻量 Markdown 渲染（白名单，防 XSS）-----
function escapeHtml(s: string): string {
  return s
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;')
}

// 渲染气泡内容：assistant 走 Markdown；user 走纯文本
function renderContent(m: Msg): string {
  if (m.typing) return ''
  if (m.role === 'user') return escapeHtml(m.content).replace(/\n/g, '<br>')
  return renderMd(m.content)
}

// 极简 Markdown：链接 / 加粗 / 嵌套列表 / 换行 / 标题（## / ###）
// 支持两层嵌套：顶层 - 父项 / 子层（缩进） - 子项（推荐理由作为子项）
function renderMd(src: string): string {
  // 1. 先转义，避免注入
  let s = escapeHtml(src)
  // 2. 链接 [text](url)，仅允许站内路径 / http(s) 外链
  s = s.replace(/\[([^\]]+)\]\(([^)]+)\)/g, (_t, text: string, url: string) => {
    const trimmed = (url || '').trim()
    const safeText = (text || '').trim() || trimmed
    if (/^\/(product|products)\//.test(trimmed)) {
      return `<a class="md-link md-link-internal" data-href="${trimmed}" href="javascript:void(0)">${safeText}</a>`
    }
    if (/^https?:\/\//i.test(trimmed)) {
      return `<a class="md-link md-link-external" href="${trimmed}" target="_blank" rel="noopener noreferrer">${safeText}</a>`
    }
    return safeText
  })
  // 3. 加粗 **text**
  s = s.replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>')
  // 4. 行内代码 `code`
  s = s.replace(/`([^`]+)`/g, '<code class="md-code">$1</code>')
  // 5. 商品元信息分离：把"链接后紧跟的 ¥xx（销量 xx）"提取成独立的元信息块
  //    让价格和销量单独成行，布局更美观明显
  //    支持半角/全角括号、销量数字可省略
  s = s.replace(
    /(<a class="md-link[^"]*"[^>]*>[^<]*<\/a>)\s*[¥￥]([\d.]+)\s*[（(]?\s*(?:销量\s*)?(\d+)\s*[）)]?/g,
    (match, link: string, price: string, sales: string) => {
      const metaParts: string[] = [
        `<span class="md-price">¥${price}</span>`,
      ]
      if (sales) metaParts.push(`<span class="md-sales">销量 ${sales}</span>`)
      return `${link}<div class="md-product-meta">${metaParts.join('')}</div>`
    }
  )

  // 5. 行处理：识别嵌套列表（顶层 - / 缩进 - / 数字. / 标题 / 普通段落）
  const lines = s.split(/\r?\n/)
  let html = ''
  let inUl = false      // 顶层 ul 是否开启
  let inOl = false      // 顶层 ol 是否开启
  let inSubUl = false   // 子层 ul 是否开启（嵌套在当前 li 内）
  let openLi = false    // 当前是否有未闭合的 li

  const closeSub = () => { if (inSubUl) { html += '</li></ul>'; inSubUl = false; openLi = false } }
  const closeTop = () => { closeSub(); if (openLi) { html += '</li>'; openLi = false } if (inUl) { html += '</ul>'; inUl = false } if (inOl) { html += '</ol>'; inOl = false } }

  for (const raw of lines) {
    // 缩进的子列表项（2+ 空格 + - / *）
    const subMatch = raw.match(/^(\s{2,}|\t+)([-*])\s+(.*)$/)
    // 顶层无序列表项
    const topUl = raw.match(/^\s*[-*]\s+(.*)$/)
    // 顶层有序列表项
    const topOl = raw.match(/^\s*(\d+)\.\s+(.*)$/)
    // 标题
    const h3 = raw.match(/^###\s+(.*)$/)
    const h2 = raw.match(/^##\s+(.*)$/)

    if (subMatch) {
      // 子项：父 li 必须已开启
      if (!openLi) {
        // 容错：没有父项就直接当顶层
        if (!inUl) { html += '<ul class="md-ul">'; inUl = true }
        html += '<li>'
        openLi = true
      }
      if (!inSubUl) { html += '<ul class="md-sub-ul">'; inSubUl = true }
      html += `<li>${subMatch[3]}</li>`
    } else if (topUl) {
      // 切换列表类型
      if (inOl) { closeTop() }
      if (!inUl) {
        if (openLi) { html += '</li>'; openLi = false }
        html += '<ul class="md-ul">'
        inUl = true
      } else if (inSubUl) {
        // 子列表结束，回到顶层
        html += '</ul></li>'
        inSubUl = false
        openLi = false
        // 紧接新的顶层 li
      }
      if (openLi) { html += '</li>' }
      html += `<li>${topUl[1]}`
      openLi = true
    } else if (topOl) {
      if (inUl) { closeTop() }
      if (!inOl) {
        if (openLi) { html += '</li>'; openLi = false }
        html += '<ol class="md-ol">'
        inOl = true
      } else if (inSubUl) {
        html += '</ul></li>'
        inSubUl = false
        openLi = false
      }
      if (openLi) { html += '</li>' }
      html += `<li>${topOl[2]}`
      openLi = true
    } else if (h3) {
      closeTop()
      html += `<h4 class="md-h">${h3[1]}</h4>`
    } else if (h2) {
      closeTop()
      html += `<h3 class="md-h">${h2[1]}</h3>`
    } else {
      // 普通行：先关闭任何开启的列表
      closeTop()
      if (raw.trim() === '') {
        html += '<br>'
      } else {
        html += `${raw}<br>`
      }
    }
  }
  closeTop()
  return html
}

// 消息区点击事件委托：处理站内链接跳转
function onMsgClick(e: MouseEvent) {
  const target = e.target as HTMLElement
  const link = target.closest('.md-link-internal') as HTMLAnchorElement | null
  if (!link) return
  e.preventDefault()
  const href = link.getAttribute('data-href') || ''
  if (!href) return
  // 关闭面板，避免遮挡目标页
  open.value = false
  router.push(href).catch(() => {
    // 路由跳转失败兜底：刷新打开
    window.location.href = href
  })
}

async function scrollToBottom() {
  await nextTick()
  const el = msgBox.value
  if (el) el.scrollTop = el.scrollHeight
}

async function send(text?: string) {
  // 防御：@click/@keydown 会把事件对象传进来，只接受字符串参数
  const content = (typeof text === 'string' ? text : input.value).trim()
  if (!content || loading.value) return
  input.value = ''
  loading.value = true
  unread.value = false
  messages.value.push({ role: 'user', content })
  // 占位：assistant 正在打字
  messages.value.push({ role: 'assistant', content: '', typing: true })
  await scrollToBottom()

  try {
    // 只带最近 6 轮，控制 token + 3s 内响应
    const history = messages.value
      .slice(-7, -1) // 去掉刚刚加的 typing 占位，取前 6 条
      .filter(m => !m.typing)
      .map(m => ({ role: m.role, content: m.content }))
    // 封装的 request 响应拦截器已解包到业务数据：res = { reply, intent, elapsed_ms, context }
    const payload: any = await request.post('/ai/chat', { message: content, history }, { timeout: 30000 })
    // 替换 typing 占位
    const last = messages.value[messages.value.length - 1]
    if (last && last.typing) {
      last.content = payload?.reply || '抱歉，没收到回复，请稍后再试~'
      last.typing = false
      last.meta = { intent: payload?.intent, elapsed_ms: payload?.elapsed_ms }
    }
  } catch (e: any) {
    const last = messages.value[messages.value.length - 1]
    if (last && last.typing) {
      last.content = '抱歉，连接 AI 服务失败了。请确认 Ollama 正在运行，或稍后再试。'
      last.typing = false
    }
  } finally {
    loading.value = false
    await scrollToBottom()
    if (!open.value) unread.value = true
  }
}

// 暴露给父组件：页面想主动打开（如商品详情页的"问小宝"）
defineExpose({ open, send })
</script>

<style scoped lang="scss">
.chat-fab {
  position: fixed;
  right: 28px;
  bottom: 80px;
  width: 54px;
  height: 54px;
  border-radius: 50%;
  border: none;
  background: linear-gradient(135deg, #e74c3c, #d4af37);
  color: #fff;
  cursor: pointer;
  box-shadow: 0 6px 18px rgba(231, 76, 60, 0.4);
  z-index: 999;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: transform 0.2s, box-shadow 0.2s;
  &:hover { transform: scale(1.06); box-shadow: 0 8px 22px rgba(231, 76, 60, 0.55); }
}
.fab-badge {
  position: absolute;
  top: -4px; right: -4px;
  background: #fff;
  color: #e74c3c;
  font-size: 11px; font-weight: 700;
  min-width: 18px; height: 18px;
  border-radius: 9px;
  display: flex; align-items: center; justify-content: center;
  border: 2px solid #e74c3c;
}

.chat-panel {
  position: fixed;
  right: 28px;
  bottom: 80px;
  width: 400px;
  max-width: calc(100vw - 48px);
  height: 600px;
  max-height: calc(100vh - 120px);
  background: #fff;
  border-radius: 14px;
  box-shadow: 0 12px 40px rgba(0, 0, 0, 0.2);
  z-index: 999;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.slide-enter-active, .slide-leave-active { transition: all 0.25s ease; }
.slide-enter-from, .slide-leave-to { opacity: 0; transform: translateY(20px) scale(0.96); }

.chat-header {
  background: linear-gradient(135deg, #e74c3c, #d4af37);
  color: #fff;
  padding: 14px 16px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-shrink: 0;
  .header-left { display: flex; align-items: center; gap: 10px; }
  .avatar {
    width: 36px; height: 36px; border-radius: 50%;
    background: rgba(255, 255, 255, 0.2);
    display: flex; align-items: center; justify-content: center;
    font-weight: 700; font-size: 16px;
  }
  .name { font-weight: 600; font-size: 15px; }
  .status { font-size: 12px; opacity: 0.9; display: flex; align-items: center; gap: 4px; }
  .dot { width: 6px; height: 6px; border-radius: 50%; background: #4ade80; }
  .status.busy .dot { background: #fbbf24; animation: pulse 1s infinite; }
  @keyframes pulse { 0%,100%{opacity:1;} 50%{opacity:.4;} }
  .header-right { display: flex; gap: 4px; }
}

.chat-messages {
  flex: 1;
  overflow-y: auto;
  padding: 18px 16px 10px;
  background: #fafafa;
  /* 自定义滚动条，更精致 */
  &::-webkit-scrollbar { width: 6px; }
  &::-webkit-scrollbar-track { background: transparent; }
  &::-webkit-scrollbar-thumb {
    background: rgba(0,0,0,0.15);
    border-radius: 3px;
    &:hover { background: rgba(0,0,0,0.25); }
  }
}

.msg-row {
  display: flex;
  gap: 8px;
  margin-bottom: 12px;
  align-items: flex-start;
  &.user { flex-direction: row-reverse; }
}

.avatar.mini {
  width: 28px; height: 28px;
  border-radius: 50%;
  font-size: 13px; font-weight: 600;
  flex-shrink: 0;
  background: linear-gradient(135deg, #e74c3c, #d4af37);
  color: #fff;
  display: flex; align-items: center; justify-content: center;
  &.user { background: #3b82f6; }
}

.bubble {
  max-width: 74%;
  background: #fff;
  border-radius: 14px;
  padding: 14px 18px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.06);
  font-size: 14px;
  line-height: 1.7;
  white-space: normal;
  word-break: break-word;
  .bubble-meta {
    margin-top: 8px;
    padding-top: 6px;
    border-top: 1px dashed #eee;
    font-size: 11px;
    color: #aaa;
  }
}
.user .bubble {
  background: linear-gradient(135deg, #e74c3c, #d4af37);
  color: #fff;
  box-shadow: 0 3px 10px rgba(231, 76, 60, 0.3);
  white-space: pre-wrap;
  padding: 12px 16px;
}

.typing-dots { display: flex; gap: 4px; padding: 4px 0; }
.typing-dots span {
  width: 7px; height: 7px; border-radius: 50%;
  background: #bbb;
  animation: bounce 1.2s infinite ease-in-out;
  &:nth-child(2) { animation-delay: 0.15s; }
  &:nth-child(3) { animation-delay: 0.3s; }
}
@keyframes bounce {
  0%, 80%, 100% { transform: scale(0.6); opacity: 0.5; }
  40% { transform: scale(1); opacity: 1; }
}

.quick-row {
  padding: 8px 12px;
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  background: #fff;
  border-top: 1px solid #f0f0f0;
  flex-shrink: 0;
}
.quick-btn {
  font-size: 12px;
  padding: 4px 10px;
  border-radius: 14px;
  border: 1px solid #e74c3c;
  background: #fff;
  color: #e74c3c;
  cursor: pointer;
  transition: all 0.15s;
  &:hover { background: #e74c3c; color: #fff; }
}

.chat-input {
  border-top: 1px solid #eee;
  padding: 10px 12px;
  display: flex;
  gap: 8px;
  align-items: flex-end;
  background: #fff;
  flex-shrink: 0;
  :deep(.el-textarea__inner) {
    border-radius: 10px;
    border-color: #e0e0e0;
    resize: none;
    font-size: 14px;
    padding: 8px 12px;
  }
  .send-btn { height: 36px; border-radius: 10px; white-space: nowrap; }
}
</style>

<!-- Markdown 渲染样式（非 scoped，能匹配 v-html 渲染的内容） -->
<style lang="scss">
.bubble-text.is-md {
  white-space: normal;
  color: #2c3e50;

  /* 链接：商品卡片式展示，明显区分于普通文字 */
  .md-link {
    display: inline-flex;
    align-items: center;
    gap: 4px;
    /* 与段落文字垂直居中对齐，避免胶囊高度大于行高时产生视觉重叠 */
    vertical-align: middle;
    color: #fff;
    background: linear-gradient(135deg, #e74c3c, #d4af37);
    padding: 2px 10px;
    border-radius: 12px;
    text-decoration: none;
    font-weight: 600;
    font-size: 13px;
    line-height: 1.3;
    cursor: pointer;
    border: 1px solid rgba(231, 76, 60, 0.35);
    box-shadow: 0 1px 3px rgba(231, 76, 60, 0.25);
    transition: transform 0.15s, box-shadow 0.15s, filter 0.15s;
    /* 与前后文字保持间距 */
    margin: 0 4px;
    /* 购物袋 emoji 图标，让链接更醒目 */
    &::before {
      content: '🛍️';
      font-size: 12px;
      margin-right: 2px;
    }
  }

  /* 商品元信息块：价格 + 销量单独成行，明显美观 */
  .md-product-meta {
    display: flex;
    align-items: center;
    gap: 12px;
    flex-wrap: wrap;
    margin-top: 8px;
    padding: 6px 10px;
    background: linear-gradient(90deg, rgba(231, 76, 60, 0.06), rgba(212, 175, 55, 0.06));
    border-left: 2px solid #e74c3c;
    border-radius: 4px;
    .md-price {
      color: #e74c3c;
      font-size: 16px;
      font-weight: 700;
      font-family: 'Helvetica Neue', 'Arial', sans-serif;
      letter-spacing: 0.5px;
      text-shadow: 0 1px 0 rgba(255, 255, 255, 0.5);
      &::before {
        content: '💰';
        font-size: 12px;
        margin-right: 3px;
        opacity: 0.8;
      }
    }
    .md-sales {
      color: #7f8c8d;
      font-size: 12px;
      &::before {
        content: '🔥';
        font-size: 11px;
        margin-right: 3px;
        opacity: 0.7;
      }
    }
  }
  .md-link-internal:hover {
    transform: translateY(-2px);
    filter: brightness(1.1);
    box-shadow: 0 4px 12px rgba(231, 76, 60, 0.45);
  }
  .md-link-external {
    background: linear-gradient(135deg, #2980b9, #1abc9c);
    border-color: rgba(41, 128, 185, 0.35);
    box-shadow: 0 2px 6px rgba(41, 128, 185, 0.3);
    &::before { content: '🔗'; }
    &:hover {
      transform: translateY(-2px);
      filter: brightness(1.1);
      box-shadow: 0 4px 12px rgba(41, 128, 185, 0.45);
    }
  }

  /* 加粗 */
  strong { font-weight: 700; color: #1a1a1a; }

  /* 行内代码 */
  .md-code {
    background: #f5f5f5;
    color: #c7254e;
    padding: 1px 6px;
    border-radius: 4px;
    font-family: 'Consolas', 'Monaco', monospace;
    font-size: 0.9em;
  }

  /* 标题 */
  .md-h {
    margin: 10px 0 6px;
    font-weight: 700;
    color: #1a1a1a;
    line-height: 1.4;
    &:first-child { margin-top: 0; }
  }

  /* 列表 —— 卡片式分组：商品项做成卡片，推荐理由作为子项缩进 */
  .md-ul, .md-ol {
    margin: 8px 0;
    padding-left: 4px;
    list-style: none;
    > li {
      position: relative;
      padding: 8px 12px 8px 22px;
      margin: 6px 0;
      background: #fafafa;
      border-left: 3px solid #e74c3c;
      border-radius: 6px;
      transition: background 0.15s, box-shadow 0.15s;
      box-shadow: 0 1px 2px rgba(0, 0, 0, 0.04);
      &:hover {
        background: #f5f5f5;
        box-shadow: 0 2px 6px rgba(0, 0, 0, 0.06);
      }
      /* 子列表项（推荐理由）—— 更小、缩进、带 💬 图标 */
      .md-sub-ul {
        list-style: none;
        margin: 6px 0 0;
        padding-left: 2px;
        > li {
          background: transparent;
          border-left: none;
          padding: 3px 0 3px 20px;
          margin: 3px 0;
          position: relative;
          color: #555;
          font-size: 13px;
          line-height: 1.6;
          box-shadow: none;
          &:hover { background: transparent; box-shadow: none; }
          &::before {
            content: '💬';
            position: absolute;
            left: 0;
            top: 4px;
            font-size: 11px;
            opacity: 0.7;
          }
        }
      }
    }
  }

  /* 有序列表数字徽章 */
  .md-ol > li {
    counter-increment: ol-counter;
    &::before {
      content: counter(ol-counter);
      position: absolute;
      left: -2px;
      top: 10px;
      width: 18px;
      height: 18px;
      background: linear-gradient(135deg, #e74c3c, #d4af37);
      color: #fff;
      border-radius: 50%;
      font-size: 11px;
      font-weight: 700;
      display: flex;
      align-items: center;
      justify-content: center;
      box-shadow: 0 1px 3px rgba(231, 76, 60, 0.3);
    }
  }
  /* 无序列表圆点 */
  .md-ul > li::before {
    content: '·';
    position: absolute;
    left: 6px;
    top: 4px;
    color: #e74c3c;
    font-weight: 900;
    font-size: 20px;
    line-height: 1;
  }
}
</style>
