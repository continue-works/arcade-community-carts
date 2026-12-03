#!/usr/bin/env python3
"""将随配方冻结的原作素材排成 SVG，导出三种尺寸；不抓取或使用实体盒绘。"""
import base64
import hashlib
import json
import re
import subprocess
from pathlib import Path
from xml.sax.saxutils import escape
from PIL import Image

ROOT = Path(__file__).resolve().parents[1] / 'carts/community'


def text(x, y, value, size, fill, anchor='middle', spacing=0):
    return f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-family="Arial, sans-serif" font-weight="bold" font-size="{size}" letter-spacing="{spacing}" fill="{fill}">{escape(value)}</text>'


def bitmap(path, x, y, w, h, crop=None):
    with Image.open(path) as im:
        iw, ih = im.size
    data = base64.b64encode(path.read_bytes()).decode()
    view = ' '.join(map(str, crop or (0, 0, iw, ih)))
    return f'<svg x="{x}" y="{y}" width="{w}" height="{h}" viewBox="{view}" preserveAspectRatio="none"><image width="{iw}" height="{ih}" xlink:href="data:image/png;base64,{data}" style="image-rendering:pixelated"/></svg>'


def pixels(path, x, y, scale, crop, colours=None):
    """像素坐标直接成为 SVG 矩形，放大时保持原来的轮廓。"""
    with Image.open(path) as im:
        im = im.convert('RGBA')
        left, top, width, height = crop
        parts = []
        for py in range(height):
            for px in range(width):
                r,g,b,a = im.getpixel((left+px, top+py))
                if a == 0 or (r > 245 and g > 245 and b > 245) or (r > 240 and b > 240 and g < 25):
                    continue
                colour = colours[min(2, (r+g+b)//256)] if colours else f'#{r:02x}{g:02x}{b:02x}'
                parts.append(f'<rect x="{x+px*scale}" y="{y+py*scale}" width="{scale}" height="{scale}" fill="{colour}"/>')
    return ''.join(parts)


def sinbad(path, x, y, scale, palette, mirrored=False):
    data = [int(v,2) for line in path.read_text().splitlines() if line.startswith('.byt') for v in re.findall(r'%([01]{8})', line)]
    parts=[]
    for tile in range(2):
        for py in range(8):
            for px in range(8):
                value=((data[tile*16+py]>>(7-px))&1)+2*((data[tile*16+8+py]>>(7-px))&1)
                if value:
                    dx=7-px if mirrored else px
                    parts.append(f'<rect x="{x+dx*scale}" y="{y+(tile*8+py)*scale}" width="{scale}" height="{scale}" fill="{palette[value-1]}"/>')
    return ''.join(parts)


def render(slug, source, w, h):
    portrait=h>w
    icon=w==h
    p=[]
    if slug=='tobu-tobu-girl-deluxe':
        p += [f'<rect width="{w}" height="{h}" fill="#e8e4ff"/>', bitmap(source/'data/bg/intro_bg_dx.png',0,0,w,h)]
        if not icon:
            p += [bitmap(source/'data/bg/titlescreen_dx.png',w*.08 if portrait else 45,50,w*.84 if portrait else 490,220,(18,38,126,66))]
        p += [pixels(source/'data/sprite/bobblehead_dx.png',w*.18 if portrait else w*.57,h*.46 if portrait else h*.27,10 if portrait else 9,(0,0,24,32),['#392044','#b66680','#f4be9a'])]
        p += [pixels(source/'data/sprite/title_cat.png',w*.65 if portrait else w*.81,h*.38,7,(0,0,16,32),['#392044','#d987a7','#ffc888'])]
    elif slug=='super-tilt-bro':
        p += [f'<rect width="{w}" height="{h}" fill="#78cbed"/>',f'<path d="M0 {h*.60} L{w} {h*.32} V{h} H0Z" fill="#f1d078"/>',f'<path d="M0 {h*.84} L{w} {h*.63} V{h} H0Z" fill="#549c89"/>']
        if not icon:
            tx=w/2 if portrait else w*.24
            p += [text(tx,100,'SUPER',66,'#12394e'),text(tx,175,'TILT BRO.',66,'#12394e'),text(tx,222,'OFFLINE  ·  1–2 PLAYERS',16,'#12394e',spacing=2)]
        scale=21 if portrait else 20
        startx=100 if portrait else 650
        starty=330 if portrait else 160
        if icon: startx=60;starty=100;scale=19
        p += [sinbad(source/'chr_rom.asm',startx,starty,scale,['#17354b','#f9e4bc','#408f69']),sinbad(source/'chr_rom.asm',startx+230,starty+55,scale,['#17354b','#f9e4bc','#d35c53'],True)]
    elif slug=='miniplanets-remix':
        p += [f'<rect width="{w}" height="{h}" fill="#182549"/>']
        for i in range(40):
            x=(i*137+21)%w;y=(i*73+17)%h
            p += [f'<rect x="{x}" y="{y}" width="3" height="3" fill="#b6c7eb"/>']
        p += [f'<circle cx="{w*.53 if portrait else w*.78}" cy="{h*.98}" r="{w*.72 if portrait else h*.76}" fill="#3c877b"/>',f'<path d="M0 {h*.85} Q{w*.55} {h*.55} {w} {h*.87} V{h} H0Z" fill="#71b378"/>']
        if not icon:
            tx=w/2 if portrait else w*.27
            p += [text(tx,95,'MINIPLANETS',49,'#f4e7b0'),text(tx,151,'REMIX',32,'#f0b958',spacing=8)]
        p += [pixels(source/'src-data/qisha/side.png',95 if portrait else 690,310 if portrait else 135,6,(0,0,64,64))]
    else:
        p += [f'<rect width="{w}" height="{h}" fill="#e1c36b"/>']
        for i,(value,colour) in enumerate(zip(['2','8','16','64','128','2048'],['#ede5d8','#f3aa6f','#ee9366','#e4c357','#e6c958','#faf4df'])):
            x=(80+(i%2)*250) if portrait else (650+(i%2)*230)
            y=(350+(i//2)*170) if portrait else (i//2)*170-70
            if icon: x=(i%2)*235+20;y=(i//2)*235-90
            p += [f'<rect x="{x}" y="{y}" width="210" height="150" rx="8" fill="{colour}" transform="rotate(-12 {x+105} {y+75})"/>',text(x+105,y+98,value,52,'#716659')]
        if not icon:
            tx=w/2 if portrait else w*.25
            p += [bitmap(source/'graphics/titlebg0.png',tx-250,70,500,140,(0,25,240,67)),text(tx,255,'ADVANCE',30,'#fbf5e8',spacing=9)]
        else: p += [text(w/2,300,'2048',116,'#716659')]
    return f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{w}" height="{h}" viewBox="0 0 {w} {h}">'+''.join(p)+'</svg>'


for cart in sorted(ROOT.iterdir()):
    artwork=cart/'artwork'
    if not artwork.is_dir(): continue
    manifest=json.loads((artwork/'provenance.json').read_text())
    for role,w,h in [('box-art',600,800),('cover',1200,600),('icon',512,512)]:
        svg=artwork/f'{role}.svg'
        svg.write_text(render(cart.name,artwork/'source',w,h))
        png=cart/'game/media'/f'{role}.png'
        subprocess.run(['magick','-font','/System/Library/Fonts/Supplemental/Arial Bold.ttf','-background','none',str(svg),'-strip',str(png)],check=True)
        manifest['outputs'][role]={'path':f'game/media/{role}.png','sha256':hashlib.sha256(png.read_bytes()).hexdigest(),'width':w,'height':h}
    (artwork/'provenance.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n')
    print(cart.name)
