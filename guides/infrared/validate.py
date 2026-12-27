"""Pick the comparator, penalties and checkpoints with geography-held validation data only."""
import csv,json,time
import numpy as np
from design import D,h,save,encoded,hashbytes
from operators import split,load,verify_list,inner,rmse,SEEDS,STEPS,NETS,BLURS,LAMBDAS,COUNTS,interpolate,linear_all,degrade
from rangeio import require
from learn import MODEL,weights,forward,net_hash
VAL=D/'validation'
BASES=['replicate','linear','cubic']+['back'+str(i) for i in COUNTS]
BRANCHES={mode:[f'{mode}_{k}' for k in STEPS] for mode in NETS}
LINEAR={n:[f'lin{n}_{i}' for i in range(len(LAMBDAS))] for n in (1,4)}
def tables():
    with np.load(MODEL/'linear.npz',allow_pickle=False) as arr:coeffs={name:arr[name] for name in arr.files}
    stats=np.load(MODEL/'stats.npy',allow_pickle=False)
    return stats,coeffs
def load_models(checkpoints):
    trained=weights(checkpoints)
    for m,models in trained.items():
        for seed,net in zip(SEEDS,models,strict=True):
            obj=json.loads((MODEL/f'{m}-{seed}.json').read_text())
            require(net_hash(net)==obj['weights'][str(checkpoints[m])]['parameters'],'serialized weights differ')
    return trained
def estimates(lo,blur,stats,coeffs,nets,tag_steps=False,seeds=False):
    # This boundary takes only the observed low-resolution array and fitting artifacts.
    require(lo.ndim==3 and lo.shape[0]==4,'input channels')
    predictions=interpolate(lo[3],blur)
    predictions.update(linear_all(lo,coeffs))
    for (m,k),models in nets.items():
        runs=np.stack([forward(net,lo,stats,m) for net in models])
        predictions[m+'_'+str(k) if tag_steps else m]=runs.mean(0)
        if seeds:predictions.update({m+'_run'+str(seed):z for seed,z in zip(SEEDS,runs,strict=True)})
    for name,value in predictions.items():
        require(value.shape==(4*lo.shape[1],4*lo.shape[2]) and np.isfinite(value).all(),'invalid prediction '+name)
    return predictions
def winner(d,names):
    return min(names,key=d.__getitem__)
def pick(d):
    selected={m:int(winner(d,BRANCHES[m]).split('_')[1]) for m in NETS}
    ridges={str(n):winner(d,LINEAR[n]) for n in (1,4)}
    nir=['replicate','linear','cubic','back1','back2','back4','back8',ridges['1'],'nir_'+str(selected['nir'])]
    def friendly(n):return 'nir' if n.startswith('nir_') else n
    return dict(step=selected,ridge=ridges,control=friendly(winner(d,nir)),
                short_control=friendly(winner(d,[v for v in nir if v not in {'back4','back8'}])))
def pool_predictions(items):
    # All windows have the same area. Pool errors first, averaging roots across sites later.
    labels=tuple(items[0])
    assert all(tuple(s)==labels for s in items)
    return {name:float(np.sqrt(np.mean([s[name] for s in items]))) for name in labels}
def evaluate_site(high,stats,coeffs,nets):
    per_window=[]
    for ref in high:
        lo=degrade(ref)
        preds=estimates(lo,BLURS[0],stats,coeffs,nets,tag_steps=True)
        target=inner(ref[3])
        per_window.append({m:float(np.mean((target-inner(v))**2)) for m,v in preds.items()})
    return pool_predictions(per_window)
def main():
    verify_list(D/'validation.sha256')
    VAL.mkdir(exist_ok=True)
    if (VAL/'decision.json').exists():raise SystemExit('Validation decision already frozen')
    assert (D/'fits/complete.json').exists() and (D/'analysis/data-audit.json').exists()
    stats,coeffs=tables()
    networks={(m,k):nets for k in STEPS for m,nets in load_models({name:k for name in NETS}).items()}
    tc=time.perf_counter()
    scores={r['region']:evaluate_site(load(r),stats,coeffs,networks) for r in split('validation')}
    assert len(scores)>=8
    means={n:float(np.mean([s[n] for s in scores.values()])) for n in next(iter(scores.values()))}
    assert set(means)==set(BASES+LINEAR[1]+LINEAR[4]+sum(BRANCHES.values(),[]))
    choice=pick(means)
    result=dict(**choice,means=means,sites=scores,validation_lock=h(D/'validation.sha256'),evaluation='validation only')
    save(VAL/'decision.json',result)
    with (VAL/'per-region.csv').open('w',newline='') as f:
        w=csv.writer(f);w.writerow(['region']+list(means))
        for name,values in scores.items():w.writerow([name]+[values[k] for k in means])
        w.writerow(['Mean']+list(means.values()))
    print(len(scores),'validation sites',len(means),'choices',choice,round(time.perf_counter()-tc,2),'s',flush=True)
    print(sorted(means.items(),key=lambda item:item[1])[:6])
if __name__=='__main__':main()
