'use strict'
const $ = id => document.getElementById(id)
const modes = document.querySelectorAll('[data-mode]')
let current = 0, mode = 'raw', timer
const edits = samples.map(s => s.parts.map(p => p.tex))
const displayOnly = $('display')

function notify(message) {
  clearTimeout(timer)
  $('toast').textContent = message
  $('toast').hidden = false
  timer = setTimeout(() => { $('toast').hidden = true }, 1800)
}

function format(tex) {
  if (mode === 'block') return '$$\n' + tex + '\n$$'
  return mode === 'line' ? '$' + tex + '$' : tex
}

async function copy(text) {
  if (!text.trim()) return notify('代码为空')
  try { await navigator.clipboard.writeText(text) }
  catch {
    const temp = document.createElement('textarea')
    temp.value = text
    temp.style.position = 'fixed'
    temp.style.top = '0'
    document.body.append(temp)
    temp.select()
    const ok = document.execCommand('copy')
    temp.remove()
    if (!ok) return notify('请在代码框内手动复制')
  }
  notify('已复制到剪贴板')
}

function locate(i, target) {
  document.querySelectorAll('.selected').forEach(n => n.classList.remove('selected'))
  const box = $('b' + i), card = $('c' + i)
  box.classList.add('selected')
  card.classList.add('selected')
  const dest = target === 'source' ? $('stage') : card
  const pos = dest.getBoundingClientRect()
  if (pos.top < 0 || pos.bottom > innerHeight)
    dest.scrollIntoView({behavior: 'smooth', block: 'center'})
}

function show() {
  const sample = samples[current]
  $('page').textContent = sample.name
  $('source').src = sample.src
  $('source').alt = sample.name + '示例页'
  $('boxes').replaceChildren()
  $('cards').replaceChildren()
  Array.from($('samples').children).forEach((el,i) => el.setAttribute('aria-pressed',i===current))
  const values = edits[current]
  let count = 0
  sample.parts.forEach((part,i) => {
    if (displayOnly.checked && part.kind === 'inline') return
    count++
    const num = String(i + 1).padStart(2,'0')
    const box = document.createElement('button')
    const [x,y,r,b] = part.box
    box.className = 'box ' + part.kind
    box.id = 'b'+i
    box.setAttribute('aria-label','查看公式 '+num)
    Object.assign(box.style,{left:x*100+'%',top:y*100+'%',width:(r-x)*100+'%',height:(b-y)*100+'%'})
    const tag = document.createElement('span')
    tag.textContent = num
    box.append(tag)
    box.onclick = () => locate(i,'card')
    $('boxes').append(box)
    const card = $('card').content.firstElementChild.cloneNode(true)
    card.id = 'c'+i
    card.className = part.kind
    const find = selector => card.querySelector(selector)
    const field = find('textarea')
    field.value = values[i]
    field.setAttribute('aria-label','编辑公式 '+num)
    field.rows = Math.max(1, Math.ceil(field.value.length / (innerWidth < 520 ? 32 : 54)))
    find('.type').textContent = part.kind==='inline' ? '行内公式' : '独立公式'
    find('.id').textContent = num
    find('.id').title = '查看原图位置'
    find('.id').onclick = () => locate(i,'source')
    find('.copy').onclick = () => copy(format(field.value))
    function render() {
      values[i] = field.value
      find('.reset').hidden = field.value === part.tex
      find('.warning').textContent = part.warning
      try {
        katex.render(field.value,find('.preview'),{
          displayMode:true, trust:false, strict:'ignore', maxExpand:500, maxSize:12
        })
      } catch {
        find('.preview').textContent = ''
        find('.warning').textContent = '无法预览，请检查 LaTeX 语法。'
      }
    }
    find('.reset').onclick = () => { field.value = part.tex; render() }
    field.oninput = render
    render()
    $('cards').append(card)
  })
  $('badge').textContent = count
  $('total').textContent = '共 '+sample.parts.length+' 条'
  $('all').disabled = !count
  $('all').textContent = displayOnly.checked ? '复制可见公式' : '复制全部'
  $('overlay').disabled = !count
  if (!count) {
    const empty = document.createElement('div')
    empty.className = 'empty'
    empty.textContent = sample.parts.length ? '本页只有行内公式。' : '未检测到公式，已跳过正文。'
    $('cards').append(empty)
  }
}

samples.forEach((sample,i) => {
  const tab = document.createElement('button')
  const img = document.createElement('img')
  img.src = sample.src
  img.alt = ''
  tab.append(img, sample.name)
  tab.onclick = () => { current=i;show() }
  $('samples').append(tab)
})
modes.forEach(el => el.onclick = () => {
  mode = el.dataset.mode
  modes.forEach(b => b.setAttribute('aria-pressed',el===b))
})
$('all').onclick = () => copy(Array.from(document.querySelectorAll('article textarea'),el=>format(el.value)).join('\n\n'))
$('overlay').onclick = () => {
  $('boxes').hidden = !$('boxes').hidden
  $('overlay').textContent = $('boxes').hidden ? '显示标记' : '隐藏标记'
}
$('guide').onclick = () => $('manual').showModal()
displayOnly.onchange = show
show()
