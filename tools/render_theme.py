"""Render the public-domain Joy theme from Beethoven, Ninth Symphony, finale (1826 full score)."""
from pathlib import Path
import wave
import numpy as np
phrase=[64,64,65,67,67,65,64,62,60,60,62,64,(64,1.5),(62,.5),(62,2)]
answer=phrase[:12]+[(62,1.5),(60,.5),(60,2)]
bridge=[62,62,64,60,62,(64,.5),(65,.5),64,60,62,(64,.5),(65,.5),64,62,60,62,(55,2)]
rate=22050
samples=[]
for n in phrase+answer+bridge+answer:
    midi,beats=n if isinstance(n,tuple) else (n,1)
    t=np.arange(round(rate*.75*beats))/rate
    phase=2*np.pi*440*2**((midi-69)/12)*t
    sound=np.sin(phase)+.23*np.sin(2*phase)+.09*np.sin(3*phase)
    env=np.minimum(1,t/.03)*np.exp(-2*t)*np.minimum(1,(t[-1]-t)/.09)
    samples.append(sound*env)
with wave.open(str(Path(__file__).resolve().parents[1]/"assets/street_audio/score.wav"),"wb") as f:
    f.setparams((1,2,rate,0,"NONE","NONE"))
    f.writeframes((np.concatenate(samples)*6800).astype("<i2").tobytes())
