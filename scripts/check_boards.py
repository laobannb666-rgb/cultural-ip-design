#!/usr/bin/env python3
"""Read-only board inspection. Python 3.10+, Pillow, optional zxing-cpp. No network."""
import argparse, hashlib, html, json, os, re, sys
from pathlib import Path
from urllib.parse import quote, urlsplit

def natural(p):
    return [int(x) if x.isdigit() else x.casefold() for x in re.split(r"([0-9]+)",p.name)]

def positive(s):
    n=int(s)
    if n<1: raise argparse.ArgumentTypeError("需大于零")
    return n

def settings(argv):
    parser=argparse.ArgumentParser(description="核对同一目录内的交稿展板，按文件名自然排序，不递归，不改原图。")
    parser.add_argument('folder',type=Path)
    parser.add_argument('--glob',default='*',help='限定文件名，例如 0?_*.jpg')
    parser.add_argument('--count',type=positive)
    parser.add_argument('--pixels',metavar="WIDTHxHEIGHT")
    parser.add_argument('--dpi',type=positive)
    parser.add_argument('--mode',help='例如 RGB')
    parser.add_argument('--format',help='例如 JPEG、PNG，以文件实际编码为准')
    parser.add_argument('--max-bytes',type=positive)
    parser.add_argument('--qr-on',help='应有单个二维码的页序，从 1 开始，如 3,5。none 表示全套无二维码。省略则不扫码')
    parser.add_argument('--qr-width',type=positive,help='另外测试缩小至指定像素宽时的解码结果')
    parser.add_argument('--url',help='核对完整二维码地址，不发起访问，报告只记录匹配结果')
    parser.add_argument('--report',type=Path,help='另存 JSON，目标应为新文件')
    parser.add_argument('--review',type=Path,help='生成相对于原图的离线 HTML 看稿页，目标应为新文件')
    a=parser.parse_args(argv)
    if not a.folder.is_dir():parser.error('找不到展板目录')
    if a.glob in ('.','..') or '/' in a.glob or '\\' in a.glob or ':' in a.glob:parser.error('glob 只接受文件名匹配式')
    if a.pixels:
        m=re.fullmatch(r'([1-9][0-9]*)[xX×]([1-9][0-9]*)',a.pixels)
        if not m:parser.error('像素应写为 宽x高')
        a.pixels=tuple(map(int,m.groups()))
    a.qr=None
    if a.qr_on is not None:
        if a.qr_on=='none':a.qr=set()
        elif re.fullmatch(r'[1-9][0-9]*(,[1-9][0-9]*)*',a.qr_on):a.qr=set(map(int,a.qr_on.split(',')))
        else:parser.error('请用逗号分隔从 1 开始的页序，或填 none')
    if a.url is not None and not a.qr:parser.error('--url 需要指定有二维码的页序')
    if a.qr_width and a.qr is None:parser.error('--qr-width 需与 --qr-on 合用')
    if a.url:
        url=urlsplit(a.url)
        if url.scheme not in ('http','https') or not url.hostname or url.username or url.password:
            parser.error('请输入完整的 http 或 https 网页地址')
    for target,suffix in [(a.report,'.json'),(a.review,'.html')]:
        if not target:continue
        if target.suffix.lower()!=suffix or target.exists() or target.is_symlink() or not target.parent.is_dir():
            parser.error(f'请指定现有目录下尚不存在的 {suffix} 文件')
    return a

def review(report,paths,target):
    e=html.escape
    cards=[]
    for i,(p,row) in enumerate(zip(paths,report['boards']),1):
        try: src=quote(Path(os.path.relpath(p.resolve(),target.parent.resolve())).as_posix(),safe='/')
        except ValueError: src=p.resolve().as_uri()
        status='、'.join(row['issues']) or '已核对所选项目'
        name=e(row['name'])
        cards.append(f'<article><a href="{src}" target="_blank" rel="noopener"><img alt="{name}" src="{src}"></a><h2>{i:02}　{name}</h2><p>{e(status)}</p></article>')
    notes=' · '.join(report['issues']) or '点图查看原尺寸，复核标志、肢体、纹样、层板与裁边。'
    return '''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>展板看稿</title><style>
body{margin:3vw;background:#faf7ee;color:#153e36;font:16px/1.55 system-ui,sans-serif}
main{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(245px,100%),1fr));gap:1.3vw}
article{min-width:0}img{width:100%;height:auto;display:block;box-shadow:0 3px 20px #352a171c}
h2{font-size:15px;overflow-wrap:anywhere}p{color:#774733}a:focus-visible{outline:3px solid #007a75}
</style><h1>展板顺序与缩略图</h1>'''+f'<p>{e(notes)}</p><main>'+''.join(cards)+'</main></html>'

