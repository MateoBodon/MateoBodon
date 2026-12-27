"""One-way local receipts for the fixed experiment. A later change never overwrites an existing seal."""
from pathlib import Path
import json,sys
from design import D,h
from operators import verify_list
from rangeio import require
def freeze(label):
    verify_list(D/'design.sha256');verify_list(D/'selection-code.sha256')
    files=['design.sha256','selection-code.sha256','index.json','analysis/data-audit.json','operators.py','learn.py',
           'audit.py','test_pipeline.py','test_measure.py','validate.py','metrics.py','evaluate.py','inference.py','seal.py']
    if label=='training':
        require(not (D/'fits').exists(),'expect clean fit area')
        q=json.loads((D/'analysis/data-audit.json').read_bytes())
        require(q['index_sha256']==h(D/'index.json'),'index changed')
    if label in ('validation','evaluation'):
        verify_list(D/'training.sha256')
        checkpoint=D/'fits/complete.json'
        require(json.loads(checkpoint.read_text())['training_signature']==h(D/'training.sha256'),'training input mismatch')
        files+=['training.sha256']
        files+=sorted('fits/'+f.name for f in (D/'fits').iterdir() if f.is_file())
        require(len(list((D/'fits').glob('*-*-*.npz')))==27,'missing checkpoints')
    if label=='evaluation':
        verify_list(D/'validation.sha256')
        decision=json.loads((D/'validation/decision.json').read_text())
        require(decision['validation_lock']==h(D/'validation.sha256'),'foreign validation record')
        files+=['validation.sha256','validation/decision.json','validation/per-region.csv','validation/inference.json']
        require(not (D/'holdout').exists(),'test must remain sealed')
    dest=D/(label+'.sha256')
    body=''.join(h(D/p)+'  '+p+'\n' for p in files)
    if dest.exists():require(dest.read_text()==body,'sealed input changed')
    else:dest.write_text(body)
    verify_list(dest)
    print(label,len(files),h(dest))
if __name__=='__main__':
    assert len(sys.argv)==2 and sys.argv[1] in ('training','validation','evaluation')
    freeze(sys.argv[1])
