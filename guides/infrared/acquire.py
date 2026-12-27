"""Select and audit one region at a time. Screen by acquisition and categorical masks, without an outcome measure."""
from collections import Counter
from pathlib import Path
import json,os,sys,math,datetime,argparse,itertools
from urllib.parse import urlencode
import numpy as np
import pyproj
from design import D,SEARCH,COLLECTION,START,END,BANDS,ORDER,OFFSETS,targets,save,encoded,h,hashbytes,pairwise
from rangeio import region,request,require
DATA=D/'data'
SOURCES=D/'selection'
def search(rec):
    x,y=rec['lon'],rec['lat']
    bbox=','.join(f'{v:.4f}' for v in [x-.001,y-.001,x+.001,y+.001])
    params=dict(collections=COLLECTION, bbox=bbox, datetime=START+'/'+END, limit='200',
                query='{"eo:cloud_cover":{"lte":20}}')
    data,receipt=request(SEARCH+'?'+urlencode(params))
    obj=json.loads(data)
    # Earth Search can supply a "next" cursor even when every matched item is in hand.
    total=obj['numberMatched']
    records=list(obj['features'])
    pages=[]
    while len(records)<total:
        urls=[p['href'] for p in obj['links'] if p['rel']=='next']
        require(len(pages)<6 and len(urls)==1,'partial catalog')
        data,next_receipt=request(urls[0]);pages.append(next_receipt)
        obj=json.loads(data)
        require(len(obj['features'])>0,'empty catalog page')
        records+=obj['features']
    require(len(records)==len(set(f['id'] for f in records))==total,'partial or duplicate catalog')
    require(all(f['collection']==COLLECTION for f in records),'unexpected collection')
    return records,dict(**receipt,remaining_pages=pages)
