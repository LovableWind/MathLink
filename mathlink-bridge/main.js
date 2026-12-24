const { Plugin } = window[Symbol.for('typora-plugin-core@v2')]

function paste(tex) {
  if (!document.hasFocus()) return false
  for (const host of document.querySelectorAll('#write .CodeMirror')) {
    const cm = host.CodeMirror
    if (!host.closest('.md-math-block,.md-mathblock-panel') || !cm?.hasFocus()) continue
    if (cm.somethingSelected() || cm.listSelections().length !== 1) return false
    cm.replaceSelection(tex, 'end', '+input')
    return true
  }
  const sel = getSelection()
  if (!sel?.isCollapsed || !sel.anchorNode) return false
  const node = sel.anchorNode.nodeType === 1 ? sel.anchorNode : sel.anchorNode.parentElement
  if (!node?.closest('#write script[type="math/tex"]')) return false
  return document.execCommand('insertText', false, tex)
}

export default class MathLinkBridge extends Plugin {
  onload() {
    let generation = 0, handle, active = false, modal, toast, noticeTimer
    const note = text => {
      clearTimeout(noticeTimer)
      toast?.remove()
      toast = document.createElement('div')
      toast.className = 'ml-notice'
      toast.textContent = text
      document.body.append(toast)
      noticeTimer = setTimeout(() => toast.remove(), 3500)
    }
    function off() {
      ++generation
      active = false
      clearTimeout(handle)
      modal?.remove()
      modal = null
    }
    async function start(key) {
      off()
      const current = generation
      active = true
      let last = ''
      async function poll() {
        try {
          const r = await fetch('http://127.0.0.1:8472/bridge', {
            method:'POST', credentials:'omit', cache:'no-store', redirect:'error',
            headers:{'X-Bridge':key,'X-After':String(last)}
          })
          if (!r.ok) throw Error()
          const data = await r.json()
          if (current !== generation) return
          if (last === '') {
            last = data.serial
            note('MathLink 已开启。将光标放在公式内再拍照。')
          } else {
            for (const obj of data.items) {
              last = obj.id
              const part = obj.parts[0]
              if (obj.parts.length !== 1 || obj.warning || part.warning ||
                  !part.tex || /[$<>]|\\(?:href|url|html\w*|require|input|include\w*|def|newcommand|class|style|unicode|write\w*)\b/i.test(part.tex)) {
                note('多条公式或需核对的结果，请在 MathLink 工作台逐条复制。')
              } else if (!paste(part.tex)) {
                note('光标不在可用的公式位置，已保留在 MathLink 工作台。')
              } else {
                note('公式已插入，请核对。Ctrl+Z 可撤销。')
              }
            }
          }
          handle = setTimeout(poll, 350)
        } catch {
          if (current === generation) { off(); note('MathLink 已停止，请检查工作台、令牌与插件网络权限。') }
        }
      }
      poll()
    }
    const toggle = e => {
      if (e.key === 'Escape' && modal) {off();return}
      if (!e.ctrlKey || !e.altKey || e.code !== 'KeyM' || e.repeat) return
      e.preventDefault()
      e.stopImmediatePropagation()
      if (active || modal) { off();note('MathLink 已关闭');return }
      modal = document.createElement('form')
      modal.className = 'ml-connect'
      modal.innerHTML = '<strong>MathLink · 拍照输入</strong><p>在工作台点击「连接 Typora」，将令牌粘贴到下方。仅在当前窗口的公式内自动插入新拍的单条公式。再次按 Ctrl + Alt + M 关闭。</p><input type="password" placeholder="粘贴电脑端令牌" autocomplete="off" required pattern="[0-9a-f]{48}"><button type="submit">开启输入</button><button type="button">取消</button>'
      document.body.append(modal)
      const input = modal.querySelector('input')
      input.focus()
      modal.onsubmit = ev => {ev.preventDefault();start(input.value.trim())}
      modal.querySelector('button[type=button]').onclick = off
    }
    window.addEventListener('keydown', toggle, true)
    this.register(() => {
      off(); clearTimeout(noticeTimer);toast?.remove()
      window.removeEventListener('keydown', toggle, true)
    })
  }
}
