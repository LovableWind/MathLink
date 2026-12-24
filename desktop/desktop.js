'use strict';
const $=id=>document.getElementById(id)
const key=location.hash.slice(1)
let version=-1, mode='tex', items=[], active=0, seen=0, timer, start, currentImage=0
const edits=new Map()
function msg(t){clearTimeout(timer);$('toast').textContent=t;$('toast').hidden=false;timer=setTimeout(()=>$('toast').hidden=true,3200)}
async function api(path,body){
  const r=await fetch('/api/'+path,{method:'POST',headers:{'X-Admin':key},body})
  if(!r.ok)throw Error((await r.text()).slice(0,120))
  return r.json()
}
function fmt(s){return mode==='block'?'$$\n'+s+'\n$$':mode==='inline'?'$'+s+'$':s}
async function copy(text,btn){
  if(!text.trim())return
  try{await navigator.clipboard.writeText(text)}
  catch{const t=document.createElement('textarea');t.value=text;document.body.append(t);t.select();let ok=document.execCommand('copy');t.remove();if(!ok)return msg('请在代码框内手动复制')}
  const old=btn.textContent;btn.textContent='已复制 ✓';setTimeout(()=>btn.textContent=old,1200)
}
function area(el,[x,y,r,b]){
  Object.assign(el.style,{left:x*100+'%',top:y*100+'%',width:(r-x)*100+'%',height:(b-y)*100+'%'})
}
function paint(){
  const obj=items.find(o=>o.id===active)
  if(!obj)return
  $('title').textContent='图片 '+obj.id+' · '+(!obj.parts.length && obj.status==='pending'?'定位公式中…':obj.parts.length+' 条公式')
  const inlineCount=obj.parts.filter(p=>p.kind==='inline').length
  $('hideLabel').hidden=inlineCount===0
  const hide=$('hideInline').checked&&inlineCount>0
  const visible=obj.parts.length-(hide?inlineCount:0)
  $('note').textContent=hide&&!visible?'本图仅检测到行内公式。取消「只看独立公式」即可查看。':obj.warning
  $('all').textContent=hide?'复制可见公式':'复制全部'
  $('all').disabled=!visible||obj.status!=='ready'
  $('boxes').replaceChildren()
  obj.parts.forEach((p,i)=>{
    const index=i+1, tag=active+':'+i
    let card=$('formula'+index)
    if(!card){
      card=$('tpl').content.firstElementChild.cloneNode(true);card.id='formula'+index
      $('cards').append(card)
    }
    const q=s=>card.querySelector(s)
    const rect=document.createElement('div'), badge=document.createElement('span')
    card.hidden=rect.hidden=hide&&p.kind==='inline'
    rect.className=card.dataset.kind=p.kind||'manual'
    badge.textContent=index;rect.append(badge);area(rect,p.box);$('boxes').append(rect)
    rect.onclick=()=>{card.scrollIntoView({behavior:'smooth',block:'center'});card.classList.add('flash');setTimeout(()=>card.classList.remove('flash'),900)}
    q('b').textContent=(p.kind==='inline'?'行内公式 ':p.kind==='display'?'独立公式 ':'框选公式 ')+String(index).padStart(2,'0')
    if(currentImage===active){
      const img=$('image'),[l,t,r,b]=p.box,c=q('canvas'),w=img.naturalWidth,h=img.naturalHeight
      c.width=(r-l)*w;c.height=(b-t)*h
      c.getContext('2d').drawImage(img,l*w,t*h,c.width,c.height,0,0,c.width,c.height)
    }
    const ta=q('textarea'),btn=q('.copy')
    ta.disabled=btn.disabled=!p.done
    q('small').textContent=p.done?p.ms+' ms':'正在识别…'
    if(!p.done||card.dataset.done)return
    card.dataset.done='yes'
    ta.value=edits.get(tag)??p.tex
    ta.rows=Math.min(9,Math.max(2,Math.ceil(ta.value.length/38)))
    function render(){
      q('.warn').textContent=p.warning
      try{katex.render(ta.value,q('.render'),{displayMode:true,trust:false,maxExpand:500,maxSize:12,strict:'ignore'})}
      catch{q('.render').textContent='';q('.warn').textContent='预览失败，请检查 LaTeX 代码'}
    }
    render()
    ta.oninput=()=>{edits.set(tag,ta.value);render()}
    btn.onclick=()=>copy(fmt(ta.value),btn)
  })
}
async function select(id){
  active=id;currentImage=0;$('hideInline').checked=false
  $('workspace').hidden=!id;$('empty').hidden=!!id
  $('cards').replaceChildren();$('boxes').replaceChildren();$('image').removeAttribute('src')
  if(!id){$('title').textContent='公式识别';return}
  paint()
  try{
    const data=await api('view?id='+id)
    if(id!==active)return
    $('image').onload=()=>{currentImage=id;paint()}
    $('image').src=data.photo
  }catch(e){msg(e.message)}
}
function historyList(){
  $('list').replaceChildren()
  for(const it of items){
    const btn=document.createElement('button')
    btn.textContent='#'+it.id+'  '+it.source+' · '+(it.status==='pending'?'识别中':it.status==='error'?'需重拍':it.parts.length+' 条 / '+(it.ms/1000).toFixed(2)+' s')
    if(active===it.id)btn.className='selected'
    btn.onclick=()=>{select(it.id);historyList()}
    $('list').append(btn)
  }
}
async function poll(){
  if(quitting)return
  try{
    const s=await api('state?v='+version)
    if(quitting)return
    $('upload').disabled=$('demo').disabled=$('example').disabled=s.model!=='ready'
    $('model').textContent={ready:'本地模型就绪',loading:'模型预热中',error:'模型加载失败，请查看终端'}[s.model]
    $('busy').textContent=s.busy?'识别中 · '+s.busy+' 张':''
    $('count').textContent=s.left?s.left+' 秒内有效 · 剩余 '+s.tries+' 次':'已过期，请刷新配对码'
    $('qr').hidden=!s.left
    if(!s.left)$('code').textContent='······'
    if(s.items){
      version=s.version
      $('wait').hidden=s.paired;$('linked').hidden=!s.paired
      $('pairTitle').textContent=s.paired?'手机已配对':'手机配对'
      $('renew').textContent=s.paired?'断开并重新配对':'刷新配对码'
      if(s.qr)$('qr').src=s.qr
      $('code').textContent=s.code||'······'
      $('address').textContent=s.address
      $('finger').textContent=s.pin

      items=s.items
      for(const k of edits.keys())if(!items.some(x=>x.id===Number(k.split(':')[0])))edits.delete(k)
      const newest=items[0]?.id||0
      if(newest>seen||!items.some(x=>x.id===active))select(newest)
      else paint()
      seen=newest;historyList()
    }
  }catch{if(quitting)return;$('model').textContent='服务已关闭，请重新打开 MathLink'}
  if(!quitting)setTimeout(poll,280)
}
$('renew').onclick=async()=>{await api('renew');version=-1}
$('clear').onclick=async()=>{if(confirm('清空工作台的所有图片、识别结果和修改？')){await api('clear');edits.clear();version=-1}}
$('bridge').onclick=async()=>{const b=await api('bridge');await copy(b.key,$('bridge'));msg('插件连接令牌已复制。在 Typora 按 Ctrl + Alt + M 后粘贴。')}
$('all').onclick=()=>copy(Array.from(document.querySelectorAll('.card:not([hidden]) textarea'),t=>fmt(t.value)).join('\n\n'),$('all'))
document.querySelectorAll('[data-mode]').forEach(b=>b.onclick=()=>{mode=b.dataset.mode;document.querySelector('.tabs .selected').classList.remove('selected');b.classList.add('selected')})
async function send(file,one=false){
  if(!file)return
  try{
    const img=await createImageBitmap(file)
    const c=document.createElement('canvas'),scale=Math.min(1,2200/Math.max(img.width,img.height))
    c.width=img.width*scale;c.height=img.height*scale
    const g=c.getContext('2d');g.fillStyle='white';g.fillRect(0,0,c.width,c.height);g.drawImage(img,0,0,c.width,c.height);img.close()
    const body=await new Promise(ok=>c.toBlob(ok,'image/jpeg',.94))
    const r=await fetch('/api/image',{method:'POST',headers:{'X-Admin':key,'X-Mode':one?'one':'multi'},body})
    if(!r.ok)msg(await r.text())
  }catch(e){msg('无法导入，请选择 JPEG 或 PNG 图片')}
}
$('upload').onclick=()=>$('file').click()
$('file').onchange=e=>{send(e.target.files[0]);e.target.value=''}
$('hideInline').onchange=paint
$('example').onclick=async()=>send(await (await fetch('/lesson.png')).blob())
document.ondragover=e=>e.preventDefault()
document.ondrop=e=>{e.preventDefault();send(e.dataTransfer.files[0])}
document.onpaste=e=>{if(e.clipboardData.files[0]){e.preventDefault();send(e.clipboardData.files[0])}}
const stage=$('stage')
function point(e){const a=stage.getBoundingClientRect();return [(e.clientX-a.left)/a.width,(e.clientY-a.top)/a.height].map(x=>Math.max(0,Math.min(1,x)))}
function selection(e){const [x,y]=point(e),[u,v]=start;return [Math.min(x,u),Math.min(y,v),Math.max(x,u),Math.max(y,v)]}
function crop([x,y,r,b]){
  if(!currentImage)return
  const img=$('image'),c=document.createElement('canvas'),w=img.naturalWidth,h=img.naturalHeight
  c.width=(r-x)*w;c.height=(b-y)*h
  if(c.width<12||c.height<12)return
  c.getContext('2d').drawImage(img,x*w,y*h,c.width,c.height,0,0,c.width,c.height)
  c.toBlob(blob=>send(blob,true))
}
$('whole').onclick=()=>crop([0,0,1,1])
stage.onpointerdown=e=>{if(e.target.tagName==='SPAN')return;start=point(e);stage.setPointerCapture(e.pointerId)}
stage.onpointermove=e=>{if(start){area($('draw'),selection(e));$('draw').hidden=false}}
stage.onpointerup=e=>{if(start)crop(selection(e));start=null;$('draw').hidden=true}
stage.onpointercancel=()=>{start=null;$('draw').hidden=true}
let current='',choice='',quitting=false
function showNetwork(n){
  current=n.ip
  choice=current
  $('netName').textContent=(n.ports.find(row=>row.ip===n.ip)?.name||'已选择')+(n.online?' · '+n.ip:'')
  $('online').hidden=!n.online
  $('offline').hidden=n.online
  $('why').textContent=n.error||'当前仅支持电脑导入。连接 Wi-Fi 后，点击下方按钮重新检测。'
  $('netErr').textContent=n.error||''
  $('options').replaceChildren()
  n.ports.forEach((p,i)=>{
    const b=document.createElement('button')
    const name=document.createElement('strong'),desc=document.createElement('span'),badge=document.createElement('em')
    name.textContent=p.name
    desc.textContent=p.ip==='127.0.0.1'?'停用手机连接，保留电脑识别':p.ip
    badge.textContent=p.ip===n.ip?'使用中':i===0&&p.wifi?'推荐':p.wifi?'Wi-Fi':''
    b.append(name,desc,badge)
    b.className=p.ip===n.ip?'chosen':''
    b.onclick=()=>{choice=p.ip;for(const e of $('options').children)e.classList.toggle('chosen',e===b);$('apply').disabled=choice===current}
    $('options').append(b)
  })
  $('apply').disabled=true
}
async function networks(open){
  if(open&&!$('network').open)$('network').showModal()
  try{showNetwork(await api('networks'))}catch(e){$('netErr').textContent=e.message}
}
for(const id of ['netCurrent','netOpen','retry','refresh'])$(id).onclick=()=>networks(true)
$('cancel').onclick=()=>$('network').close()
$('apply').onclick=async()=>{
  $('apply').disabled=true
  try{
    showNetwork(await api('switch?ip='+encodeURIComponent(choice)))
    version=-1
    $('network').close()
    msg(current==='127.0.0.1'?'手机连接已关闭':'已切换网络，请重新扫码')
  }catch(e){$('netErr').textContent=e.message;$('apply').disabled=false}
}
for(const id of ['iphone','android'])$(id).onclick=()=>{
  $('iphone').classList.toggle('selected',id==='iphone')
  $('android').classList.toggle('selected',id==='android')
  $('faq').hidden=id!=='iphone'
  $('guide').textContent=id==='iphone'?'打开 iPhone「相机」扫码，用 Safari 打开链接，再输入配对码。':'打开安卓 MathLink，点击「扫描二维码」后输入配对码。'
}
$('demo').onclick=()=>$('file').click()
$('exit').onclick=()=>$('leave').showModal()
$('stay').onclick=()=>$('leave').close()
$('bye').onclick=async()=>{
  try{
    await api('quit')
    quitting=true
    $('leave').close()
    document.querySelector('main').remove()
    document.querySelector('header').textContent='MathLink 已退出，手机连接已断开。可以关闭此窗口。'
  }catch{$('leave').close();msg('本地服务已停止，可以关闭窗口。')}
}
networks(false)
poll()
