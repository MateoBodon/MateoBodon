"""Independent readback by OpenAI Codex. No training, inference or project imports.
Contains modified Copernicus Sentinel data 2020. Emits aggregates only.
"""
from pathlib import Path
from hashlib import sha256
import json, csv, math, statistics, sys
import numpy as np
if not __debug__: raise SystemExit("Run without optimization.")
src=Path(__file__).resolve().parent
def load(name): return json.loads((src/name).read_text())
def digest(name):
    with (src/name).open('rb') as f:
        h=sha256()
        for block in iter(lambda:f.read(1048576),b''):h.update(block)
        return h.hexdigest()
def csvrows(name):
    with (src/name).open() as f:return list(csv.DictReader(f))
def match(a,b,tol=1e-12):
    dx=float(np.max(abs(np.array(a,dtype='float64')-np.array(b,dtype='float64'))))
    if not dx<=tol:raise AssertionError((a,b,dx))
    return dx
def manifest(name):
    pairs=[s.split() for s in (src/name).read_text().splitlines()]
    assert len(set(k for h,k in pairs))==len(pairs)
    for v,k in pairs:
        assert not Path(k).is_absolute() and '..' not in Path(k).parts
        assert digest(k)==v,k
    return len(pairs)

receipt=load('holdout/receipt.json')
started=load('holdout/started.json')
assert digest('evaluation.sha256')==receipt['evaluation_sha256']==started['protocol']
for n,h in receipt['hashes'].items():
    assert n in ('decision.json','predictions.json','regional-measures.csv','scores.json','nominal.npz')
    assert digest('holdout/'+n)==h
assert len(receipt['hashes'])==5
locks={n:manifest(n) for n in ['design.sha256','selection-code.sha256','training.sha256','validation.sha256','evaluation.sha256']}
audit=load('analysis/data-audit.json'); index=load('index.json')
regions={x['region']:x for x in index['regions']}
ids=sorted(k for k,r in regions.items() if r['split']=='test')
assert ids==started['ids'] and len(ids)==24
assert audit['index_sha256']==digest('index.json')
assert {tuple(r['band_order']) for r in regions.values()}=={('blue','green','red','nir')}
fit={}
for seed in [101,293,919]:
    n,m,v=[load('fits/'+name+'-'+str(seed)+'.json') for name in ('nir','masked','multi')]
    assert n['sample_stream']==m['sample_stream']==v['sample_stream']
    assert m['initial']==v['initial'] and m['parameter_count']==v['parameter_count']<n['parameter_count']
    assert all(f['train_only'] and f['updates']==1536 and f['seed']==seed for f in (n,m,v))
    fit[seed]=[n['parameter_count'],m['parameter_count'],v['parameter_count']]

# Select from the frozen validation table alone. Preserve column order for ties.
votes=csvrows('validation/per-region.csv')
summary=votes.pop()
assert summary['region']=='Mean'
assert sorted(r['region'] for r in votes)==sorted(k for k,r in regions.items() if r['split']=='validation')
assert len(votes)==10 and len(votes[0])==25
means={k:statistics.fmean(float(row[k]) for row in votes) for k in votes[0] if k!='region'}
def best(keys): return min(keys,key=means.get)
nets={m:best([f'{m}_{s}' for s in [512,1024,1536]]) for m in ('nir','multi','masked')}
ridge={b:best([f'lin{b}_{i}' for i in range(4)]) for b in ('1','4')}
plain=['replicate','linear','cubic','back1','back2','back4','back8',ridge['1'],nets['nir']]
control=best(plain)
short=best([k for k in plain if k not in ('back4','back8')])
prior=load('validation/decision.json')
assert digest('validation.sha256')==prior['validation_lock']
assert nets=={k:f'{k}_{v}' for k,v in prior['step'].items()} and ridge==prior['ridge']
assert control==short==nets['nir'] and prior['control']==prior['short_control']=='nir'
for k,v in means.items():match(v,prior['means'][k]);match(v,summary[k])
for x in votes:
    for k in means:match(x[k],prior['sites'][x['region']][k])

# Explicit separable linear operators. Fold half-sample symmetric boundaries.
def reflect(i,L):
    return np.minimum(i%(2*L),2*L-1-i%(2*L))
def matrix(L,idx,weight):
    out=np.zeros((len(idx),L))
    np.add.at(out,(np.arange(len(idx))[:,None],reflect(idx,L)),weight)
    return out
