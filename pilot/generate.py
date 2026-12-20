from kokoro_onnx import Kokoro
from pathlib import Path
import numpy as np, wave,json,hashlib
out=Path(__file__).parent/'sound'
k=Kokoro('model.onnx','voices.bin')
voices=['af_heart','am_michael','bf_emma']
scripts=[
[(1,"Hi, can you hear me clearly? Keep looking straight ahead for a moment. Now turn your head gently to one side while I finish speaking.")],
[(0,"This is a practice round. Is the volume comfortable?"),(1,"You can take a break whenever you need one."),(2,"When you're ready, we'll begin.")],
[(0,"Shall we order something for dinner tonight?"),(1,"How about pizza? I could really go for a pizza."),(2,"Could we get one with mushrooms, please?"),(0,"Sure, I'll order two so there's enough for everyone."),(1,"I'll bring the drinks on my way over."),(2,"Great, see you both at seven.")],
[(1,"What are we doing on Saturday?"),(2,"Let's take a picnic down to the beach."),(0,"Isn't it supposed to rain this weekend?"),(1,"Only in the morning. It'll clear up by noon."),(2,"In that case, let's leave after lunch."),(0,"Perfect. I'll bring a flask of coffee.")],
[(2,"Has anyone seen my keys? I just had them."),(0,"Have you checked the pockets of your jacket?"),(1,"I saw them in the kitchen a few minutes ago."),(2,"Where exactly? I've already looked in there."),(1,"Right next to the coffee machine, by the window."),(0,"There they are! Under the newspaper.")]]
info=[]
for i,scene in enumerate(scripts):
 lines=[]
 for j,(s,t) in enumerate(scene):
  x,r=k.create(t,voice=voices[s],speed=1.02,lang='en-gb' if s==2 else 'en-us')
  ix=np.where(abs(x)>.003)[0];x=x[max(0,ix[0]-1200):ix[-1]+3000]
  x*=min(.078/np.sqrt(np.mean(x*x)),.82/max(abs(x)))
  f=out/f'{i}-{j}.wav'
  with wave.open(str(f),'wb') as w:
   w.setparams((1,2,r,0,'NONE',''));w.writeframes((32767*x).astype('<i2').tobytes())
  lines.append(dict(slot=s,text=t,voice=voices[s],file=f.name,seconds=len(x)/r,sha=hashlib.sha256(f.read_bytes()).hexdigest()))
 print(i,sum(a['seconds'] for a in lines)+.36*(len(lines)-1),flush=True)
 info.append(lines)
(out/'lines.json').write_text(json.dumps(info,indent=2))
