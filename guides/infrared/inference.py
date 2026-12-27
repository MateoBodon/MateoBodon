"""Diagnostic CPU cost for the selected reconstruction pipelines. Validation inputs only."""
import json, time, os
import numpy as np
from design import save, D
from operators import verify_list, split, load, degrade, enlarge, linear_all, NETS
from validate import VAL, tables, load_models
from learn import forward
def main():
    verify_list(D/'validation.sha256')
    dest=VAL/'inference.json'
    if dest.exists():raise SystemExit('CPU diagnostic already recorded')
    prefs=json.loads((VAL/'decision.json').read_bytes())
    stats,coeffs=tables()
    nets=load_models(prefs['step'])
    methods=list(dict.fromkeys(['cubic',prefs['control'],'nir','multi','masked']))
    def predict(name,x):
        if name in NETS:return np.mean([forward(net,x,stats,name) for net in nets[name]],axis=0)
        if name.startswith('back'):
            z=enlarge(x[3])
            for _ in range(int(name[4:])):z+=enlarge(x[3]-degrade(z))
            return z
        if name.startswith('lin'):return linear_all(x,{name:coeffs[name]})[name]
        return enlarge(x[3],name)
    examples=[degrade(load(r)[0]) for r in split('validation')]
    for n in methods:assert predict(n,examples[0]).shape==(160,160)
    begin=os.getloadavg()
    raw={name:[] for name in methods}
    cpu={name:[] for name in methods}
    for k in range(len(methods)):
        for i,x in enumerate(examples):
            j=(k+i)%len(methods)
            for n in methods[j:]+methods[:j]:
                init=time.perf_counter_ns()
                t=time.process_time_ns()
                ans=predict(n,x)
                elapsed=time.process_time_ns()-t
                wall=time.perf_counter_ns()-init
                cpu[n].append(elapsed)
                raw[n].append(wall)
                assert np.isfinite(ans).all()
                del ans
    summary={n:dict(calls=len(v),wall_us=[float(y) for y in np.quantile(v,[.25,.5,.75])/1e3],
                    cpu_us=[float(y) for y in np.quantile(cpu[n],[.25,.5,.75])/1e3]) for n,v in raw.items()}
    save(dest,dict(methods=summary,wall_ns=raw,cpu_ns=cpu,load_start=list(begin),load_end=list(os.getloadavg()),
                   protocol='First validation window per region. One warm call per method. Rotate order per site and pass. Single CPU thread. Includes input transforms and bicubic residual addition. Excludes degradation, data loading, evaluation and output release. Local diagnostic, no speed claim.'))
    print('CPU time median, microseconds',{m:round(s['cpu_us'][1],1) for m,s in summary.items()})
if __name__=='__main__':main()