d=np.arange(-3,4)
kernel=np.exp(-0.5*(d/0.6)**2)
blur=matrix(160,np.arange(160)[:,None]+d,kernel/kernel.sum())
D=blur.reshape(40,4,160).mean(1)
u=(np.arange(160)+0.5)/4-0.5
j=np.floor(u).astype(int)[:,None]+np.arange(-1,3)
a=abs(u[:,None]-j)
W=np.where(a<=1,1.-2.5*a*a+1.5*a**3,.5*(2-a)**2*(1-a))
U=matrix(40,j,W)
match(U.sum(1),1);match(D.sum(1),1)
def apply(A,x):return (A@x)@A.T
def cut(x,k=32):return x[...,k:-k,k:-k]
def rms(x):return float(np.sqrt(np.mean(np.square(x))))
def sobel(n):
    # Crop after computing the centered 3x3 stencil, so no padding enters.
    def wide(x):
        v=x[...,2:]-x[...,:-2]
        return v[...,:-2,:]+2*v[...,1:-1,:]+v[...,2:,:]
    return cut(np.hypot(wide(n),wide(n.swapaxes(-1,-2)).swapaxes(-1,-2)),31)
def diag(y,rgb,x):
    # Channels first, all flattened over the common eligible reference pixels.
    z=np.vstack((rgb,y))
    a,b=x[3]-x[2],x[3]+x[2]
    estimate=(y-rgb[2])/np.maximum(y+rgb[2],.05)
    dvi=estimate-a/b
    # Compute angle via the length of the orthogonal component to avoid acos cancellation.
    len2=(x*x).sum(0)
    assert np.all(len2>0) and np.all((z*z).sum(0)>0)
    dot=(z*x).sum(0)
    delta=z-x*(dot/len2)
    angle=np.degrees(np.arctan2(np.sqrt((delta*delta).sum(0)*len2),dot))
    return dict(ndvi_mae=float(abs(dvi).mean()),ndvi_bias=float(dvi.mean()),angle=float(angle.mean()),
                denominator_floor=int((y+rgb[2]<.05).sum()))
record={(r['condition'],r['region'],r['estimator']):r for r in csvrows('holdout/regional-measures.csv')}
checksums=load('holdout/predictions.json')
methods=['cubic','nir','masked','multi']
scores={m:[] for m in methods}
maxdiff={'bicubic':0.0}
nfields=0
with np.load(src/'holdout/nominal.npz',allow_pickle=False) as pred:
    assert sorted(pred.files)==sorted(r+'--'+m for r in ids for m in methods)
    for region in ids:
        path='data/test/'+region+'.npy'
        assert audit['hashes'][path]==digest(path)
        dn=np.load(src/path,allow_pickle=False)
        assert dn.shape==(len(regions[region]['windows']),4,160,160) and dn.dtype==np.uint16 and dn.min()>0
        nfields+=len(dn)
        ref=dn.astype(np.float64)*.0001
        low=apply(D,ref)
        common=apply(U,low)
        gt=cut(ref).transpose(1,0,2,3).reshape(4,-1)
        mask=(gt[3]+gt[2])>=.05
        assert mask.any()
        vis=cut(common[:,:3]).transpose(1,0,2,3).reshape(3,-1)[:,mask]
        x=gt[:,mask]
        gradient=sobel(ref[:,3]).ravel()
        edge=gradient>=np.quantile(gradient,.90)
        for method in methods:
            y=pred[region+'--'+method]
            assert y.shape==ref[:,3].shape and np.isfinite(y).all()
            assert sha256(y.tobytes()).hexdigest()==checksums[region][method]
            if method=='cubic':maxdiff['bicubic']=max(maxdiff['bicubic'],match(y,common[:,3],2e-13))
            estimate=cut(y).ravel()
            e=estimate-gt[3]
            sc=dict(rmse=rms(e),bias=float(e.mean()),below=int((estimate<0).sum()),above=int((estimate>1).sum()),
                    usable=int(mask.sum()),unusable=int((~mask).sum()),bad_norm=0,pixels=len(e),edge_count=int(edge.sum()),
                    edge_rmse=rms(e[edge]),**diag(estimate[mask],vis,x))
            archived=record['nominal',region,method]
            assert int(archived['windows'])==len(dn)
            for key,value in sc.items():
                maxdiff[key]=max(maxdiff.get(key,0),match(value,archived[key],1e-10 if key=='angle' else 3e-13))
            sc['inner']=rms(cut(y-ref[:,3],48))
            match(sc['inner'],record['inner',region,method]['rmse'])
            sc['consistency']=rms(cut(apply(D,y)-low[:,3],8))
            match(sc['consistency'],archived['consistency'])
            sc['same_mask_rmse']=rms(e[mask])
            sc['same_mask_mae']=float(abs(e[mask]).mean())
            # Post hoc score decomposition. The exact same saved NIR prediction is reused.
            perfect=diag(estimate[mask],x[:3],x)
            sc['reference_rgb_ndvi']=perfect['ndvi_mae']
            sc['reference_rgb_angle']=perfect['angle']
            scores[method].append(sc)
assert nfields==87
# One common resampling plan across all endpoints. Count region multiplicities.
indices=np.random.Generator(np.random.PCG64(271828)).integers(0,len(ids),size=(20000,len(ids)))
weights=np.zeros(indices.shape,dtype=np.float64)
np.add.at(weights,(np.arange(len(indices))[:,None],indices),1/len(ids))
def col(method,key):
    return np.array([x[key] for x in scores[method]])