def run(argv):
    a=settings(argv)
    try: from PIL import Image, ImageOps
    except ImportError:raise SystemExit('缺少 Pillow。请在可用的 Python 环境安装 Pillow 后再运行。')
    if a.qr is not None:
        try: import zxingcpp as zx
        except ImportError:raise SystemExit('所选检查需要 zxing-cpp，当前环境缺少此包，未检查二维码。')
    paths=sorted((p for p in a.folder.glob(a.glob) if p.is_file() and not p.is_symlink() and p.suffix.lower() in {'.png','.jpg','.jpeg','.webp','.tiff','.tif','.gif','.bmp'}),key=natural)
    errors=[];rows=[];seen={}
    if not paths:errors.append('没有匹配的展板文件')
    if a.count is not None and len(paths)!=a.count:errors.append(f'数量 {len(paths)}，应为 {a.count}')
    if a.qr and max(a.qr)>len(paths):errors.append('指定的二维码页序超过实际图片数')
    def decode(im):
        return sorted(z.text for z in zx.read_barcodes(im.convert('RGB'),formats=zx.BarcodeFormat.QRCode))
    for i,p in enumerate(paths,1):
        issues=[];row={'index':i,'name':p.name,'issues':issues}
        rows.append(row)
        try:
            row['bytes']=p.stat().st_size
            h=hashlib.sha256()
            with p.open('rb') as f:
                for chunk in iter(lambda:f.read(1<<20),b''):h.update(chunk)
            digest=row['sha256']=h.hexdigest()
            if digest in seen:issues.append(f'与第 {seen[digest]} 张文件完全相同，请确认')
            seen[digest]=i
            if a.max_bytes and row['bytes']>a.max_bytes:issues.append('超过字节上限')
            with Image.open(p) as verify: verify.verify()
            with Image.open(p) as im:
                im.load()
                dpi=im.info.get('dpi')
                dpi=[round(float(n),2) for n in dpi[:2]] if isinstance(dpi,(tuple,list)) else []
                exif=im.getexif()
                row.update(pixels=list(im.size),mode=im.mode,format=im.format,dpi=dpi,exif_fields=len(exif))
                if any(exif.get(key) for key in (315,33432,34853,40093,42032)):issues.append('存在作者、版权或定位元数据，人工确认')
                if exif.get(274,1)!=1:issues.append('有旋转标记，请比对实际朝向')
                if getattr(im,'n_frames',1)>1:issues.append('包含多帧，需人工逐帧核对')
                if a.pixels and im.size!=a.pixels:issues.append('像素不符')
                if a.mode and im.mode!=a.mode.upper():issues.append('彩色模式不符')
                fmt={'JPG':'JPEG','TIF':'TIFF'}.get((a.format or '').upper(),(a.format or '').upper())
                if fmt and im.format!=fmt:issues.append('图像编码不符')
                if a.dpi and (len(dpi)!=2 or any(abs(x-a.dpi)>.5 for x in dpi)):issues.append('DPI 缺失或不符')
                if a.qr is not None:
                    expect=int(i in a.qr);img=ImageOps.exif_transpose(im)
                    codes=decode(img)
                    row['qr_count']=len(codes)
                    if len(codes)!=expect:issues.append(f'识别 {len(codes)} 个二维码，预期 {expect} 个')
                    if a.url and expect:
                        row['expected_url_match']=codes==[a.url]
                        if not row['expected_url_match']:issues.append('二维码目标未匹配')
                    if a.qr_width:
                        if a.qr_width>=img.width:
                            issues.append('指定缩略宽度须小于原图宽度')
                        else:
                            small=img.resize((a.qr_width,max(1,round(a.qr_width*img.height/img.width))),Image.Resampling.LANCZOS)
                            scaled=decode(small)
                            row['qr_preview_count']=len(scaled)
                            if scaled!=codes or len(scaled)!=expect:issues.append('缩小后二维码数量或内容不符')
        except Exception as exc:
            issues.append('读取或检查异常 '+type(exc).__name__)
    if any(r['issues'] for r in rows):errors.append('有展板需复核，见逐张记录')
    config={k:v for k,v in vars(a).items() if k not in ('folder','report','review','qr','url') and v is not None}
    result={'passed':not errors,'settings':config,'compare_url':bool(a.url),'issues':errors,'boards':rows,
            'limits':'仅检查所选文件及参数。识码不代表网页可访问，未判断图内署名、题材授权或竞赛资格。'}
    if a.review:
        with a.review.open('x',encoding='utf8') as f:f.write(review(result,paths,a.review))
    if a.report:
        with a.report.open('x',encoding='utf8') as f:json.dump(result,f,ensure_ascii=False,indent=2)
    for r in rows:print(f"{r['index']:02d} {r['name']}  "+('、'.join(r['issues']) or '所选检查通过'))
    print('，'.join(errors) if errors else f'{len(rows)} 张通过所选检查。')
    return int(bool(errors))

if __name__=='__main__':
    sys.exit(run(sys.argv[1:]))
