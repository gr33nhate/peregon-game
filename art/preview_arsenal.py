"""Render the extra weapons only. No app packaging or changes to game state."""
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import actors
from arsenal import ITEMS

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'build' / 'arsenal'


def preview():
    OUT.mkdir(parents=True, exist_ok=True)
    actors.KEEP.mkdir(parents=True,exist_ok=True)
    font_path = Path('/System/Library/Fonts/Supplemental/Arial.ttf')
    font = ImageFont.truetype(str(font_path) if font_path.exists() else 'DejaVuSans.ttf',18)
    page = Image.new('L',(3*352,2*416+3*286),255)
    pen = ImageDraw.Draw(page)
    for n,(name,(label,*_)) in enumerate(ITEMS.items()):
        row = n//3
        x = n%3*352
        y = min(row,2)*416 + max(row-2,0)*286
        base = y + (338 if row < 2 else 208)
        black,mask = actors._kept('hand_'+name)[1]
        assert mask.shape == (416,480) and mask[-1].any() and not mask[0].any(),name
        hand = Image.fromarray(np.where(black,0,255).astype('uint8'))
        hand.putalpha(Image.fromarray(mask).convert('L'))
        hand.save(OUT / ('hand_'+name+'.png'))
        pen.rectangle((x+3,y+3,x+348,base-1),fill=209)
        page.paste(hand,(x-131,base-416),hand)
        pen.text((x+10,base+3),label,fill=0,font=font)
        for prefix,dx,dy,shape in [('side_',8,22,(56,224)),('tiny_',252,36,(26,78))]:
            ink = actors._kept(prefix+name)[1]
            assert ink.shape == shape and ink.any(),name
            icon = Image.fromarray(~ink)
            icon.save(OUT / (prefix+name+'.png'))
            page.paste(icon,(x+dx,base+dy))
    page.save(OUT / 'overview.png')


if __name__ == '__main__':
    preview()
