"""Field-level measurements and paired geographic uncertainty. No data access and no model selection."""
import math
import numpy as np
from scipy.ndimage import sobel
from operators import inner,rmse,degrade,enlarge,PRIMARY
from rangeio import require
LABELS=('blue','green','red','nir')
def band_stats(pred,obs):
    diff=pred-obs
    return dict(rmse=float(np.sqrt(np.mean(diff*diff))),bias=float(diff.mean()),below=int(np.sum(pred<0)),above=int(np.sum(pred>1)))
def features(ref,lo,side=96):
    assert ref.ndim==4 and ref.shape[1:]==(4,160,160) and lo.shape==(len(ref),4,40,40)
    target=inner(ref,side)
    shown=inner(enlarge(lo[:,:3]),side)
    mag=np.hypot(np.stack([sobel(z,axis=0) for z in ref[:,3]]),
                 np.stack([sobel(z,axis=1) for z in ref[:,3]]))
    edge_strength=inner(mag,side)
    # Only observed values, recorded at 1/10,000 precision, determine this mask.
    observed=np.rint(target[:,[2,3]]*10000).astype(np.int32)
    bright=observed.sum(axis=1)>=500
    edge=edge_strength>=np.quantile(edge_strength,.9)
    common=dict(ref=target,rgb=shown,bright=bright,edge=edge,coarse=inner(lo[:,3],side//4),
                rgb_stats={label:band_stats(shown[:,n],target[:,n]) for n,label in enumerate(LABELS[:3])})
    return common
def spectral(truth,recon,valid):
    require(truth.shape==recon.shape and truth.shape[1]==4,'spectral geometry')
    require(valid.shape==truth[:,3].shape,'spectral mask geometry')
    denominator=truth[:,3]+truth[:,2]
    estimated=recon[:,3]+recon[:,2]
    prod=np.sqrt(np.sum(truth**2,axis=1)*np.sum(recon**2,axis=1))
    invalid=valid & ((prod<=0)|~np.isfinite(prod))
    count=int(np.count_nonzero(valid))
    failed=int(invalid.sum())
    result=dict(usable=count,unusable=int(valid.size-count),bad_norm=failed,
                denominator_floor=int(np.sum((estimated<.05)&valid)),ndvi_mae=None,ndvi_bias=None,angle=None)
    if not count:return result
    truth_index=(truth[:,3]-truth[:,2])[valid]/denominator[valid]
    fit_index=(recon[:,3]-recon[:,2])[valid]/np.maximum(.05,estimated[valid])
    result['ndvi_mae']=float(np.mean(np.abs(fit_index-truth_index)))
    result['ndvi_bias']=float(np.mean(fit_index-truth_index))
    if not failed:
        cos=(truth*recon).sum(axis=1)[valid]/prod[valid]
        result['angle']=float(np.rad2deg(np.arccos(np.clip(cos,-1,1))).mean())
    return result
def score(pred,context,blur=PRIMARY):
    true=context['ref'];side=true.shape[-1]
    estimate=inner(pred,side)
    truth=true[:,3];edge=context['edge']
    require(truth.shape==estimate.shape and np.all(np.isfinite(estimate)),'invalid geometry or values')
    complete=np.concatenate([context['rgb'],estimate[:,None]],axis=1)
    out=band_stats(estimate,truth)
    out.update(spectral(true,complete,context['bright']))
    out.update(edge_count=int(edge.sum()),pixels=int(edge.size),edge_rmse=rmse(estimate[edge],truth[edge]),
               consistency=rmse(inner(degrade(pred,blur),side//4),context['coarse']))
    return out
def same_region_draws(names):
    require(len(set(names))==len(names)>0,'regions must occur once')
    return np.random.default_rng(271828).integers(0,len(names),size=(20000,len(names)))
def contrast(d,keys,draws,method,reference,metric='rmse'):
    def col(m):return [d[k]['methods'][m][metric] for k in keys]
    a=col(method);b=col(reference)
    if any(x is None or not np.isfinite(x) for x in a+b):return None
    base=float(np.mean(b));avg=float(np.mean(a))
    delta=np.array(a)-np.array(b);means=delta[draws].mean(1)
    bounds=np.quantile(means,[.025,.975],method='linear')
    return dict(method=method,control=reference,endpoint=metric,estimate=avg,comparator=base,
                difference=float(delta.mean()),relative=float(delta.mean()/base) if base else None,interval=bounds.tolist(),
                sites=int(len(delta)),wins=int(np.sum(delta<0)),ties=int(np.sum(delta==0)),
                median=float(np.median(delta)),by_region={k:float(v) for k,v in zip(keys,delta)})
def decide(scores,selected):
    keys=sorted(scores['nominal'])
    assert all(sorted(s)==keys for s in scores.values())
    draws=same_region_draws(keys)
    control=selected['control'];short=selected['short_control']
    def change(branch='nominal',against=control,endpoint='rmse'):
        return contrast(scores[branch],keys,draws,'multi',against,endpoint)
    prim=change();nir=change(against='nir');matched=change(against='masked')
    ndvi=change(endpoint='ndvi_mae');angle=change(endpoint='angle')
    sobel_edge=change(endpoint='edge_rmse');consistent=change(endpoint='consistency')
    extra={b:change(b) for b in ('box','soft','inner')}
    bounds=all(item is not None for item in (prim,nir,matched))
    passes=bool(bounds and prim['interval'][1]<-.0001 and prim['relative'] is not None and prim['relative']<=-.01 and nir['interval'][1]<0)
    ablated=bool(passes and matched['interval'][1]<0)
    spectral_gate=bool((ndvi is not None and angle is not None) and ndvi['interval'][1]<=0 and angle['interval'][1]<=0)
    blur_gate=bool(all(extra[b] is not None and extra[b]['difference']<=0 for b in ('box','soft')))
    if not prim:raise RuntimeError('missing primary region')
    delta=prim['by_region']
    order=sorted(keys,key=lambda k:(delta[k],k))
    # Even cohorts break equal central distances lexicographically. No choice by image appearance.
    center=min(keys,key=lambda k:(round(abs(delta[k]-prim['median']),14),k))
    leave={}
    for letter in sorted(set(k[0] for k in keys)):
        remainder=[delta[k] for k in keys if k[0]!=letter]
        leave[letter]=float(np.mean(remainder)) if remainder else None
    means={c:{name:float(np.mean([d[k]['methods'][name]['rmse'] for k in keys])) for name in d[keys[0]]['methods']} for c,d in scores.items()}
    return dict(primary=prim,neural=nir,masked=matched,edge=sobel_edge,forward=consistent,
                ndvi=ndvi,angle=angle,sensitivity=extra,inner_short=change('inner',short),
                gates=dict(primary=passes,visible_attribution=ablated,spectral=spectral_gate,blur=blur_gate,recommend=bool(ablated and spectral_gate and blur_gate)),
                omit_latitude=leave,order=order,median_display=center,means=means,
                note='Conditional paired site bootstrap. No pixel-level resampling or population inference.')

