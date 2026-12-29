#!/usr/bin/env python3
"""Pre-generate natural US English MP3s locally, then publish static assets.
Requires Python piper-tts==1.9.3, FFmpeg/libmp3lame, the official en_US-ljspeech-medium
ONNX + JSON config. Model card: https://huggingface.co/rhasspy/piper-voices/blob/main/en/en_US/ljspeech/medium/MODEL_CARD
Dataset public domain; model repository MIT. No network synthesis or student data.
Set PIPER_MODEL_PATH to the verified ONNX path, or put it in ~/.cache/grammar-rpg/.
Run: python3 scripts/generate-speech.py
"""
import base64, hashlib, io, json, os, re, subprocess, wave
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'audio'/'voice-v1'
OUT.mkdir(parents=True,exist_ok=True)
ENGINE='piper-1.9.3-en_US-ljspeech-medium-v1'
MODEL_SHA='6f52a751e2349abe7a76735eb09dc1875298c77ea2342ffd2fef79ff81b87f22'
CONFIG_SHA='141d612cc0a95ed7efc1ca936b845c2364967f2e9217c5dbfcf69fc4d6c65860'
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
        for v in node.values():
            if isinstance(v,(dict,list)): yield from sentences(v)
texts=sorted(set(sentences(bank)))
meta=OUT/'engine.json'
cache={}
if meta.exists() and json.loads(meta.read_text()).get('engine')==ENGINE:
    for p in OUT.glob('pack-*.json'):
        for t,a in json.loads(p.read_text()).items():
            if isinstance(a,str) and len(a)>100: cache[t]=a
missing=[t for t in texts if t not in cache]
if missing:
    from piper_tts import PiperVoice,SynthesisConfig
    from importlib.metadata import version
    if version('piper-tts')!='1.9.3':raise RuntimeError('Expected piper-tts 1.9.3')
    model=Path(os.environ.get('PIPER_MODEL_PATH',str(Path.home()/'.cache/grammar-rpg/en_US-ljspeech-medium.onnx')))
    cfg=Path(str(model)+'.json')
    for file,expected in [(model,MODEL_SHA),(cfg,CONFIG_SHA)]:
        if not file.is_file() or hashlib.sha256(file.read_bytes()).hexdigest()!=expected:
            raise RuntimeError('Missing or mismatched verified Piper model/config: '+str(file))
    voice=PiperVoice.load(model)
    syn=SynthesisConfig(length_scale=1.06,noise_scale=0.55,noise_w_scale=0.65,sentence_silence=0.16)
    for i,text in enumerate(missing,1):
        wave_buf=io.BytesIO()
        with wave.open(wave_buf,'wb') as f:
            voice.synthesize_wav(text.replace('’',"'").replace('‘',"'"),f,syn_config=syn)
        data=subprocess.check_output(['ffmpeg','-hide_banner','-loglevel','error','-i','pipe:0','-ac','1','-ar','24000','-af','apad=pad_dur=0.12','-codec:a','libmp3lame','-b:a','48k','-f','mp3','pipe:1'],input=wave_buf.getvalue())
        if len(data)<400: raise RuntimeError('empty audio: '+text)
        cache[text]=base64.b64encode(data).decode('ascii')
        if i%25==0 or i==len(missing): print(f'Generated {i}/{len(missing)} clips',flush=True)
groups={}
for text in texts:
    bucket=format(hashlib.sha256(text.encode()).digest()[0] % 32,'02x')
    groups.setdefault(bucket,{})[text]=cache[text]
catalog={}
for bucket,clips in sorted(groups.items()):
    contents=json.dumps(clips,ensure_ascii=False,separators=(',',':')).encode()
    name='pack-'+bucket+'.json'
    (OUT/name).write_bytes(contents)
    for text in clips: catalog[text]=name+'?v='+hashlib.sha256(contents).hexdigest()[:12]
(OUT/'catalog.js').write_text('window.GRAMMAR_SPEECH_CATALOG='+json.dumps(catalog,ensure_ascii=True,separators=(',',':'))+';\n')
meta.write_text(json.dumps({'engine':ENGINE,'model_sha256':MODEL_SHA,'config_sha256':CONFIG_SHA,'model_card':'https://huggingface.co/rhasspy/piper-voices/blob/main/en/en_US/ljspeech/medium/MODEL_CARD','sample_rate':24000},indent=2)+'\n')
print(f'{len(texts)} clips, {len(groups)} packs, {sum(p.stat().st_size for p in OUT.glob("pack-*.json")):,} bytes',flush=True)
