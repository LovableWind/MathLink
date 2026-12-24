"""Offline, CPU-only OCR. One model instance, one inference worker."""
import hashlib
from io import BytesIO
from pathlib import Path
from time import perf_counter

ROOT = Path(__file__).resolve().parent


def check_models():
    for line in (ROOT/'models.sha256').read_text().splitlines():
        digest, name = line.split()
        with (ROOT/name).open('rb') as f:
            if hashlib.file_digest(f, 'sha256').hexdigest() != digest:
                raise ValueError(f'Damaged file: {name}')


def load(data):
    from PIL import Image, ImageOps
    with Image.open(BytesIO(data), formats=('JPEG', 'PNG')) as pic:
        if pic.width * pic.height > 20_000_000 or min(pic.size)<12:
            raise ValueError('图片尺寸不合适，请先裁剪')
        pic.thumbnail((2304,2304))
        pic = ImageOps.exif_transpose(pic).convert('RGBA')
        white = Image.new('RGB',pic.size,'white')
        white.paste(pic,mask=pic.getchannel('A'))
        return white


def tidy(text):
    import re
    s = text.strip()
    for op in ('sin','cos','tan','lim','log','ln','max','min','exp','det'):
        s = re.sub(r'\\operatorname\*? *\{ *'+' *'.join(op)+r' *\}',lambda _: '\\'+op+' ',s)
    s = re.sub(r' +([{}^_])', r'\1', s)
    s = re.sub(r'([{^_]) +', r'\1',s)
    s = re.sub(r'\\\\\s*(?=\\end\{)', '',s)
    if s.startswith(r'\begin{aligned}') and s.endswith(r'\end{aligned}'):
        body=s[15:-13].strip()
        if '&' not in body and r'\\' not in body:
            s=body
    return s.strip()


def overlap(a,b):
    x,y,r,d=a
    l,t,u,v=b
    inter=max(0,min(r,u)-max(x,l))*max(0,min(d,v)-max(y,t))
    return inter / max(1,min((r-x)*(d-y),(u-l)*(v-t)))


