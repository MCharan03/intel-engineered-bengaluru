"""Rebuild the small original B5 effects from deterministic synthesis recipes."""
import math
import struct
import wave
from pathlib import Path

OUT=Path(__file__).resolve().parent
RATE=22050

def write(name, seconds, sample_fn):
    count=round(RATE*seconds)
    with wave.open(str(OUT/(name+".wav")),"wb") as f:
        f.setnchannels(1);f.setsampwidth(2);f.setframerate(RATE)
        samples=[]
        for i in range(count):
            value=max(-1.0,min(1.0,sample_fn(i/RATE,i,count)))
            samples.append(struct.pack("<h",int(value*25000)))
        f.writeframes(b"".join(samples))

def fade(t,duration,attack=.02,release=.12):
    return min(1.0,t/attack if t<attack else (duration-t)/release if t>duration-release else 1.0)

def engine(t,i,n):
    # Quiet, low-pass-like harmonic bed with slow load pulses; seamless loop.
    phase=2*math.pi*42*t+1.7*math.sin(2*math.pi*.7*t)
    low=math.sin(phase)+.36*math.sin(2*phase)+.17*math.sin(3*phase)
    airy=.06*math.sin(2*math.pi*133*t)+.035*math.sin(2*math.pi*211*t)
    return .19*(low+airy)

def horn(t,i,n):
    d=1.15;env=fade(t,d,.035,.22)*(0.78 if t<.28 or t>.43 else .12)
    return .32*env*(math.sin(2*math.pi*392*t)+.65*math.sin(2*math.pi*494*t))

def scanner(t,i,n):
    d=.62;env=fade(t,d,.035,.2);freq=620+620*t/d
    return .22*env*(math.sin(2*math.pi*freq*t)+.24*math.sin(2*math.pi*(freq*1.5)*t))

def ui(t,i,n):
    d=.13;env=fade(t,d,.004,.09)
    return .18*env*(math.sin(2*math.pi*880*t)+.3*math.sin(2*math.pi*1320*t))

def success(t,i,n):
    d=.82;env=fade(t,d,.02,.28)
    f=523.25 if t<.3 else 659.25 if t<.56 else 783.99
    return .17*env*math.sin(2*math.pi*f*t)

if __name__=="__main__":
    for name,duration,fn in (("vehicle_engine",3.0,engine),("vehicle_horn",1.15,horn),
                             ("scanner",.62,scanner),("ui_tick",.13,ui),
                             ("mission_complete",.82,success)):
        write(name,duration,fn)