def eligible(f):
    p=f['properties']
    if not (0<=p['eo:cloud_cover']<=20 and '2020-06-01'<=p['datetime'][:10]<='2020-09-15'):return False
    if p.get('earthsearch:boa_offset_applied') is not False or not p.get('s2:processing_baseline'):return False
    if not 0<float(p['s2:processing_baseline'])<4:return False
    if not all(p.get(k) for k in ['s2:datatake_id','s2:product_uri','s2:granule_id','grid:code','proj:epsg']):return False
    if not 32601<=p['proj:epsg']<=32660:return False
    if not (p['grid:code'].startswith('MGRS-') and f['id'].split('_')[1]==p['grid:code'][5:]):return False
    if not all(k in f['assets'] for k in ORDER):return False
    for name,filename in ORDER.items():
        a=f['assets'][name]; res=20 if name=='scl' else 10
        if not a['href'].endswith('/'+f['id']+'/'+filename+'.tif'):return False
        if a.get('proj:shape')!=[109800//res]*2 or 'proj:transform' not in a:return False
        t=a['proj:transform'];base=f['assets']['nir']['proj:transform']
        if t!=[res,0,base[2],0,-res,base[5]]:return False
        if len(a.get('raster:bands',[]))!=1:return False
        r=a['raster:bands'][0]
        if r.get('nodata')!=0 or r.get('spatial_resolution')!=res:return False
        if name=='scl':
            if r.get('data_type')!='uint8':return False
        else:
            if r.get('scale')!=0.0001 or r.get('offset')!=0 or r.get('data_type')!='uint16':return False
            if a.get('eo:bands',[{}])[0].get('common_name')!=name:return False
    return True
def catalog(rec):
    features,log=search(rec)
    valid=sorted((f for f in features if eligible(f)),key=lambda f:(f['properties']['eo:cloud_cover'],f['id']))
    return valid,dict(search=log,matched=len(features),eligible=len(valid))
def location(rec,f):
    p=f['properties'];epsg=p['proj:epsg']
    tr=pyproj.Transformer.from_crs(4326,epsg,always_xy=True)
    x,y=tr.transform(rec['lon'],rec['lat'])
    a=f['assets']['nir']
    t=a['proj:transform']
    row=math.floor((y-t[5])/t[4]/1024)*1024
    col=math.floor((x-t[2])/t[0]/1024)*1024
    if not (0<=row<=10980-1024 and 0<=col<=10980-1024):return None
    return epsg,t,row,col
def identifiers(f):
    p=f['properties']
    return dict(tile=p['grid:code'],product=p['s2:product_uri'],datatake=p['s2:datatake_id'],granule=p['s2:granule_id'],item=f['id'])
def all_clear(mask):
    return bool(np.isin(mask,[4,5,6]).all() and np.mean(mask!=6)>=.8)
def window_sites(mask):
    """Positions sorted by squared distance from block center, then row and column."""
    def sums(a):
        integral=np.pad(a.cumsum(axis=0,dtype=np.int64).cumsum(axis=1),((1,0),(1,0)))
        return (integral[80:,80:]+integral[:-80,:-80]-integral[80:,:-80]-integral[:-80,80:])[::8,::8]
    valid=(sums(np.isin(mask,[4,5,6]))==6400)&(sums(np.isin(mask,[4,5]))>=5120)
    return sorted(((int(i)*16,int(j)*16) for i,j in zip(*np.nonzero(valid))),
                  key=lambda z:((z[0]-432)**2+(z[1]-432)**2,z))
def intersects(i,j,tiles):
    return any(abs(v['row']-i)<160 and abs(v['col']-j)<160 for v in tiles)
def distances(picked):
    calc=pyproj.Geod(ellps='WGS84')
    for a,b in itertools.combinations(picked,2):
        m=min(calc.inv(x['lon'],x['lat'],y['lon'],y['lat'])[2] for x in a['windows'] for y in b['windows'])
        yield (m/1000,a['region'],b['region'],a['split']!=b['split'])
def get_tile(rec,f,meta,used):
    attempt=dict(id=f['id'])
    meta['attempts'].append(attempt)
    ids=identifiers(f)
    if any((k,v) in used for k,v in ids.items()):
        attempt['result']='repeated parent';return None
    loc=location(rec,f)
    if loc is None:
        attempt['result']='partial or outside block';return None
    epsg,t,row,col=loc
    quality,scl=region(f['assets']['scl'],epsg,row//2,col//2,512,raster_check=True)
    attempt['scl']=scl
    choices=window_sites(quality)
    if not choices:
        attempt['result']='classification mask';return None
    bands=[];receipts={'scl':scl}
    for name in BANDS:
        band,receipt=region(f['assets'][name],epsg,row,col,1024,raster_check=True)
        receipts[name]=receipt
        bands.append(band)
    cube=np.stack(bands)
    tiles=[];arrays=[]
    for di,dj in choices:
        i,j=row+di,col+dj
        if intersects(i,j,tiles):continue
        chip=np.ascontiguousarray(cube[:,di:di+160,dj:dj+160])
        if not np.all((chip>0)&(chip<65535)):continue
        checksum=hashbytes(chip.tobytes())
        if ('field',checksum) in used or any(checksum==v['chip'] for v in tiles):continue
        left=t[2]+10*j;top=t[5]-10*i
        back=pyproj.Transformer.from_crs(epsg,4326,always_xy=True)
        lon,lat=back.transform(left+800,top-800)
        outline=[back.transform(left+dc,top+dr) for dc,dr in [(0,0),(1600,0),(1600,-1600),(0,-1600)]]
        mask=quality[di//2:di//2+80,dj//2:dj//2+80]
        require(all_clear(mask),'integral mask mismatch')
        tiles.append(dict(chip=checksum,mask=hashbytes(mask.tobytes()),transform=[10,0,left,0,-10,top],
                      row=i,col=j,lon=lon,lat=lat,corners=outline,valid_cells=int(mask.size),scl_counts={str(k):int((mask==k).sum()) for k in (4,5,6)}))
        arrays.append(chip)
        if len(tiles)==4:break
    if not tiles:
        attempt['result']='invalid DN or duplicate chip'
        return None
    batch=np.stack(arrays)
    attempt['result']='accepted'
    asset={k:{v:f['assets'][k][v] for v in ['href','proj:shape','proj:transform','raster:bands']} for k in ORDER}
    accepted=dict(**ids,chip=hashbytes(batch.tobytes()),windows=tiles,assets=receipts,properties=asset,epsg=epsg,
                  block_row=row,block_col=col,band_order=BANDS,timestamp=f['properties']['datetime'],
                  processing=f['properties']['s2:processing_baseline'],cloud_pct=f['properties']['eo:cloud_cover'],platform=f['properties']['platform'])
    out=DATA/rec['split'];out.mkdir(parents=True,exist_ok=True)
    tmp=out/(rec['region']+'.writing')
    with tmp.open('wb') as file:np.save(file,batch,allow_pickle=False)
    tmp.replace(out/(rec['region']+'.npy'))
    return accepted
def existing(r,force=False):
    k=SOURCES/(r['region']+'.json')
    if not k.exists() or force:return None
    entry=json.loads(k.read_text())
    require(entry['design']==r,'selection design changed')
    if entry['chosen']:
        arr=np.load(DATA/r['split']/(r['region']+'.npy'),allow_pickle=False)
        require(arr.dtype==np.uint16 and arr.shape==(len(entry["chosen"]["windows"]),4,160,160) and entry['chosen']['chip']==hashbytes(arr.tobytes()),'cached window mismatch')
    return entry
def select(n,force=False):
    require(json.loads((D/'design.json').read_text())==targets(),'unfrozen region list')
    used=set();all_rows=[]
    for r in targets()[:n]:
        entry=existing(r,force)
        if entry is None:
            candidates,stats=catalog(r)
            candidates=[f for f in candidates if not any((k,v) in used for k,v in identifiers(f).items()) and location(r,f) is not None]
            entry=dict(design=r,catalog=stats,attempts=[],chosen=None)
            for f in candidates[:8]:
                choice=get_tile(r,f,entry,used)
                if choice:
                    entry['chosen']=choice;break
            target=SOURCES/(r['region']+'.json')
            if target.exists():require(json.loads(target.read_text())==json.loads(encoded(entry)),'selection changed')
            else:save(target,entry)
        selected=entry['chosen']
        if selected:
            for t in selected['windows']:
                require(('field',t['chip']) not in used,'duplicate field')
                used.add(('field',t['chip']))
            for key in ('tile','product','granule','item','datatake','chip'):
                require((key,selected[key]) not in used,'duplicate '+key)
                used.add((key,selected[key]))
        print(r['region'],r['split'],entry['catalog']['eligible'],'eligible,',len(entry['attempts']),'tried,','selected' if selected else 'no qualifying window',flush=True)
        all_rows.append(entry)
    if n==len(targets()):
        picked=[dict(**r['chosen'],region=r['design']['region'],split=r['design']['split'],group=r['design']['group']) for r in all_rows if r['chosen']]
        checks=list(distances(picked))
        counts=Counter(r['split'] for r in picked)
        enough=len(picked)>1 and min(checks)[0]>=180 and counts['train']>=28 and counts['validation']>=8 and counts['test']>=19
        index=dict(split_counts=counts,selection_complete=bool(enough),min_km=min(checks)[0] if checks else None,
                   min_between_km=min((km for km,a,b,cross in checks if cross),default=None),pair_count=len(checks),regions=picked,window_count=sum(len(r['windows']) for r in picked),
                   missing=[r['design']['region'] for r in all_rows if not r['chosen']],
                   attribution='Contains modified Copernicus Sentinel data 2020',selection_receipts={p.stem:h(p) for p in sorted(SOURCES.glob('*.json'))})
        dest=D/'index.json'
        if dest.exists():require(dest.read_bytes()==encoded(index),'change to existing index')
        else:save(dest,index)
        print(counts,'pair checks',len(checks),'min km',index['min_km'],'held out',index['min_between_km'])
        require(enough,'insufficient independent coverage')
if __name__=='__main__':
    argp=argparse.ArgumentParser()
    argp.add_argument('--through',type=int,choices=range(1,73),default=72)
    argp.add_argument('--check-cache',action='store_true')
    args=argp.parse_args()
    select(args.through,args.check_cache)
