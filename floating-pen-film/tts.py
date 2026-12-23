from kokoro_onnx import Kokoro; import soundfile as sf
k=Kokoro('../models/kokoro.onnx','../models/voices.bin')
L=["Draw something small.","Add water.","And watch it come alive.","Eight colors. Endless little worlds.","Floating Pen, by Accura.","Draw it. Float it."]
for v in ['af_heart','bf_emma']:
  for i,l in enumerate(L):
    a,sr=k.create(l,voice=v,speed=.88,lang='en-us' if v[0]=='a' else 'en-gb'); sf.write(f'vo_{v}_{i}.wav',a,sr); print(v,i,len(a)/sr)
