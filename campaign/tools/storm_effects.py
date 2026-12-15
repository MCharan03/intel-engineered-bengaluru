"""Create local nonmusical storm and mechanical effects."""
from pathlib import Path
import wave
import numpy as np
rng=np.random.default_rng(163)
rate=22050
def write(name,samples):
    data=np.clip(samples,-1,1)
    with wave.open(str(Path('assets/street_audio')/(name+'.wav')),'wb') as f:
        f.setparams((1,2,rate,0,'NONE','NONE'))
        f.writeframes((data*25000).astype('<i2').tobytes())
def noise(seconds,span):
    n=int(rate*seconds)
    return np.convolve(rng.normal(size=n),np.ones(span)/np.sqrt(span),'same')
t=np.arange(rate*7)/rate
write('thunder',(noise(7,175)*.29+noise(7,43)*.08)*np.exp(-t*.58)*np.minimum(1,t*16)*(1+.42*np.sin(7*t)))
t=np.arange(rate*2)/rate
clack=np.zeros_like(t)
for start in [.14,.36,.97,1.37]:
    age=np.maximum(0,t-start)
    clack+=noise(2,7)*.39*np.exp(-age*39)*(t>start)
write('works',clack)
t=np.arange(rate*6)/rate
write('runoff',(.08*noise(6,6)+.12*noise(6,29))*(.8+.12*np.sin(t*4)+.08*np.cos(t*7)))
