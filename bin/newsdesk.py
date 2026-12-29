"""Build a local, unpublished AI Ledger research edition."""
import argparse, concurrent.futures, datetime as dt, email.utils, html, json, re, subprocess
import urllib.request as web
import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
FEEDS = {'OpenAI':'https://openai.com/news/rss.xml','Google AI':'https://blog.google/technology/ai/rss/',
         'Hugging Face':'https://huggingface.co/blog/feed.xml'}
for repo in ['ollama/ollama','ggml-org/llama.cpp','vllm-project/vllm','huggingface/transformers','Comfy-Org/ComfyUI','openai/codex']:
    FEEDS[repo] = f'https://api.github.com/repos/{repo}/releases/latest'

def read(source):
    with web.urlopen(web.Request(FEEDS[source],headers={'User-Agent':'AI-Ledger-Research/1.0'}),timeout=18) as r:
        raw=r.read(8000000)
    if '/' in source:
        j=json.loads(raw)
        yield j['html_url'],source+' '+j['tag_name'],j['published_at'],j.get('body') or ''
    else:
        for item in ET.fromstring(raw).iter('item'):
            yield tuple(item.findtext(k) or '' for k in ('link','title','pubDate','description'))

def collect(source,now,days):
    rows=[]
    for url,title,date,body in read(source):
        try:
            published=dt.datetime.fromisoformat(date) if 'T' in date[:12] else email.utils.parsedate_to_datetime(date)
            age=(now-published).total_seconds()/3600
        except (TypeError,ValueError,OverflowError):
            continue
        if not 0<=age<=days*24 or urlparse(url).scheme!='https': continue
        body=' '.join(html.unescape(re.sub('<[^>]*>',' ',body)).split())
        score=round(40*(1-age/(days*24))+20*bool(body)+10*bool(re.search(r'launch|introduc|release|support|new|model',title+' '+body[:400],re.I)))
        rows.append(dict(source=source,title=title,url=url,date=published.isoformat(),excerpt=body[:500],priority=score))
    return rows

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--days',type=int,default=7)
    p.add_argument('--limit',type=int,default=6)
    a=p.parse_args()
    if min(a.days,a.limit)<1: p.error('use positive values')
    now=dt.datetime.now().astimezone()
    out=ROOT/'research'/'radar'/now.strftime('%Y%m%d-%H%M%S')
    out.mkdir(parents=True)
    print(out,flush=True)
    rows={}; errors={}
    with concurrent.futures.ThreadPoolExecutor(5) as pool:
        for source,f in [(s,pool.submit(collect,s,now,a.days)) for s in FEEDS]:
            try:
                for row in f.result(): rows[row['url'].split('?')[0]]=row
            except Exception as e: errors[source]=str(e)
    ranked=sorted(rows.values(),key=lambda r:-r['priority'])
    selected=[]; seen=set()
    for row in ranked:
        if row['source'] not in seen:
            selected.append(row); seen.add(row['source'])
    selected=(selected+[r for r in ranked if r not in selected])[:a.limit]
    def save():
        (out/'edition.json').write_text(json.dumps(dict(created=now.isoformat(),errors=errors,stories=selected,candidates=ranked),indent=2,ensure_ascii=False))
    save()
    if not selected: raise SystemExit(f'No recent stories. Feed errors: {errors}')
    subprocess.run(['node',str(ROOT/'bin/news_shots.cjs'),str(out)],check=True)
    shots=json.loads((out/'shots.json').read_text())
    esc=html.escape
    page=['''<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>AI Ledger / Research</title>
<style>body{background:#10171e;color:#edf4fa;font:17px/1.5 system-ui;max-width:1080px;margin:4vw auto;padding:0 18px}a,small{color:#67e0bd}article{border-top:1px solid #516074;padding:26px 0}img{width:48%;vertical-align:top;margin-right:1%}h2{line-height:1.2}p{overflow-wrap:anywhere}@media(max-width:620px){img{width:100%}}</style>''',
          f'<small>THE AI LEDGER / RESEARCH ONLY · {now:%d %b %Y %H:%M %Z}</small><h1>Today’s shortlist</h1><p>Source excerpts and capture previews. Verify claims before scripting. No independent tests implied.</p>']
    for i,(row,shot) in enumerate(zip(selected,shots,strict=True)):
        row['capture']=shot
        print(row['title'],shot.get('error','OK'))
        page.append(f"""<article><small>{esc(row['source'])} · {esc(row['date'])}</small><h2><a href="{esc(row['url'])}">{esc(row['title'])}</a></h2><p>{esc(row['excerpt'])}</p>""")
        if 'error' in shot: page.append('<p>Capture failed — '+esc(shot['error'])+'</p>')
        else:
            for file in shot['files']: page.append(f'<a href="{file}"><img src="{file}" alt="{file}"></a>')
        page.append('</article>')
    page.append('<p>Feed errors — '+esc(str(errors or 'none'))+'</p>')
    (out/'index.html').write_text('\n'.join(page))
    save()
    from news_package import package
    package(out)
    print(errors)
if __name__=='__main__': main()
