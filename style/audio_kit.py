import numpy as np, soundfile as sf
from scipy.signal import lfilter, butter
SR=48000; T=14.0; n=int(SR*T); t=np.arange(n)/SR; rng=np.random.default_rng(2)
L=np.zeros(n); R=np.zeros(n)
def add(sig,at,gain=1.0,pan=0.0):
    i=int(at*SR); j=min(n,i+len(sig)); s=sig[:j-i]*gain; L[i:j]+=s*(1-max(pan,0)); R[i:j]+=s*(1+min(pan,0))
def bp(x,lo,hi): b,a=butter(2,[lo/(SR/2),hi/(SR/2)],'band'); return lfilter(b,a,x)
def lp(x,f): b,a=butter(2,f/(SR/2)); return lfilter(b,a,x)
# wind
wind=bp(rng.standard_normal(n),150,1200)*0.07*(0.7+0.3*np.sin(t*0.8)+0.15*np.sin(t*2.3))*np.where((t>10.9)&(t<11.6),0.15,1.0)
L+=wind; R+=wind*0.9
# low pad (A minor-ish), swells at end
pad=(np.sin(2*np.pi*55*t)+0.6*np.sin(2*np.pi*82.4*t)+0.4*np.sin(2*np.pi*130.8*t+np.sin(t*0.5)))*0.05
pad*=np.clip(t/1.5,0,1)*(1+1.2*np.clip((t-8.2)/2.5,0,1))*np.where((t>10.9)&(t<11.6),0.1,1.0)*np.where(t>13.3,np.clip(1-(t-13.3)/0.6,0,1),1)
L+=pad; R+=pad
# hazard ticks in wide shots
def tick():
    tt=np.arange(int(0.05*SR))/SR; return (np.sin(2*np.pi*1800*tt)*0.6+np.sin(2*np.pi*900*tt))*np.exp(-tt*90)
k=0
while k/1.6<14:
    at=k/1.6
    if at<3.4 or 5.6<=at<8.2 or 10.4<=at<10.9: add(tick(),at,0.12,pan=0.3)
    k+=1
# phone screens: soft UI blip
def blip(f=1320):
    tt=np.arange(int(0.12*SR))/SR; return np.sin(2*np.pi*f*tt)*np.exp(-tt*35)
add(blip(),3.55,0.15); add(blip(1100),4.6,0.12); add(blip(),8.35,0.15)
# faint eerie tone when eyes appear in treeline
tt=np.arange(int(1.6*SR))/SR; add(np.sin(2*np.pi*740*tt+2*np.sin(2*np.pi*3*tt))*np.sin(np.linspace(0,np.pi,len(tt)))*0.5,6.3,0.09)
# heartbeat-ish low thuds during last phone shot
for at in (8.6,9.2,9.7,10.15,10.5):
    tt=np.arange(int(0.3*SR))/SR; add(np.sin(2*np.pi*50*tt)*np.exp(-tt*20),at,0.45)
# reveal: wing unfold whoosh + low sting when eyes open
x=bp(rng.standard_normal(int(1.4*SR)),200,2500)*np.sin(np.linspace(0,np.pi,int(1.4*SR)))**2; add(x,10.4,0.3)
tt=np.arange(int(2.0*SR))/SR
sting=(np.sin(2*np.pi*(40+50*np.exp(-tt*6))*tt)*np.exp(-tt*1.5)+bp(rng.standard_normal(len(tt)),1500,6000)*np.exp(-tt*4)*0.3)
add(sting,11.6,1.0)
f=np.arange(int(1.4*SR))/SR; fr=1900-500*f; ph=2*np.pi*np.cumsum(fr)/SR
add(np.sin(ph+3*np.sin(ph*0.5))*np.exp(-f*2.5)*np.minimum(1,f*30),11.6,0.55); add(bp(rng.standard_normal(int(0.5*SR)),1500,7000)*np.exp(-np.arange(int(0.5*SR))/SR*8),11.6,0.5)
mix=np.stack([L,R],1); mix/=np.max(np.abs(mix))*1.15; sf.write('score.wav',mix.astype(np.float32),SR)
