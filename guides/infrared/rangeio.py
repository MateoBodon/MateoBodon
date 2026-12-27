"""Bounded reads of preselected public single-band GeoTIFF tiles. No credentials or remote compute."""
from __future__ import annotations
import os, ssl, tempfile, time, urllib.request, urllib.parse, urllib.error, struct, re, json, zlib, gzip
from pathlib import Path
import numpy as np
from design import D, SEARCH, hashbytes, save, h
CACHE=D/'cache'
BUCKET='sentinel-cogs.s3.us-west-2.amazonaws.com'
def require(value,reason):
    if not value: raise ValueError(reason)
def request(url,region=None,tag=None):
    p=urllib.parse.urlsplit(url)
    if region is None:
        require(url.startswith(SEARCH+'?') and p.hostname=='earth-search.aws.element84.com','catalog domain')
    else:
        require(p.scheme=='https' and p.netloc==BUCKET and re.fullmatch(r'/sentinel-s2-l2a-cogs/[A-Za-z0-9_/.-]+\.tif',p.path)
                and not p.query and '..' not in p.path,'asset domain')
    key=hashbytes((url+'|'+str(region)).encode())
    path=CACHE/key[:2]/key
    meta=path.with_suffix('.json')
    if meta.exists() and path.exists():
        audit=json.loads(meta.read_text()); data=path.read_bytes()
        require(audit['sha256']==hashbytes(data) and audit['url']==url,'cache mismatch')
        require(not tag or audit.get('etag')==tag,'asset changed')
        return data,audit
    require(os.environ.get('OPEN_COG_ACCESS')=='1','uncached request requires explicit OPEN_COG_ACCESS=1')
    headers={'User-Agent':'PortfolioMultispectral/1.0 (public imagery range study)'}
    if region:
        start,stop=region
        require(0<=start<stop and stop-start<=4_200_000,'range length')
        headers.update({'Range':f'bytes={start}-{stop-1}','Accept-Encoding':'identity'})
        if tag: headers['If-Match']=tag
    else:headers['Accept-Encoding']='gzip'
    for attempt in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url,headers=headers),timeout=33) as r:
                require(r.url==url and r.status==(206 if region else 200),'unexpected endpoint or range unsupported')
                if region:
                    cr=r.headers.get('Content-Range','')
                    require(re.fullmatch(fr'bytes {start}-{stop-1}/[0-9]+',cr),'range mismatch')
                    full=int(cr.split('/')[-1])
                    require(full>=stop and full<2**32,'asset size')
                    data=r.read(stop-start+1)
                    require(len(data)==stop-start,'short tile')
                    mark=r.headers.get('ETag')
                    require(mark and (tag is None or tag==mark),'changed ETag')
                else:
                    cr=full=mark=None
                    data=r.read(7_000_001)
                    require(len(data)<=7_000_000,'catalog size')
                    if r.headers.get('Content-Encoding')=='gzip':data=gzip.decompress(data)
                    require(len(data)<=12_000_000,'catalog size')
                audit=dict(url=url,range=cr,total=full,etag=mark,sha256=hashbytes(data))
                path.parent.mkdir(parents=True,exist_ok=True)
                tmp=path.with_suffix('.tmp');tmp.write_bytes(data);tmp.replace(path)
                save(meta,audit)
                return data,audit
        except (urllib.error.HTTPError,urllib.error.URLError,TimeoutError,ConnectionResetError) as err:
            if isinstance(err,urllib.error.HTTPError) and err.code not in (408,429,500,502,503,504):raise
            if attempt==3:raise
            pause=2**(attempt+1)
            if isinstance(err,urllib.error.HTTPError):
                after=err.headers.get('Retry-After','')
                if after and not after.isdigit():raise
                if after:pause=max(pause,int(after))
            time.sleep(pause)
    raise RuntimeError('request failed')
