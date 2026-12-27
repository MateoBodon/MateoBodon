"""Independent, offline check of the selection record, grids, parentage and sample indexing.

Run after selection and before fitting. This job hashes held-out bytes and checks categorical
validity. It computes no signal statistics, likelihood, image previews or model scores.
"""
from pathlib import Path
import itertools, math, json, sys
from collections import Counter
import pyproj,numpy as np
from design import D,h,hashbytes,encoded,save,targets,BANDS,ORDER
from rangeio import request,entries,unpack_deflate,require
from operators import verify_list
def digest(a):
    return hashbytes(np.ascontiguousarray(a).tobytes())
def decode(receipt):
    url=receipt['asset']
    header,r=request(url,(0,16384))
    piece,s=request(url,(receipt['start'],receipt['stop']),receipt['etag'])
    require(receipt['header']==r['sha256'] and receipt['compressed']==s['sha256'],'range changed')
    tags=entries(header)
    require(tags[259] in (8,32946),'expected lossless DEFLATE')
    return unpack_deflate(piece,tags[258],tags.get(317,1),tags[322])
def brute(mask,aa,row,col):
    # Separate scan by centered squared radius. Direct counts, no integral image.
    places=((x,y) for x in range(0,865,16) for y in range(0,865,16))
    visited=sorted(places,key=lambda q:((q[0]+80-512)**2+(q[1]+80-512)**2,q[0],q[1]))
    selected=[]
    for x,y in visited:
        if any(x+160>a and a+160>x and y+160>b and b+160>y for a,b in selected):continue
        masksub=mask[x//2:x//2+80,y//2:y//2+80]
        if np.min(masksub)<4 or np.max(masksub)>6 or np.count_nonzero(masksub==6)>1280:continue
        sub=aa[:,x:x+160,y:y+160]
        if np.min(sub)==0 or np.max(sub)==65535:continue
        selected.append((x,y))
        if len(selected)==4:break
    return [(x+row,y+col) for x,y in selected]
def audit():
    verify_list(D/'design.sha256');verify_list(D/'selection-code.sha256')
    frame=targets()
    assert len(frame)==72 and len(set(q["group"] for q in frame))==24
    index=json.loads((D/'index.json').read_bytes())
    assert index['selection_complete']
    keys={v['region']:v for v in index['regions']}
    assert len(keys)==len(index['regions'])
    seen=set(); positions=[];matches=0;block_reads=0
    manifest={};checks=Counter()
    geod=pyproj.Geod(ellps='WGS84')
    for t in frame:
        name=t['region'];f=D/'selection'/(name+'.json');a=json.loads(f.read_bytes())
        assert index['selection_receipts'][name]==h(f) and a['design']==t
        assert len(a['attempts'])<=8
        entry=a['chosen']
        if entry is None:
            assert name not in keys and name in index['missing'] and not (D/'data'/t['split']/(name+'.npy')).exists()
            continue
        assert {**entry,'region':name,'group':t['group'],'split':t['split']}==keys[name]
        assert a['attempts'][-1]['id']==entry['item']
        assert 0<=entry['cloud_pct']<=20 and '2020-06-01'<=entry['timestamp'][:10]<='2020-09-15'
        assert float(entry['processing'])<4 and entry['band_order']==list(BANDS)
        for k in ('item','product','tile','datatake','granule','chip'):
            v=(k,entry[k]);assert v not in seen;seen.add(v)
        assert 1<=len(entry['windows'])<=4
        f=D/'data'/t['split']/(name+'.npy');manifest[str(f.relative_to(D))]=h(f)
        raw=np.load(f,allow_pickle=False)
        assert raw.shape==(len(entry['windows']),4,160,160) and raw.dtype==np.uint16 and digest(raw)==entry['chip']
        tr=pyproj.Transformer.from_crs(4326,entry['epsg'],always_xy=True)
        x,y=tr.transform(t['lon'],t['lat'])
        br,bc=entry['block_row'],entry['block_col']
        east,north=entry['properties']['nir']['proj:transform'][2::3]
        assert br%1024==bc%1024==0 and br+1024<=10980 and bc+1024<=10980
        assert bc<=(x-east)/10<bc+1024 and br<=(north-y)/10<br+1024
        stack=[]
        for key,band in ORDER.items():
            rec=entry['assets'][key];assert rec['asset'].endswith('/'+entry['item']+'/'+band+'.tif')
            meta=entry['properties'][key]
            assert rec['asset']==meta['href']
            res=20 if key=='scl' else 10
            assert meta['proj:transform']==[res,0,east,0,-res,north]
            assert meta['proj:shape']==[109800//res]*2
            obj=meta['raster:bands'][0]
            assert obj['nodata']==0 and obj['spatial_resolution']==res
            if key!='scl':assert obj['scale']==.0001 and obj['offset']==0
            arr=decode(rec); block_reads+=1
            if key=='scl':
                i,j=(br//2)%len(arr),(bc//2)%len(arr);mask=arr[i:i+512,j:j+512]
                assert digest(mask)==rec['decoded']
            else:
                assert arr.shape==(1024,1024) and digest(arr)==rec['decoded']
                stack.append(arr)
        cube=np.stack(stack)
        order=brute(mask,cube,br,bc)
        assert order==[(v['row'],v['col']) for v in entry['windows']],name
        for k,win in enumerate(entry['windows']):
            i,j=win['row']-br,win['col']-bc
            assert 0<=i<=864 and 0<=j<=864 and i%16==j%16==0
            chip=cube[:,i:i+160,j:j+160]
            assert np.array_equal(chip,raw[k]) and digest(chip)==win['chip']
            assert ('field',win['chip']) not in seen
            seen.add(('field',win['chip']))
            m=mask[i//2:i//2+80,j//2:j//2+80]
            assert digest(m)==win['mask'] and m.size==6400 and np.count_nonzero((m==4)|(m==5))>=5120
            assert dict(sorted((str(a),int((m==a).sum())) for a in [4,5,6]))==win['scl_counts']
            e0,n0=east+10*(bc+j),north-10*(br+i)
            assert win['transform']==[10,0,e0,0,-10,n0]
            ex,ny=tr.transform(win['lon'],win['lat'])
            assert abs(ex-(e0+800))<.001 and abs(ny-(n0-800))<.001
            for (lon,lat),(dx,dy) in zip(win['corners'],[(0,0),(1600,0),(1600,-1600),(0,-1600)],strict=True):
                ex,ny=tr.transform(lon,lat)
                assert abs(ex-e0-dx)<.001 and abs(ny-n0-dy)<.001
            positions.append((name,t['split'],win['lon'],win['lat']))
            checks[t['split']]+=1;matches+=1
    assert matches==index['window_count']
    dist=[(geod.inv(x,y,X,Y)[2]/1000,sa!=sb) for (a,sa,x,y),(b,sb,X,Y) in itertools.combinations(positions,2) if a!=b]
    assert min(d for d,s in dist)>180 and abs(min(d for d,s in dist)-index['min_km'])<1e-8
    assert abs(min(d for d,s in dist if s)-index['min_between_km'])<1e-8
    assert Counter(r['split'] for r in keys.values())==index['split_counts']
    for subset,k in {'train':28,'validation':8,'test':19}.items():assert index['split_counts'][subset]>=k
    assert set(str(f.relative_to(D)) for f in (D/'data').rglob('*.npy'))==set(manifest)
    receipt=dict(index_sha256=h(D/'index.json'),split_regions=index['split_counts'],verified_fields=matches,field_counts=checks,blocks=block_reads,
                 cross_region_fields=len(dist),cross_split_fields=sum(1 for _,s in dist if s),min_km=index['min_km'],min_between_km=index['min_between_km'],
                 mask_admissibility='every window. direct scan order agrees',hashes=manifest)
    dest=D/'analysis/data-audit.json'
    if dest.exists():assert dest.read_bytes()==encoded(receipt)
    else:save(dest,receipt)
    print({k:v for k,v in receipt.items() if k!='hashes'})
if __name__=='__main__':audit()
