#!/usr/bin/env python3
"""Generate reusable US English MP3 audio packs from the existing question bank.
Only Python stdlib + offline FFmpeg with libflite and libmp3lame are required.
Run from repo root: python3 scripts/generate-speech.py
No online TTS, no student records, no question changes.
"""
import base64, hashlib, json, re, subprocess, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'audio'/'voice-v1'
OUT.mkdir(parents=True,exist_ok=True)
bank=json.loads((ROOT/'questions.json').read_text())
def clean(s):
    if isinstance(s,str):
        s=s.strip()
        if len(s)<=1200 and re.search('[A-Za-z]',s) and not re.search('[\u3400-\u9fff]',s):
            return s
    return ''
def sentences(node):
    if isinstance(node,list):
        for sub in node: yield from sentences(sub)
    elif isinstance(node,dict):
        text=clean(node.get('text') or node.get('speechText'))
        prompt=node.get('prompt'); answer=node.get('answer')
        if text: yield text
        if clean(answer): yield clean(answer)
        if isinstance(prompt,str) and isinstance(answer,str) and len(re.findall(r'_{2,}',prompt))==1:
            s=clean(re.sub(r'_{2,}',lambda _:answer,prompt))
            if s: yield s
        for k,v in node.items():
            if isinstance(v,(dict,list)): yield from sentences(v)
texts=sorted(set(sentences(bank)))
# Reuse prior generated clips; merge new clips into deterministic hash buckets.
cache={}
for p in OUT.glob('pack-*.json'):
    try:
        for t,a in json.loads(p.read_text()).items():
            if isinstance(a,str) and len(a)>100: cache[t]=a
    except (OSError,ValueError): pass
def generate(text):
    if text in cache: return text,cache[text]
    with tempfile.TemporaryDirectory() as d:
        f=Path(d)/'text.txt'; f.write_text(text.replace('’',"'").replace('‘',"'").replace('“','"').replace('”','"').replace('–','-').replace('—',' - '),encoding='utf-8')
        raw=subprocess.check_output(['ffmpeg','-hide_banner','-loglevel','error','-f','lavfi','-i',f'flite=textfile={f}:voice=slt','-ac','1','-ar','24000','-codec:a','libmp3lame','-b:a','40k','-f','mp3','pipe:1'])
        if len(raw)<400: raise RuntimeError('empty audio: '+text)
        return text,base64.b64encode(raw).decode('ascii')
groups={}
with ThreadPoolExecutor(max_workers=6) as workers:
    for text,data in workers.map(generate,texts):
        bucket=format(hashlib.sha256(text.encode()).digest()[0] % 32,'02x')
        groups.setdefault(bucket,{})[text]=data
catalog={}
for bucket,clips in sorted(groups.items()):
    contents=json.dumps(clips,ensure_ascii=False,separators=(',',':')).encode()
    name='pack-'+bucket+'.json'
    (OUT/name).write_bytes(contents)
    for text in clips: catalog[text]=name+"?v="+hashlib.sha256(contents).hexdigest()[:12]
# JSON intentionally serialized inside a script for synchronous catalog lookup and
# normal user-gesture playback; only own static MP3 bytes are fetched on demand.
(OUT/'catalog.js').write_text('window.GRAMMAR_SPEECH_CATALOG='+json.dumps(catalog,ensure_ascii=True,separators=(',',':'))+';\n')
print(f'{len(texts)} clips, {len(groups)} packs, {sum(p.stat().st_size for p in OUT.glob("*.json")):,} bytes')
