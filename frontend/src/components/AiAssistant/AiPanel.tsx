/* ============================================================
   AI 智能助手 — 悬浮球 + 对话浮层
   ============================================================ */
import { useState, useRef, useEffect } from 'react';
import { useAppStore } from '@/store/appStore';

interface ChatMsg { role: 'user' | 'ai'; text: string; }

export default function AiPanel() {
  const { aiPanelOpen, toggleAiPanel, setAiPanelOpen } = useAppStore();
  const [messages, setMessages] = useState<ChatMsg[]>([
    { role: 'ai', text: '你好，我是周易AI智能助手 👋\n我可以帮你：\n• 自然语言描述问题，推荐术数引擎\n• 上传排盘结果，生成通俗解读\n• 整合多引擎结果，做交叉分析\n\n（后期将接入独立智能体服务）' },
  ]);
  const [input, setInput] = useState('');
  const chatRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (chatRef.current) chatRef.current.scrollTop = chatRef.current.scrollHeight;
  }, [messages]);

  const sendMsg = () => {
    const text = input.trim();
    if (!text) return;
    setMessages((prev) => [...prev, { role: 'user', text }]);
    setInput('');
    setTimeout(() => {
      setMessages((prev) => [...prev, {
        role: 'ai',
        text: '这是一个演示回复。后期版本将接入独立智能体服务，为你提供：自然语言问事 / AI解盘 / 多引擎交叉分析 / 起名改名 / 面相AI识别 等能力。',
      }]);
    }, 500);
  };

  const quickAsk = (text: string) => {
    setMessages((prev) => [...prev, { role: 'user', text }]);
    setTimeout(() => {
      setMessages((prev) => [...prev, {
        role: 'ai',
        text: '收到，我已记录你的请求。（真实项目接入 AI / 智能体引用 API 后返回正式回复）',
      }]);
    }, 400);
  };

  return (
    <>
      {/* FAB */}
      <div onClick={toggleAiPanel} title="AI 智能助手（后期接入智能体引用）" style={{
        position: 'fixed', right: 24, bottom: 24, width: 60, height: 60, borderRadius: '50%',
        background: 'linear-gradient(135deg, var(--purple-primary), var(--purple-secondary))',
        border: '2.5px solid var(--gold)', color: '#fff',
        display: 'flex', alignItems: 'center', justifyContent: 'center',
        fontSize: 26, cursor: 'pointer', zIndex: 900,
        animation: 'aiPulse 3s ease-in-out infinite',
        transition: 'all 0.3s ease',
      }}>🤖</div>

      {/* Panel */}
      <div style={{
        position: 'fixed', right: 24, bottom: 96, width: 400, maxHeight: 580,
        height: 'calc(100vh - 150px)',
        background: 'var(--card-bg)', borderRadius: 18,
        boxShadow: 'var(--shadow-lg)', overflow: 'hidden', display: 'flex', flexDirection: 'column',
        zIndex: 950, border: '1px solid rgba(107,63,160,0.12)',
        opacity: aiPanelOpen ? 1 : 0, visibility: aiPanelOpen ? 'visible' : 'hidden',
        transform: aiPanelOpen ? 'translateY(0) scale(1)' : 'translateY(12px) scale(0.98)',
        transition: 'all 0.25s ease',
      }}>
        {/* Header */}
        <div style={{
          background: 'linear-gradient(135deg, var(--purple-primary), var(--purple-secondary))',
          color: '#fff', padding: '14px 18px', display: 'flex', alignItems: 'center',
        }}>
          <div style={{ flex: 1 }}>
            <div style={{ fontWeight: 700, fontSize: 15, display: 'flex', alignItems: 'center', gap: 8 }}>🤖 AI 智能助手</div>
            <div style={{ fontSize: 11, opacity: 0.85, marginTop: 2 }}>后期接入独立智能体 · 自然语言问事 · AI解盘</div>
          </div>
          <button onClick={() => setAiPanelOpen(false)} style={{
            background: 'rgba(255,255,255,0.18)', border: 'none', color: '#fff',
            width: 28, height: 28, borderRadius: '50%', fontSize: 14, cursor: 'pointer',
            display: 'flex', alignItems: 'center', justifyContent: 'center',
          }}>✕</button>
        </div>

        {/* Quick actions */}
        <div style={{ display: 'flex', gap: 6, padding: '10px 14px', borderBottom: '1px solid #f2eef9', background: '#FAF8FF' }}>
          {[
            { label: '🧿 AI解盘', text: 'AI解盘：请上传排盘结果，我将为你生成通俗解读' },
            { label: '❓ AI问事', text: 'AI问事：请用自然语言描述你的问题，我会推荐合适的术数引擎' },
            { label: '⚖️ 交叉分析', text: '交叉分析：请提供生辰，我将整合多引擎结果进行综合运势分析' },
          ].map((q) => (
            <button key={q.label} onClick={() => quickAsk(q.text)} style={{
              flex: 1, padding: '7px 6px', fontSize: 12, textAlign: 'center', borderRadius: 14,
              border: '1px solid rgba(107,63,160,0.15)', background: '#fff', cursor: 'pointer',
              color: 'var(--purple-primary)', fontWeight: 500,
            }}>{q.label}</button>
          ))}
        </div>

        {/* Chat area */}
        <div ref={chatRef} style={{ flex: 1, padding: 14, overflowY: 'auto', display: 'flex', flexDirection: 'column', gap: 10, background: '#FDFBFF' }}>
          {messages.map((msg, i) => (
            <div key={i} style={{
              maxWidth: '78%', padding: '9px 13px', borderRadius: 14, fontSize: 13, lineHeight: 1.55,
              alignSelf: msg.role === 'ai' ? 'flex-start' : 'flex-end',
              background: msg.role === 'ai' ? '#fff' : 'linear-gradient(135deg, var(--purple-primary), var(--purple-secondary))',
              border: msg.role === 'ai' ? '1px solid #eee6fb' : 'none',
              color: msg.role === 'ai' ? 'var(--text)' : '#fff',
              borderTopLeftRadius: msg.role === 'ai' ? 4 : 14,
              borderTopRightRadius: msg.role === 'user' ? 4 : 14,
              whiteSpace: 'pre-wrap', wordWrap: 'break-word',
            }}>{msg.text}</div>
          ))}
        </div>

        {/* Input */}
        <div style={{ padding: '12px 14px', borderTop: '1px solid #f2eef9', display: 'flex', gap: 8, background: '#fff' }}>
          <input value={input} onChange={(e) => setInput(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && sendMsg()}
            placeholder="请输入你的问题..." style={{
              flex: 1, padding: '10px 14px', border: '1px solid #e5def3',
              borderRadius: 22, fontSize: 13, outline: 'none',
            }}
          />
          <button onClick={sendMsg} style={{
            width: 40, height: 40, borderRadius: '50%',
            background: 'linear-gradient(135deg, var(--gold), var(--gold-dark))',
            border: 'none', color: '#3A1F00', fontSize: 16, cursor: 'pointer',
            display: 'flex', alignItems: 'center', justifyContent: 'center',
            fontWeight: 700,
          }}>➤</button>
        </div>
      </div>
    </>
  );
}
