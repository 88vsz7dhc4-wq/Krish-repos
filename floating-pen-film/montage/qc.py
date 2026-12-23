import subprocess,sys,json,numpy as np,re
f=sys.argv[1];j=json.loads(subprocess.run(['ffprobe','-v','error','-show_streams','-show_format','-of','json',f],capture_output=True,text=True).stdout)
v=[s for s in j['streams'] if s['codec_type']=='video'][0];a=[s for s in j['streams'] if s['codec_type']=='audio'][0]
print(v['codec_name'],v['width'],v['height'],v['r_frame_rate'],v['pix_fmt'],'frames',v.get('nb_frames'),'| dur',j['format']['duration'],'| audio',a['codec_name'],a['sample_rate'],a['duration'],'| MB %.1f'%(int(j['format']['size'])/1e6))
r=subprocess.run(['ffmpeg','-v','error','-i',f,'-vf','scale=90:160','-pix_fmt','gray','-f','rawvideo','-'],capture_output=True);x=np.frombuffer(r.stdout,np.uint8).reshape(-1,160,90).astype(float);d=np.abs(np.diff(x,axis=0)).mean((1,2));m=x.mean((1,2))
print('decoded',len(x),'decode errors:',r.stderr.decode()[:200] or 'none');print('frozen (diff<0.12):',(np.flatnonzero(d<.12)+1).tolist());print('near-black (mean<4):',np.flatnonzero(m<4).tolist())
med=np.array([np.median(d[max(0,i-4):i+5]) for i in range(len(d))]);print('jumps:',[(i+1,round(d[i])) for i in np.flatnonzero((d>12)&(d>2.6*med+2))])
e=subprocess.run(['ffmpeg','-hide_banner','-i',f,'-af','ebur128=peak=true','-f','null','-'],capture_output=True,text=True).stderr;print([l.strip() for l in e.splitlines() if re.search(r'^\s+(I|Peak|LRA):',l)][-3:])
p=np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',f,'-f','f32le','-ac','1','-ar','48000','-'],capture_output=True).stdout,np.float32);n=2000;E=np.array([np.sqrt((p[i*n:(i+1)*n]**2).mean()) for i in range(len(p)//n)])
for t in(48,120,192,384):q=E[t-3:t+4];print('hit',t,'loudest rise at frame',t-3+int(np.argmax(np.diff(q)))+1,end=' | ')
