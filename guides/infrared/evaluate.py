"""Execute a single frozen holdout evaluation. Requires the completed model and validation receipts."""
import argparse,json,time,csv,os
import numpy as np
from design import D,h,encoded,save,hashbytes
from operators import inner,rmse,SEEDS,STEPS,NETS,BLURS,degrade,split,load,verify_list,interpolate,linear_all
from rangeio import require
from learn import forward
from validate import VAL,estimates,tables,load_models,pick
from metrics import features,score,decide
RESULT=D/'holdout'
def per_site(high,blur,stats,coeffs,nets,include_seeds):
    lo=degrade(high,blur)
    runs=[estimates(x,blur,stats,coeffs,nets,seeds=include_seeds) for x in lo]
    pred={k:np.stack([r[k] for r in runs]) for k in runs[0]}
    def measure(side):
        assay=features(high,lo,side)
        return dict(rgb=assay['rgb_stats'],fields=len(high),
                    methods={name:score(value,assay,blur) for name,value in pred.items()})
    return measure(96),measure(64) if include_seeds else None,pred
def census(scores,basepath):
    with (basepath/'regional-measures.csv').open('w',newline='') as file:
        wr=csv.writer(file)
        head=None
        for group,rows in scores.items():
            for code,item in rows.items():
                for m,record in item['methods'].items():
                    if not head:
                        head=list(record)
                        wr.writerow(['condition','region','windows','estimator']+head)
                    assert set(record)==set(head)
                    wr.writerow([group,code,item['fields'],m]+[record[k] for k in head])
def run():
    verify_list(D/'evaluation.sha256')
    require(not RESULT.exists(),'a holdout attempt already exists')
    chosen=json.loads((VAL/'decision.json').read_text())
    assert set(chosen['sites'])=={r['region'] for r in split('validation')}
    assert all(chosen[k]==v for k,v in pick(chosen['means']).items())
    held=split('test')
    assert len(held)>=19
    models={(m,chosen['step'][m]):z for m,z in load_models(chosen['step']).items()}
    stats,coeffs=tables()
    coeffs={v:coeffs[v] for v in chosen['ridge'].values()}
    RESULT.mkdir()
    save(RESULT/'started.json',dict(protocol=h(D/'evaluation.sha256'),timestamp=time.time(),ids=[v['region'] for v in held]))
    groups={k:{} for k in ['nominal','inner','box','soft']}
    hashes={};start=time.perf_counter()
    fields={}
    for region in held:
        name=region['region'];high=load(region,sealed=True)
        for code,blur in zip(['nominal','box','soft'],BLURS,strict=True):
            series,narrow,output=per_site(high,blur,stats,coeffs,models,code=='nominal')
            groups[code][name]=series
            if code=='nominal':
                groups['inner'][name]=narrow
                hashes[name]={k:hashbytes(np.ascontiguousarray(v).tobytes()) for k,v in output.items()}
                # Store only the frozen predictions needed for the reader and an independent check.
                for key in sorted({'multi','nir','masked',chosen['control'],'cubic'}):
                    fields[name+'--'+key]=output[key]
            else:assert narrow is None
        print(name,'measured',len(high),'windows',flush=True)
    elapsed=time.perf_counter()-start
    results=decide(groups,chosen)
    save(RESULT/'scores.json',groups);save(RESULT/'predictions.json',hashes)
    np.savez(RESULT/'nominal.npz',**fields)
    census(groups,RESULT)
    save(RESULT/'decision.json',results)
    save(RESULT/'receipt.json',dict(review='Contains modified Copernicus Sentinel data 2020',evaluation_sha256=h(D/'evaluation.sha256'),
                                   elapsed_seconds=elapsed,hashes={k:h(RESULT/k) for k in ['decision.json','scores.json','predictions.json','nominal.npz','regional-measures.csv']}))
    print('Finished frozen evaluation',len(held),'regions',results['gates'],round(elapsed,2),'s')
    for label in ['primary','neural','masked','ndvi','angle']:
        item=results[label]
        print(label, [item[k] for k in ('control','difference','interval','wins')] if item else 'undefined')
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--evaluate-frozen-test',action='store_true',required=True)
    p.parse_args()
    run()
