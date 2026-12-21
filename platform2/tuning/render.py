"""Run from the directory containing Kokoro model.onnx and voices.bin."""
from kokoro_onnx import Kokoro
from pathlib import Path
import numpy as np,wave
root=Path(__file__).parent
k=Kokoro('model.onnx','voices.bin')
parts=[]
for line in (root/'chapter.txt').read_text().splitlines():
 x,r=k.create(line,voice='am_michael',speed=1.02,lang='en-us')
 ix=np.flatnonzero(abs(x)>.003)
 x=x[max(0,ix[0]-1200):ix[-1]+3000]
 parts.extend([x,np.zeros(int(.48*r))])
 print(len(parts),len(x)/r,flush=True)
x=np.concatenate(parts+[np.zeros(r)])
x*=min(.078/np.sqrt(np.mean(x*x)),.82/max(abs(x)))
with wave.open(str(root/'chapter.wav'),'wb') as w:
 w.setparams((1,2,r,0,'NONE',''));w.writeframes((32767*x).astype('<i2').tobytes())
print(len(x)/r)
