from kokoro_onnx import Kokoro;import soundfile as sf,numpy as np
k=Kokoro('../models/kokoro.onnx','../models/voices.bin')
for i,(t,s) in enumerate([('This... is a drawing.',.92),('Wait for it.',.85),('Draw it.',.95),('Float it.',.95),('Accura Floating Pen.',.95),('Oh.',.7)]):
    a,sr=k.create(t,voice='af_heart',speed=s,lang='en-us');q=np.flatnonzero(abs(a)>.012);a=a[max(q[0]-200,0):q[-1]+1200];sf.write(f'vo{i}.wav',a,sr);print(i,t,round(len(a)/sr,2),sr)
