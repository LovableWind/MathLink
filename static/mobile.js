'use strict';
const $=id=>document.getElementById(id)
const native=window.MathLinkNative||window.webkit?.messageHandlers?.mathlink
if(window.MathLinkNative)$('cameraFile').removeAttribute('capture')
let server,pin,ticket,key,stream,mode='multi',readingQR=false,pending=0,last=0,seq=0
const requests=new Map()
function say(t){$('notice').textContent=t}
function stop(){stream?.getTracks().forEach(t=>t.stop());stream=null;$('camera').hidden=true;$('switch').textContent='开启相机'}
function parse(link){
  const m=/^(https:\/\/[\d.]+:8473)\/#([a-f0-9]{64})\.([a-f0-9]{48})$/.exec(link)
  if(!m)throw Error('请扫描工作台上最新的二维码')
  ;[,server,pin,ticket]=m
  readingQR=false;stop();$('scanner').hidden=true;$('login').hidden=false
  $('server').textContent='电脑 · '+server.slice(8)
  $('rescan').hidden=!native;$('webWarning').hidden=!!native;say('')
}
window.receive=(id,status,body)=>{
  const cb=requests.get(id);if(!cb)return
  requests.delete(id)
  if(status!==200)return cb.reject(Error(body||'请检查 Wi-Fi、证书和防火墙'))
  try{cb.resolve(JSON.parse(body))}catch{cb.reject(Error('响应无效'))}
}
async function post(action,values){
  if(native){
    const id=++seq
    return new Promise((resolve,reject)=>{
      requests.set(id,{resolve,reject})
      native.postMessage(JSON.stringify({id,server,pin,action,...values}))
    })
  }
  const r=await fetch('/'+action,{method:'POST',headers:action==='pair'?{'X-Ticket':ticket,'X-Code':values.code}:{'X-Key':key,'X-Mode':values.mode,'Content-Type':'image/jpeg'},body:values.blob})
  if(!r.ok)throw Error((await r.text()).slice(0,120))
  return r.json()
}
function result(data,total){
  if(!data.parts.length){$('results').replaceChildren();say(data.warning||'未检测到公式');return}
  say('已送达 · '+data.parts.length+' 条公式 · '+(total/1000).toFixed(2)+' 秒'+(pending>1?' · 继续识别中':''))
  $('results').replaceChildren()
  for(const [i,p] of data.parts.entries()){
    const code=document.createElement('code'),btn=document.createElement('button')
    code.textContent=p.tex||p.warning
    btn.textContent='复制公式 '+(i+1)
    btn.onclick=async()=>{
      try{await navigator.clipboard.writeText(p.tex);btn.textContent='已复制 ✓'}
      catch{const r=document.createRange();r.selectNodeContents(code);const s=getSelection();s.removeAllRanges();s.addRange(r);btn.textContent=document.execCommand('copy')?'已复制 ✓':'长按代码复制'}
    }
    $('results').append(btn,code)
  }
}
function canvasFrom(im,x,y,w,h,limit){
  const c=document.createElement('canvas'),s=Math.min(1,limit/Math.max(w,h))
  c.width=Math.round(w*s);c.height=Math.round(h*s)
  const g=c.getContext('2d');g.fillStyle='white';g.fillRect(0,0,c.width,c.height);g.drawImage(im,x,y,w,h,0,0,c.width,c.height)
  return c
}
async function submit(c){
  if(pending>=3)return say('已有 3 张待处理，请稍等')
  const captured=mode,t=performance.now()
  pending++;say('正在发送 · '+pending+' 张')
  try{
    const values={mode:captured,key}
    if(native)values.jpeg=c.toDataURL('image/jpeg',.93).split(',')[1]
    else values.blob=await new Promise(ok=>c.toBlob(ok,'image/jpeg',.93))
    const data=await post('photo',values)
    if(data.id>last){last=data.id;result(data,performance.now()-t)}
  }catch(e){say(e.message||'上传失败，请检查连接')}finally{pending--}
}
function frame(scan){
  const v=$('video'),w=v.videoWidth,h=v.videoHeight
  if(!w||!h)return null
  if(scan)return canvasFrom(v,0,0,w,h,850)
  const r=v.getBoundingClientRect(),b=$('guide').getBoundingClientRect()
  const k=Math.min(w/r.width,h/r.height)
  return canvasFrom(v,(w-b.width*k)/2,(h-b.height*k)/2,b.width*k,b.height*k,2000)
}
function decode(c){
  if(!c)return false
  const a=c.getContext('2d').getImageData(0,0,c.width,c.height)
  const qr=jsQR(a.data,a.width,a.height,{inversionAttempts:'dontInvert'})
  if(qr){parse(qr.data);return true}
  return false
}
function tick(){
  if(!readingQR||!stream)return
  try{if(decode(frame(true)))return}catch(e){say(e.message)}
  setTimeout(tick,260)
}
async function camera(qr){
  readingQR=qr
  if(!navigator.mediaDevices?.getUserMedia){
    if(qr)$('cameraFile').click()
    else say(window.MathLinkNative?'按快门恢复相机，或从相册选取图片':'按快门调用系统相机，整张照片将发送到电脑')
    return
  }
  try{
    const s=await navigator.mediaDevices.getUserMedia({audio:false,video:{facingMode:{ideal:'environment'},width:{ideal:2560},height:{ideal:1440}}})
    stop();stream=s;$('video').srcObject=s;$('camera').hidden=false;await $('video').play()
    $('switch').textContent=window.MathLinkNative?'暂停相机':'系统相机'
    say(qr?'请把二维码放在取景框内':'拍摄框内的区域会自动发送')
    if(qr)tick()
  }catch{stop();say('无法开启实时取景。可使用系统相机，拍摄整张图片。');if(qr)$('cameraFile').click()}
}
$('form').onsubmit=async e=>{
  e.preventDefault();$('connect').disabled=true
  try{
    const res=await post('pair',{code:$('code').value,ticket})
    key=res.key;$('code').value='';$('login').hidden=true;$('capture').hidden=false
    $('status').textContent='已连接 · '+server.slice(8).split(':')[0]
    say('已连接，按快门拍照即发送');await camera(false)
  }catch(e){say(e.message)}finally{$('connect').disabled=false}
}
$('scan').onclick=()=>{if(stream)stop();camera(true)}
$('rescan').onclick=()=>{location.reload()}
$('switch').onclick=()=>{if(stream){stop();say(window.MathLinkNative?'按快门恢复相机，或从相册选取图片':'按快门调用系统相机，整张照片将发送到电脑')}else camera(false)}
$('shutter').onclick=()=>{if(!stream){if(window.MathLinkNative)camera(false);else $('cameraFile').click();return}const c=frame(false);if(c)submit(c)}
$('album').onclick=()=>$('albumFile').click()
$('leave').onclick=()=>{stop();location.reload()}
for(const id of ['multi','one'])$(id).onclick=()=>{
  mode=id;$('camera').classList.toggle('single',mode==='one')
  for(const b of ['multi','one'])$(b).classList.toggle('active',mode===b)
  $('tip').textContent=mode==='one'?'对准一条公式，保留上下标和括号。':'对准整组公式，每条会单独生成代码。'
}
for(const input of [$('cameraFile'),$('albumFile')])input.onchange=async()=>{
  const file=input.files[0];input.value='';if(!file)return
  const url=URL.createObjectURL(file)
  try{
    const im=new Image();im.src=url;await im.decode()
    const c=canvasFrom(im,0,0,im.naturalWidth,im.naturalHeight,readingQR?1250:2200)
    if(readingQR){if(!decode(c))say('未找到二维码，请靠近一些再拍')}
    else await submit(c)
  }catch{say('无法读取图片，请换一张 JPEG 或 PNG')}finally{URL.revokeObjectURL(url)}
}
document.onvisibilitychange=()=>{if(document.hidden&&stream)stop()}
if(native)$('scanner').hidden=false
else try{parse(location.href)}catch(e){say(e.message)}