def split_neighbors(pic, box):
    """Only consider a split if two large regions have a clear vertical gutter."""
    import numpy as np
    x,y,r,b=box
    if (r-x)<2.3*(b-y):
        return [box]
    gray=np.asarray(pic.crop(box).convert('L'))
    mask=gray < min(170, np.percentile(gray,85)*.68)
    ink=np.any(mask,axis=0)
    rows=np.flatnonzero(np.any(mask,axis=1))
    if not len(rows):
        return [box]
    height=int(rows[-1]-rows[0]+1)
    gaps=np.flatnonzero(np.diff(np.r_[False,~ink,False])).reshape(-1,2)
    cuts=[0]
    for a,z in gaps:
        middle=int((a+z)//2)
        if z-a < max(20,.70*height) or a-cuts[-1]<.92*height or len(ink)-z<.92*height:
            continue
        # Both sides must contain several separate symbols. Avoid splitting
        # wide spaces inside a single matrix or next to an equation number.
        def substantial(part):
            runs=np.count_nonzero(np.diff(np.r_[False,part,False]))//2
            return runs>=3 and part.sum()>.36*height
        if substantial(ink[cuts[-1]:a]) and substantial(ink[z:]):
            cuts.append(middle)
    cuts.append(len(ink))
    return [(x+lo,y,x+hi,b) for lo,hi in zip(cuts,cuts[1:])]


def sorted_boxes(boxes):
    pending=sorted(boxes,key=lambda b:b[1])
    out=[]
    while pending:
        top=pending[0]
        row=[b for b in pending if b[1] < top[1]+(top[3]-top[1])*.52]
        out.extend(sorted(row,key=lambda b:b[0]))
        pending=[b for b in pending if b not in row]
    return out


class Engine:
    def __init__(self):
        check_models()
        import os
        import onnxruntime as ort
        from tokenizers import Tokenizer
        opts=ort.SessionOptions()
        opts.intra_op_num_threads=min(4,os.cpu_count() or 2)
        opts.add_session_config_entry('session.intra_op.allow_spinning','0')
        folder=ROOT/'models'
        def net(name):
            return ort.InferenceSession(str(folder/(name+'.onnx')),opts,providers=['CPUExecutionProvider'])
        self.enc=net('encoder_model')
        self.proj=net('kv')
        self.dec=net('decoder')
        self.det=net('pix2text-mfd-1.5')
        self.tok=Tokenizer.from_file(str(folder/'tokenizer.json'))
        self.run((ROOT/'static/demo.png').read_bytes(),False)

    def boxes(self,pic):
        import numpy as np
        from PIL import Image
        w,h=pic.size
        factor=768/max(w,h)
        a,b=round(w*factor),round(h*factor)
        if min(a,b)<8:
            return []
        canvas=Image.new('RGB',((a+31)//32*32,(b+31)//32*32),(114,114,114))
        canvas.paste(pic.resize((a,b),Image.Resampling.BILINEAR))
        arr=np.asarray(canvas,dtype=np.float32).transpose(2,0,1)[None]/255
        out=self.det.run(None,{'images':arr})[0][0].T
        conf=out[:,4:].max(axis=1)
        rects=[]
        labels={}
        for i in np.argsort(-conf)[:500]:
            if conf[i]<.34:
                break
            x,y,dx,dy=out[i,:4]/factor
            inline=out[i,4]>out[i,5]
            pad=min(14,max(4,dy*.085))
            side=0 if inline else pad
            box=(max(0,int(x-dx/2-side)),max(0,int(y-dy/2-pad)),
                 min(w,int(x+dx/2+side)),min(h,int(y+dy/2+pad)))
            if min(box[2]-box[0],box[3]-box[1])<10 or any(overlap(box,q)>.55 for q in rects):
                continue
            rects.append(box)
            labels[box]='inline' if inline else 'display'
        groups=[]
        for box in sorted_boxes(rects):
            kind=labels[box]
            for sub in (split_neighbors(pic,box) if kind=='display' else [box]):
                groups.append((sub,kind))
        return groups

    def read(self,image):
        import numpy as np
        from PIL import Image,ImageOps,ImageStat
        start=perf_counter()
        gray=image.convert('L')
        stat=ImageStat.Stat(gray)
        if stat.stddev[0]<3:
            return dict(tex='',ms=0,warning='画面对比度过低，请重拍')
        if stat.mean[0]<100:
            gray=ImageOps.invert(gray)
        gray=ImageOps.autocontrast(gray,cutoff=(0.1,1))
        # Keep a narrow white border on tightly cropped formulas.
        ink=np.asarray(gray)<130
        edge=any(v.any() for v in (ink[:2],ink[-2:],ink[:,:2],ink[:,-2:]))
        if edge:
            gray=ImageOps.expand(gray,border=6,fill=255)
        im=gray.convert('RGB').resize((384,384),Image.Resampling.BICUBIC)
        arr=np.array(im,dtype=np.float32).transpose(2,0,1)[None]/127.5-1
        h=self.enc.run(None,{'pixel_values':arr})[0]
        cache=dict(zip([x.name for x in self.proj.get_outputs()],
                       self.proj.run(None,{'encoder_hidden_states':h})))
        ids=[1]
        warnings=[]
        for _ in range(320):
            cache['input_ids']=np.asarray([ids],dtype=np.int64)
            logits=self.dec.run(None,cache)[0][0,-1]
            k=int(logits.argmax())
            if k==2:
                break
            ids.append(k)
            if perf_counter()-start>10 or (len(ids)>32 and ids[-8:]==ids[-16:-8]==ids[-24:-16]==ids[-32:-24]):
                warnings.append('识别中止，结果可能不完整')
                break
        else:
            warnings.append('公式过长，请分段拍摄')
        tex=tidy(self.tok.decode(ids))
        if not tex or tex.startswith(("^","_")) or tex.count('{')!=tex.count('}') or tex.count(r'\begin')!=tex.count(r'\end'):
            warnings.append('请核对公式结构')
        if edge:
            warnings.append('笔画靠近边缘，请检查是否截断')
        return dict(tex=tex,ms=round((perf_counter()-start)*1000),warning=' · '.join(warnings))

    def run(self,data,multi=True,progress=None):
        start=perf_counter()
        pic=load(data)
        w,h=pic.size
        regions=self.boxes(pic) if multi else [((0,0,w,h),'manual')]
        note=''
        if len(regions)>16:
            note='已显示前 16 条，请框选其余部分'
        if not regions:
            return dict(parts=[],ms=round((perf_counter()-start)*1000),
                        warning='未检测到公式。若有遗漏，在原图上拖框补选；纯公式特写可用「整图按单式重识别」。')
        regions=regions[:16]
        items=[dict(box=[l/w,t/h,r/w,b/h],kind=kind,tex='',warning='',ms=0,done=False)
               for (l,t,r,b),kind in regions]
        if progress:
            progress([x.copy() for x in items])
        for i,(box,kind) in enumerate(regions):
            try:
                result=self.read(pic.crop(box))
            except (RuntimeError,ValueError,ArithmeticError):
                result=dict(tex='',ms=0,warning='这一条无法识别，请手动框选')
            items[i].update(result,done=True)
            if progress:
                progress([x.copy() for x in items])
        return dict(parts=items,ms=round((perf_counter()-start)*1000),warning=note)
