"""Small CPU residual fits. The test images never enter this module."""
import os, json, time, math, sys
from pathlib import Path
import numpy as np
import torch
from torch import nn
from design import D, hashbytes, h, save
from rangeio import require
from operators import NETS, SEEDS, STEPS, degrade, enlarge, linear_fit, d4, split, load, verify_list
MODEL=D/'fits'
torch.set_num_threads(1)
torch.set_num_interop_threads(1)
torch.use_deterministic_algorithms(True)
def model(mode,seed):
    require(mode in NETS,'network mode')
    d,w=(1,25) if mode=='nir' else (4,24)
    torch.manual_seed(int(seed))
    net=nn.Sequential(nn.Conv2d(d,w,3,padding=1),nn.ReLU(),nn.Conv2d(w,w,3,padding=1),nn.ReLU(),
                      nn.Conv2d(w,w,3,padding=1),nn.ReLU(),nn.Conv2d(w,16,3,padding=1),nn.PixelShuffle(4))
    nn.init.zeros_(net[6].weight);nn.init.zeros_(net[6].bias)
    return net
def net_hash(net):
    return hashbytes(b''.join(p.detach().cpu().numpy().tobytes() for p in net.parameters()))
def parameters(net):return sum(p.numel() for p in net.parameters())
def output(path,net):
    params={k:v.detach().cpu().numpy() for k,v in net.state_dict().items()}
    np.savez(path,**params)
def restore(path,mode,seed):
    net=model(mode,seed)
    with np.load(path,allow_pickle=False) as data:
        objects={k:torch.from_numpy(data[k]) for k in data.files}
    net.load_state_dict(objects,strict=True)
    net.eval()
    return net
def transform(x,mode):
    require(x.shape[-3]==4,'channel order')
    if mode=='nir':return x[...,-1:,:,:]
    if mode=='masked':
        x=x.copy();x[...,:3,:,:]=0
    return x
def standard(x,stats):
    return ((x-stats[0,:,None,None])/stats[1,:,None,None]).astype(np.float32)
def norm_inputs(coarse,weights=None):
    require(coarse.ndim==4 and coarse.shape[1]==4,'input stack')
    average=lambda x:np.average(x.mean(axis=(2,3)),axis=0,weights=weights)
    mu=average(coarse)
    sd=np.sqrt(average((coarse-mu[:,None,None])**2))
    stats=np.stack((mu,sd))
    require(np.isfinite(stats).all() and np.all(stats[1]>0),'degenerate inputs')
    return stats
def schedule(seed,n,rows=128,cols=128,steps=STEPS[-1]):
    require(rows>=24 and cols>=24,'insufficient context')
    rng=np.random.Generator(np.random.PCG64(50000+seed))
    return rng.integers(0, [n,rows-24+1,cols-24+1,8], size=(steps,6,4),dtype=np.int32)
def grouped_draws(seed,counts,steps=STEPS[-1]):
    """One equal vote per region at each draw, one uniform window conditional on region."""
    counts=np.asarray(counts,dtype=int)
    require(all(1<=n<=4 for n in counts),'window counts')
    boundaries=np.r_[0,counts.cumsum()[:-1]]
    rng=np.random.Generator(np.random.PCG64(50000+seed))
    region=rng.integers(0,len(counts),size=(steps,6))
    crop=boundaries[region]+rng.integers(0,counts[region])
    coords=rng.integers(0,[17,17,8],size=(steps,6,3))
    return np.concatenate([crop[:,:,None],coords],axis=2).astype('<i4')
def batch(x,y,positions):
    layers=[];labels=[]
    for k,i,j,t in positions:
        i,j=int(i),int(j)
        layers.append(d4(x[k,:,i:i+24,j:j+24],t))
        labels.append(d4(y[k,None,4*i:4*i+96,4*j:4*j+96],t))
    return torch.from_numpy(np.ascontiguousarray(np.stack(layers))),torch.from_numpy(np.ascontiguousarray(np.stack(labels)))
def forward(net,lo,stats,mode):
    z=transform(standard(lo,stats),mode)
    with torch.inference_mode():
        delta=net(torch.from_numpy(z[None].copy()))[0,0].cpu().numpy()
    return enlarge(lo[3])+.03*delta.astype(np.float64)
def step(net,opt,x,y,rate):
    for group in opt.param_groups:group['lr']=rate
    opt.zero_grad(set_to_none=True)
    residual=(net(x)-y)[...,16:-16,16:-16]
    loss=residual.square().mean()
    require(bool(torch.isfinite(loss)),'non-finite objective')
    loss.backward()
    for p in net.parameters():
        require(p.grad is not None and bool(torch.isfinite(p.grad).all()),'invalid gradient')
    opt.step()
    return float(loss.detach())
