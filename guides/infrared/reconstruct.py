"""Reconstruct the frozen inputs from public Cloud Optimized GeoTIFF ranges.

This entry point never reruns catalog search, falls back to a newer scene or changes
an existing array. Run with OPEN_COG_ACCESS=1 for missing public data.
"""
import argparse,json
from pathlib import Path
import numpy as np
from design import D,hashbytes,h,BANDS
from rangeio import require,region
def get(r):
    directory=D/'data'/r['split'];directory.mkdir(parents=True,exist_ok=True)
    target=directory/(r['region']+'.npy')
    if target.exists():
        array=np.load(target,allow_pickle=False)
        require(array.dtype==np.uint16 and array.shape==(len(r['windows']),4,160,160) and hashbytes(array.tobytes())==r['chip'],'input changed')
        return
    row=r['block_row'];col=r['block_col']
    def read(key):
        a=r['properties'][key]
        step=2 if key=='scl' else 1
        block,record=region(a,r['epsg'],row//step,col//step,1024//step,raster_check=True)
        require(record==r['assets'][key],'upstream asset or decode differs from the frozen receipt')
        return block
    quality=read('scl')
    stack=np.stack([read(k) for k in BANDS])
    fields=[]
    for window in r['windows']:
        i=window['row']-row;j=window['col']-col
        mask=np.ascontiguousarray(quality[i//2:i//2+80,j//2:j//2+80])
        field=np.ascontiguousarray(stack[:,i:i+160,j:j+160])
        require(hashbytes(mask.tobytes())==window['mask'] and hashbytes(field.tobytes())==window['chip'],'window mismatch')
        fields.append(field)
    batch=np.stack(fields)
    require(hashbytes(batch.tobytes())==r['chip'],'region mismatch')
    with target.open('xb') as f:np.save(f,batch,allow_pickle=False)
def main():
    p=argparse.ArgumentParser()
    p.add_argument('--first-training-site',action='store_true',help='Reconstruct one fixed example, then stop.')
    args=p.parse_args()
    index=json.loads((D/'index.json').read_text())
    selected=index['regions']
    if args.first_training_site:selected=[r for r in selected if r['split']=='train'][:1]
    for i,r in enumerate(selected,1):
        get(r)
        print(f"{i} / {len(selected)}  {r['region']}  hashes match",flush=True)
    print('Contains modified Copernicus Sentinel data 2020')
if __name__=='__main__':main()
