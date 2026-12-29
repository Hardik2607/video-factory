"""Build local review assets. No publishing or account access."""
import json,html,sys,textwrap
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont

def package(out):
    def load(name,default):
        p=out/name
        return json.loads(p.read_text()) if p.exists() else default
    rows=load('edition.json',{})['stories']
    angles=load('angles.json',[])
    terms={v['seed']:v['top_phrases'] for v in load('suggestions.json',[])}
    page=(out/'index.html').read_text()
    esc=html.escape
    parts=page.split('</article>')
    assert len(parts)==len(rows)+1
    for i,row in enumerate(rows):
        shot=row['capture']
        if 'error' in shot:
            card=Image.new('RGB',(1080,1350),'#101922')
            pen=ImageDraw.Draw(card)
            def line(y,text,size,color='white'):
                font=ImageFont.truetype('/usr/share/fonts/TTF/RobotoCondensed-Bold.ttf',size)
                while font.getlength(text)>940: font=font.font_variant(size=font.size-1)
                pen.text((70,y),text,font=font,fill=color)
            line(75,'THE AI LEDGER    /    RSS EXCERPT',36,'#68e3bc')
            line(175,row['source']+'    '+row['date'][:10],40,'#a5b6cc')
            y=310
            for text in textwrap.wrap(row['title'],22)[:4]:
                line(y,text,66); y+=82
            for text in textwrap.wrap(row['excerpt'],38)[:9]:
                line(y+50,text,40,'#dfe7f1'); y+=55
            line(1240,'Source summary • No webpage screenshot',34,'#68e3bc')
            name=f'{i+1:02}-rss.png'
            card.save(out/name)
            parts[i]+=f'<p>Generated feed card</p><a href="{name}"><img src="{name}" alt="RSS excerpt"></a>'
        if not angles: continue
        seed,title,alt,thumb,hook,desc,tag=angles[i]
        seo=dict(title=title,alternate_title=alt,thumbnail_text=thumb,opening=hook,
                 description=desc+'\n\nSource: '+row['url'],tags=[seed,tag],hashtags=['#'+tag,'#AI'],
                 autocomplete=terms.get(seed,[]),status='draft',source=row['url'])
        assert max(len(title),len(alt))<=100
        name=f'{i+1:02}-seo.json'
        (out/name).write_text(json.dumps(seo,indent=2,ensure_ascii=False))
        parts[i]+=f'<h3>{esc(title)}</h3><p>Alternate · {esc(alt)}<br>Cover · {esc(thumb)}</p><p>{esc(hook)}</p><p>{esc(desc)}</p><small>YouTube autocomplete, not volume · {esc(", ".join(terms.get(seed,[])))}</small><p><a href="{name}">SEO draft</a></p>'
    (out/'review.html').write_text('</article>'.join(parts))
if __name__=='__main__': package(Path(sys.argv[1]))
