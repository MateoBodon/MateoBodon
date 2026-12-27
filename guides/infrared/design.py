"""Fixed target regions. Only the public Kansas TIFF headers and catalog had been probed at design time."""
import hashlib,json,itertools
from pathlib import Path
import pyproj
D=Path(__file__).resolve().parent
CODE=D
ALPHABET="ABCDEF"
SEARCH="https://earth-search.aws.element84.com/v1/search"
COLLECTION="sentinel-2-l2a"
START="2020-06-01T00:00:00Z"
END="2020-09-15T23:59:59Z"
BANDS=('blue','green','red','nir')
ORDER={'blue':'B02','green':'B03','red':'B04','nir':'B08','scl':'SCL'}
GRID=((33.4,-116.60,3.3),(35.9,-120.00,3.6),(38.4,-121.40,4.0),
      (40.9,-121.70,4.0),(43.4,-120.30,4.0),(45.9,-122.10,3.3))
OFFSETS=((256,256),(0,0),(0,512),(512,0),(512,512),(0,256),(256,512),(512,256),(256,0))
def hashbytes(content):
    return hashlib.sha256(content).hexdigest()
def h(p):return hashbytes(p.read_bytes())
def encoded(data):
    return (json.dumps(data,indent=2,sort_keys=True,allow_nan=False)+'\n').encode()
def save(p,data):
    p.parent.mkdir(exist_ok=True,parents=True)
    tmp=p.with_suffix(p.suffix+'.tmp')
    tmp.write_bytes(encoded(data));tmp.replace(p)
def targets():
    regions=[]
    for i,(lat,lon,step) in enumerate(GRID):
        row=[]
        for j in range(12):
            code=ALPHABET[i]+f'{j+1:02d}'
            row.append(dict(region=code,group=ALPHABET[i]+str(j//3+1),lat=lat,lon=round(lon+j*step,2)))
        for k in range(4):
            triplet=sorted(row[k*3:k*3+3],key=lambda v:hashbytes(('Can colour help?|v1|'+v['region']).encode()))
            for s,r in zip(('test','validation' if (i+k)%2==0 else 'train','train'),triplet):
                r['split']=s
        regions+=row
    return regions
def pairwise(regions):
    calc=pyproj.Geod(ellps='WGS84')
    pairs=[]
    for a,b in itertools.combinations(regions,2):
        km=calc.inv(a['lon'],a['lat'],b['lon'],b['lat'])[2]/1000
        pairs.append((km,a['region'],b['region'],a['split']!=b['split']))
    return pairs
if __name__=='__main__':
    from collections import Counter
    t=targets();print(Counter(r['split'] for r in t),min(pairwise(t)))
    assert len(t)==72 and min(pairwise(t))[0]>=256
    if (D/'design.json').exists():assert json.loads((D/'design.json').read_bytes())==t
    else:save(D/'design.json',t)