def fit(mode,seed,x,y,out,counts):
    tic=time.perf_counter()
    net=model(mode,seed);start_hash=net_hash(net)
    opt=torch.optim.Adam(net.parameters(),lr=.001)
    draws=grouped_draws(seed,counts)
    X=transform(x,mode)
    vals=[];snapshots={};signal_steps=0
    if mode=='masked':
        require(np.count_nonzero(X[:,:3])==0,'visible inputs present')
        original=net[0].weight[:,:3].detach().clone()
    for i,q in enumerate(draws,1):
        bx,by=batch(X,y,q)
        loss=step(net,opt,bx,by,.001 if i<=768 else .0003 if i<=1280 else .0001)
        vals.append(loss)
        if mode=='masked':
            require(torch.count_nonzero(net[0].weight.grad[:,:3]).item()==0,'masked-channel gradient')
            signal_steps+=int(torch.count_nonzero(net[0].weight.grad[:,3]).item()>0)
        if i in STEPS:
            if mode=='masked':
                require(signal_steps>0 and torch.equal(net[0].weight[:,:3],original),'masked parameter control')
            file=out/f'{mode}-{seed}-{i}.npz'
            output(file,net)
            chk=restore(file,mode,seed)
            with torch.inference_mode():
                require(net_hash(chk)==net_hash(net) and torch.equal(net(bx),chk(bx)),'checkpoint mismatch')
            snapshots[str(i)]=dict(file=file.name,sha256=h(file),parameters=net_hash(net),replay='exact')
            print(mode,seed,i,'updates',round(time.perf_counter()-tic,2),'s',flush=True)
    log=dict(training_signature=h(D/'training.sha256'),mode=mode,seed=seed,updates=len(draws),train_only=True,parameter_count=parameters(net),initial=start_hash,
             sample_stream=hashbytes(draws.tobytes()),loss_by_64=[float(np.mean(vals[k:k+64])) for k in range(0,len(vals),64)],
             steps_with_nir_gradient=(signal_steps if mode=='masked' else None),weights=snapshots,elapsed_seconds=time.perf_counter()-tic)
    save(out/f'{mode}-{seed}.json',log)
    return log
def weights(selection,root=MODEL):
    return {m:[restore(root/f'{m}-{seed}-{selection[m]}.npz',m,seed) for seed in SEEDS] for m in NETS}
def train():
    verify_list(D/'training.sha256')
    MODEL.mkdir(exist_ok=True)
    if (MODEL/'complete.json').exists():raise SystemExit('completed model set already recorded')
    roster=split('train')
    counts=[len(r['windows']) for r in roster]
    region_weights=[1/n for n in counts for _ in range(n)]
    high=[v for r in roster for v in load(r)]
    low=np.stack([degrade(v) for v in high])
    stats=norm_inputs(low,region_weights)
    np.save(MODEL/'stats.npy',stats,allow_pickle=False)
    fits={}
    for mult in (False,True):fits.update(linear_fit(zip(high,low,region_weights),mult))
    np.savez(MODEL/'linear.npz',**fits)
    X=standard(low,stats)
    Y=np.stack([(v[3]-enlarge(x[3]))/.03 for v,x in zip(high,low)]).astype(np.float32)
    del high,low
    receipt={}
    for i,seed in enumerate(SEEDS):
        for m in NETS[i:]+NETS[:i]:
            file=MODEL/f'{m}-{seed}.json'
            r=json.loads(file.read_text()) if file.exists() else fit(m,seed,X,Y,MODEL,counts)
            require(r['training_signature']==h(D/'training.sha256'),'incorrect frozen inputs')
            require(hashbytes(grouped_draws(seed,counts).tobytes())==r['sample_stream'],'changed draw stream')
            require(r['mode']==m and r['seed']==seed and r['updates']==STEPS[-1],'wrong checkpoint record')
            require(all(h(MODEL/v['file'])==v['sha256'] for v in r['weights'].values()),'weight integrity')
            receipt[m,seed]=r
        require(len({receipt[m,seed]['sample_stream'] for m in NETS})==1,'different positions')
        require(receipt['multi',seed]['initial']==receipt['masked',seed]['initial'],'masked initialization differs')
    result=dict(training_regions=[v['region'] for v in roster],training_signature=h(D/'training.sha256'),
                weights={f'{m}-{s}':h(MODEL/f'{m}-{s}.json') for m,s in receipt},
                seconds=sum(v['elapsed_seconds'] for v in receipt.values()),threads=torch.get_num_threads())
    save(MODEL/'complete.json',result)
    print('Fitting ended. No validation or test reads.',flush=True)
if __name__=='__main__':train()