def entries(header):
    require(header[:4]==b'II*\0','expected little-endian classic TIFF')
    pos=struct.unpack_from('<I',header,4)[0]
    n=struct.unpack_from('<H',header,pos)[0]
    require(10<=n<=96,'tag count')
    tags={}
    for i in range(n):
        off=pos+2+i*12
        tag,typ,count,val=struct.unpack_from('<HHII',header,off)
        if tag not in (256,257,258,259,262,277,284,317,322,323,324,325,339,33550,33922,34735,42113):continue
        fmt={1:'B',2:'c',3:'H',4:'I',12:'d'}[typ]
        size=struct.calcsize('<'+fmt)*count
        require(0<count<=4096 and not tag in tags,'tag size or duplication')
        vals=struct.unpack_from('<'+str(count)+fmt,header,val if size>4 else off+8)
        tags[tag]=vals if count>1 else vals[0]
    return tags
def unpack_deflate(buf,bits,predictor,size):
    require(bits in (8,16) and predictor in (1,2),'sample definition')
    limit=size*size*bits//8
    stream=zlib.decompressobj()
    raw=stream.decompress(buf,limit+1)
    require(len(raw)==limit and stream.eof and not stream.unused_data,'malformed Deflate tile')
    dtype=np.dtype('<u2' if bits==16 else 'u1')
    values=np.frombuffer(raw,dtype=dtype).reshape(size,size)
    if predictor==2:values=np.cumsum(values,axis=1,dtype=dtype)
    return values
def region(asset,epsg,row,col,length,raster_check=False):
    """Read one window wholly inside one tile, with a second GDAL decode when requested."""
    url=asset['href']; header,receipt=request(url,(0,16384))
    tags=entries(header)
    size=tags[322]
    bits=tags[258]
    xres,_,x0,_,yres,y0=asset['proj:transform']
    require([tags[257],tags[256]]==asset['proj:shape'],'TIFF and STAC shape')
    require((xres,-yres)==tags[33550][:2] and (x0,y0)==tags[33922][3:5] and tags[33922][:3]==(0,0,0),'TIFF and STAC registration')
    keys=tags[34735]
    geokeys=dict((k,v) for k,t,c,v in zip(keys[4::4],keys[5::4],keys[6::4],keys[7::4]) if t==0 and c==1)
    require(geokeys.get(3072)==epsg and geokeys.get(1025)==1,'unexpected CRS or pixel registration')
    require(tags.get(277,1)==1 and tags[262]==1 and tags.get(339,1)==1 and size==tags[323] and size in (512,1024),'single band layout')
    require(bits==(8 if xres==20 else 16),'unexpected sample depth')
    require(0<=row<=tags[257]-length and 0<=col<=tags[256]-length,'window bounds')
    rr,cc=row%size,col%size
    require(rr+length<=size and cc+length<=size,'window crosses tile')
    i=(row//size)*((tags[256]+size-1)//size)+col//size
    start=tags[324][i];stop=start+tags[325][i]
    require(start>=len(header) and start<stop<=receipt['total'],'invalid or missing tile offset')
    piece,chunk=request(url,(start,stop),receipt['etag'])
    require(chunk['total']==receipt['total'],'size changed')
    result=None
    if tags[259] in (8,32946):
        native=unpack_deflate(piece,bits,tags.get(317,1),size)
        result=np.ascontiguousarray(native[rr:rr+length,cc:cc+length])
    if raster_check or result is None:
        import rasterio
        from rasterio.windows import Window
        # A sparse temporary file keeps the original IFD and this tile at their original offsets.
        with tempfile.TemporaryDirectory() as folder:
            p=Path(folder)/'chip.tif'
            with p.open('wb') as wr:
                wr.write(header);wr.seek(start);wr.write(piece);wr.truncate(receipt['total'])
            with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR',GDAL_NUM_THREADS='1',GDAL_PAM_ENABLED='NO'):
                with rasterio.open(p) as src:
                    require(src.crs.to_epsg()==epsg and tuple(src.transform)[:6]==tuple(asset['proj:transform']),'GDAL grid')
                    require(src.count==1 and src.nodata==0,'GDAL band metadata')
                    read=src.read(1,window=Window(col,row,length,length))
            require(result is None or np.array_equal(read,result),'independent TIFF decode')
            result=read
    return result,dict(asset=url,etag=receipt['etag'],header=receipt['sha256'],compressed=chunk['sha256'],
                       size=receipt['total'],start=start,stop=stop,decoded=hashbytes(result.tobytes()))
