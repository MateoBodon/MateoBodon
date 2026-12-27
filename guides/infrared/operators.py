"""Center-aligned 4x degradation, consequential controls and geographic data custody."""
from pathlib import Path
import json, math
import numpy as np
from scipy.ndimage import gaussian_filter
from design import D, hashbytes, h, BANDS, ORDER
from rangeio import require
PRIMARY=0.6
BLURS=(PRIMARY,0.0,1.25)
LAMBDAS=(1e-6,1e-4,1e-2,.1)
COUNTS=(1,2,4,8)
NETS=('nir','multi','masked')
SEEDS=(101,293,919)
STEPS=(512,1024,1536)
def verify_list(path):
    for line in path.read_text().splitlines():
        digest,name=line.split(maxsplit=1)
        require(h(D/name)==digest,'changed file '+name)
def split(name):
    roster=json.loads((D/'index.json').read_text())
    require(roster['selection_complete'],'region screen failed')
    require(name in ('train','validation','test'),'unknown split')
    return [r for r in roster['regions'] if r['split']==name]
def load(r, *, sealed=False):
    if r['split']=='test':
        require(sealed and (D/'evaluation.sha256').exists(),'sealed test')
        verify_list(D/'evaluation.sha256')
    values=np.load(D/'data'/r['split']/(r['region']+'.npy'),allow_pickle=False)
    require(1<=len(r['windows'])<=4 and values.shape==(len(r['windows']),4,160,160) and values.dtype==np.uint16,'DN format')
    require(tuple(r['band_order'])==BANDS and hashbytes(values.tobytes())==r['chip'],'changed window')
    return values.astype(np.float64)*.0001
def degrade(a,blur=PRIMARY):
    """Apply the specified forward observation to (..., height, width)."""
    require(blur in BLURS and a.ndim>=2 and a.shape[-1]%4==a.shape[-2]%4==0,'invalid degradation')
    if blur:
        a=gaussian_filter(a,sigma=(blur,blur),radius=3 if blur==PRIMARY else 5,
                          axes=(-2,-1),mode='reflect')
    return a.reshape(a.shape[:-2]+(a.shape[-2]//4,4,a.shape[-1]//4,4)).mean((-3,-1))
def _tap(x,method):
    t=np.abs(x)
    if method=='linear':return np.maximum(0,1-t)
    if method=='cubic':
        return np.where(t<=1,(1.5*t-2.5)*t**2+1,
                        np.where(t<2,((-.5*t+2.5)*t-4)*t+2,0.))
    raise ValueError('unknown kernel')
from functools import lru_cache
@lru_cache(24)
def stencil(n,method):
    coords=(np.arange(n*4)+.5)/4-.5
    ix=np.floor(coords).astype(int)[:,None]+np.arange(-1,3)[None,:]
    w=_tap(coords[:,None]-ix,method)
    folded=ix%(2*n)
    idx=np.where(folded<n,folded,2*n-1-folded)
    require(np.max(np.abs(w.sum(1)-1))<1e-12,'kernel mass')
    return idx,w
def along(a,k):
    idx,w=stencil(a.shape[-1],k)
    return sum(a[...,idx[:,i]]*w[:,i] for i in range(w.shape[1]))
def enlarge(lo,k='cubic'):
    if k=='replicate':return np.repeat(np.repeat(lo,4,-2),4,-1)
    return along(along(lo,k).swapaxes(-1,-2),k).swapaxes(-1,-2)
def interpolate(lo,blur=PRIMARY):
    require(lo.ndim==2,'NIR only')
    out={k:enlarge(lo,k) for k in ('replicate','linear','cubic')}
    guess=out['cubic']
    for n in range(1,max(COUNTS)+1):
        guess=guess+enlarge(lo-degrade(guess,blur))
        if n in COUNTS:out['back'+str(n)]=guess
    return out
def subcells(a):
    h,w=a.shape[-2:]
    return a.reshape(a.shape[:-2]+(h//4,4,w//4,4)).swapaxes(-2,-3).reshape(a.shape[:-2]+(h//4,w//4,16))
def image(patches):
    m,n=patches.shape[-3:-1]
    return patches.reshape(patches.shape[:-3]+(m,n,4,4)).swapaxes(-2,-3).reshape(patches.shape[:-3]+(4*m,4*n))
def patches(lo,multi):
    x=lo if multi else lo[3:4]
    planes=np.pad(x,((0,0),(2,2),(2,2)),mode='symmetric')
    windows=np.lib.stride_tricks.sliding_window_view(planes,(5,5),axis=(1,2))
    flat=(windows-x[...,None,None]).transpose(1,2,0,3,4).reshape(lo.shape[1:]+(-1,))/.05
    return flat
def linear_fit(items,multi):
    k=100 if multi else 25
    xtx=np.zeros((k,k));xty=np.zeros((k,16));n=0
    for piece in items:
        hi,lo=piece[:2]
        weight=piece[2] if len(piece)>2 else 1
        X=patches(lo,multi)[8:-8,8:-8].reshape(-1,k)
        Y=((subcells(hi[3])-lo[3,:,:,None])/.05)[8:-8,8:-8].reshape(-1,16)
        xtx+=weight*(X.T@X);xty+=weight*(X.T@Y);n+=len(X)*weight
    return {f'lin{4 if multi else 1}_{i}':np.linalg.solve(xtx/n+v*np.eye(k),xty/n)
            for i,v in enumerate(LAMBDAS)}
def linear_all(lo,fits):
    results={}
    for multi,k in ((False,25),(True,100)):
        block={name:v for name,v in fits.items() if v.shape[0]==k}
        if not block:continue
        X=patches(lo,multi)
        for name,v in block.items():results[name]=image((X@v)*.05+lo[3,:,:,None])
    return results
def d4(a,op):
    y=np.rot90(a,int(op)%4,axes=(-2,-1))
    return y[...,::-1] if op>=4 else y
def inner(a,side=96):
    h,w=a.shape[-2:];i=(h-side)//2;j=(w-side)//2
    require(i>=0 and j>=0 and 2*i+side==h and 2*j+side==w,'unbalanced crop')
    return a[...,i:i+side,j:j+side]
def rmse(pred,true):
    return float(np.sqrt(np.mean((pred-true)**2,dtype=np.float64)))