def logged(method,scope,key='rmse'):
    return np.array([float(record[scope,z,method][key]) for z in ids])
def compare(v,w):
    delta=v-w
    lo,hi=np.quantile(weights@delta,[.025,.975],method='linear')
    return dict(estimate=float(v.mean()),comparator=float(w.mean()),difference=float(delta.mean()),
                median=float(np.median(delta)),relative=float(delta.mean()/w.mean()),
                interval=[float(lo),float(hi)],wins=int(np.count_nonzero(delta<0)),
                ties=int(np.count_nonzero(delta==0)),sites=len(v))
def pair(key='rmse',vs='nir',model='multi'):
    return compare(col(model,key),col(vs,key))
results={'primary':pair(),'neural':pair(),'masked':pair(vs='masked'),'ndvi':pair('ndvi_mae'),
    'angle':pair('angle'),'edge':pair('edge_rmse'),'forward':pair('consistency'),'inner_short':pair('inner')}
sensitivity={key:compare(logged('multi',key),logged('nir',key)) for key in ['box','soft']}
sensitivity['inner']=pair('inner')
p=results['primary']
valid=all(s['usable'] and s['bad_norm']==0 for m in ('nir','multi') for s in scores[m])
gates=dict(primary=p['interval'][1]<-.0001 and p['relative']<=-.01 and results['neural']['interval'][1]<0,
           visible_attribution=results['masked']['interval'][1]<0,
           spectral=bool(valid and results['ndvi']['interval'][1]<=0 and results['angle']['interval'][1]<=0),
           blur=all(sensitivity[k]['difference']<=0 for k in ['box','soft']))
# The masked interval is an additional condition for claiming a color contribution.
gates['visible_attribution']=bool(gates['primary'] and gates['visible_attribution'])
gates['recommend']=all(gates.values())
d=load('holdout/decision.json')
assert gates==d['gates']
for source,archive in ((results,d),(sensitivity,d['sensitivity'])):
    for name,obj in source.items():
        for key,value in obj.items():
            match(value,archive[name][key],2e-10 if name=='angle' else 2e-13)
residual=col('multi','rmse')-col('nir','rmse')
order=[ids[i] for i in np.argsort(residual)]
assert d['order']==order and d['median_display']==order[11]
delete={k:float(residual[[site[0]!=k for site in ids]].mean()) for k in 'ABCDEF'}
for k,val in delete.items():match(val,d['omit_latitude'][k])
def total(key,method): return int(sum(col(method,key)))
def both_better(vs):
    return ((col('multi','ndvi_mae')<col(vs,'ndvi_mae'))&(col('multi','angle')<col(vs,'angle')))
same=np.where((residual>0)&both_better('nir'))[0]
def regional(i):
    return {'id':ids[i],'windows':len(regions[ids[i]]['windows']),
            'delta':{k:float(col('multi',k)[i]-col('nir',k)[i]) for k in ('rmse','ndvi_mae','angle','reference_rgb_ndvi','reference_rgb_angle')}}
extras={k:pair(k) for k in ('same_mask_rmse','same_mask_mae','reference_rgb_ndvi','reference_rgb_angle')}
extras.update(multi_vs_cubic=pair(vs='cubic'),nir_vs_cubic=pair(vs='cubic',model='nir'),
              masked_ndvi=pair('ndvi_mae',vs='masked'),masked_angle=pair('angle',vs='masked'),
              cubic_ndvi=pair('ndvi_mae',vs='cubic'),cubic_angle=pair('angle',vs='cubic'))
extra=dict(exploratory_only=extras,sites_worse_rmse_better_both=len(same),
           median_site=d['median_display'],strongest_win=order[0],largest_loss=order[-1],
           by_region=[regional(i) for i in np.argsort(residual)],
           seed_gaps_from_region_scores_only={str(s):float((logged('multi_run'+str(s),'nominal')-logged('nir_run'+str(s),'nominal')).mean()) for s in fit})
report=dict(credit='OpenAI Codex | metric verification only. Contains modified Copernicus Sentinel data 2020.',
        python=sys.version.split()[0],numpy=np.__version__,evaluation_sha256=started['protocol'],
        verification_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),manifest_files=locks,
        prediction_arrays=len(ids)*len(methods),test_regions=len(ids),test_windows=nfields,
        fit_log_parameter_counts_nir_masked_multi=fit, validation=dict(regions=len(votes),means=means,net=nets,
          control=control,short_control=short,ridge=ridge),max_abs_regional_score_difference=maxdiff,
        nominal={m:{k:float(col(m,k).mean()) for k in ['rmse','bias','edge_rmse','ndvi_mae','angle','consistency']} for m in methods},
        totals={m:{k:total(k,m) for k in ('pixels','usable','unusable','bad_norm','denominator_floor','below','above')} for m in methods},
        paired=results,blur_csv_and_inner_arrays=sensitivity,gates=gates,omit_latitude=delete,diagnostics=extra)
print(json.dumps(report,indent=2,allow_nan=False))
