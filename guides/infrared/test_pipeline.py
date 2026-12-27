"""All fixtures in this module are artificial. No catalog, production asset or observed chip is read."""
import io, tempfile, unittest, struct, zlib
from pathlib import Path
import numpy as np
import torch
from scipy import ndimage
import design,rangeio,acquire,operators as op,learn as fit
def gaussian_std(x,sig,radius):
    weights=np.exp(-np.arange(-radius,radius+1)**2/(2*sig**2));weights/=sum(weights)
    padded=np.pad(x,radius,mode='symmetric')
    n,m=x.shape
    out=np.empty_like(x)
    for i in range(n):
        for j in range(m):out[i,j]=weights@padded[i:i+2*radius+1,j:j+2*radius+1]@weights
    return out
def naive_bicubic(x):
    def indexes(q,n):
        f=(q+.5)*.25-.5
        j=int(np.floor(f));t=f-j
        weights=[-.5*t+t*t-.5*t**3,1-2.5*t*t+1.5*t**3,
                 .5*t+2*t*t-1.5*t**3,-.5*t*t+.5*t**3]
        ind=[i if 0<=i<n else (-1-i if i<0 else n*2-1-i) for i in range(j-1,j+3)]
        return ind,np.array(weights)
    m,n=x.shape
    y=np.empty((m*4,n*4))
    for i in range(m*4):
        a,w=indexes(i,m)
        for j in range(n*4):
            b,v=indexes(j,n)
            y[i,j]=w@x[a][:,b]@v
    return y
class Design(unittest.TestCase):
    def test_splits(self):
        a=design.targets();self.assertEqual([sum(t['split']==q for t in a) for q in ('train','validation','test')],[36,12,24])
        self.assertGreaterEqual(min(design.pairwise(a))[0],256)
        for g in {r['group'] for r in a}:self.assertEqual(sum(r['group']==g and r['split']=='test' for r in a),1)
    def test_masks(self):
        m=np.full((256,256),5);self.assertTrue(acquire.all_clear(m));m[0,0]=7;self.assertFalse(acquire.all_clear(m))
        m[:64]=6;self.assertFalse(acquire.all_clear(m));m[:32]=4;self.assertTrue(acquire.all_clear(m))
    def test_predictor(self):
        for depth,kind in ((8,'u1'),(16,'<u2')):
            v=np.random.default_rng(depth).integers(0,2**depth,size=(16,16),dtype=kind)
            enc=v.copy();enc[:,1:]-=v[:,:-1]
            for pred,data in [(2,enc),(1,v)]:
                blob=zlib.compress(data.tobytes())
                np.testing.assert_array_equal(rangeio.unpack_deflate(blob,depth,pred,16),v)
                with self.assertRaises(ValueError):rangeio.unpack_deflate(blob,depth,pred,15)
    def test_hold(self):
        with self.assertRaisesRegex(ValueError,'sealed test'):op.load({'split':'test'})
    def test_wrong_hostname(self):
        with self.assertRaisesRegex(ValueError,'asset domain'):rangeio.request('https://example.org/tif',(0,20))
class Operators(unittest.TestCase):
    def setUp(self):self.rng=np.random.default_rng(802)
    def test_forward(self):
        f=self.rng.random((16,24))
        for s in op.BLURS:
            z=gaussian_std(f,s,3 if s==op.PRIMARY else 5) if s else f
            ref=np.array([[z[y:y+4,x:x+4].mean() for x in range(0,24,4)] for y in range(0,16,4)])
            np.testing.assert_allclose(op.degrade(f,s),ref,atol=1e-14,rtol=0)
    def test_linear(self):
        value=self.rng.random((5,7))
        ref=ndimage.zoom(value,4,order=1,grid_mode=True,mode='reflect')
        np.testing.assert_allclose(op.enlarge(value,'linear'),ref,rtol=0,atol=1e-14)
        np.testing.assert_allclose(op.enlarge(value,'cubic'),naive_bicubic(value),rtol=0,atol=1e-14)
        for k in ('linear','cubic','replicate'):np.testing.assert_allclose(op.enlarge(np.ones((7,8)),k),1.,atol=1e-14)
    def test_backprojection(self):
        q=self.rng.random((12,17))
        for sig in op.BLURS:
            out=op.interpolate(q,sig)
            v=[op.rmse(op.degrade(out[k],sig),q) for k in ['cubic','back1','back2','back4','back8']]
            self.assertTrue(all(b<a for a,b in zip(v,v[1:])))
    def test_geometry(self):
        x=self.rng.random((4,40,64));l=op.degrade(x)
        np.testing.assert_array_equal(op.image(op.subcells(x)),x)
        for j in range(8):
            np.testing.assert_allclose(op.degrade(op.d4(x,j)),op.d4(l,j),atol=1e-14,rtol=0)
            np.testing.assert_allclose(op.d4(op.enlarge(l),j),op.enlarge(op.d4(l,j)),atol=1e-14,rtol=0)
    def test_filter(self):
        x=self.rng.random((4,24,26));fake=np.repeat(np.repeat(x,4,-1),4,-2)
        for m in (False,True):
            q=op.linear_fit([(fake,x)],m)
            for y in op.linear_all(x,q).values():np.testing.assert_allclose(y,fake[3],atol=1e-12,rtol=0)
    def test_ridge_reference(self):
        source=self.rng.random((4,116,124));coarse=op.degrade(source)
        X=op.patches(coarse,False)[8:-8,8:-8].reshape(-1,25)
        Y=(op.subcells(source[3])-coarse[3,:,:,None])[8:-8,8:-8].reshape(-1,16)/.05
        U,s,Vt=np.linalg.svd(X,full_matrices=False)
        for k,(name,c) in enumerate(op.linear_fit([(source,coarse)],False).items()):
            ref=(Vt.T*(s/(s**2+len(X)*op.LAMBDAS[k])))@(U.T@Y)
            np.testing.assert_allclose(c,ref,atol=5e-9,rtol=1e-8)
class Learned(unittest.TestCase):
    def setUp(self):
        r=np.random.default_rng(1743)
        self.x=r.random((2,4,32,29)).astype('f')
        self.y=r.normal(size=(2,128,116)).astype('f')
        self.stats=fit.norm_inputs(self.x)
    def test_draw(self):
        z=fit.schedule(101,2,32,29,steps=4)
        self.assertTrue((z[:,:,0]<2).all() and (z[:,:,1]<=8).all() and (z[:,:,2]<=5).all())
        for t in range(8):
            marker=np.broadcast_to(self.x[:,0,None],self.x.shape).copy()
            target=np.repeat(np.repeat(marker[:,0],4,-1),4,-2)
            x,y=fit.batch(marker,target,[(0,2,1,t)])
            np.testing.assert_allclose(y[0,0,::4,::4],x[0,0],rtol=0,atol=0)
        self.assertEqual(fit.net_hash(fit.model('multi',101)),fit.net_hash(fit.model('masked',101)))
    def test_models(self):
        for m in op.NETS:
            model=fit.model(m,101)
            self.assertEqual(fit.parameters(model),15166 if m=='nir' else 14776)
            rec=fit.forward(model,self.x[0],self.stats,m)
            self.assertEqual(rec.shape,(128,116))
            np.testing.assert_allclose(rec,op.enlarge(self.x[0,3]),atol=1e-12,rtol=0)
            opt=torch.optim.Adam(model.parameters(),lr=.001)
            a=fit.transform(fit.standard(self.x,self.stats),m)
            first=fit.schedule(101,2,32,29,steps=3)
            history=[]
            for j in range(3):
                bx,by=fit.batch(a,self.y,first[j])
                history.append(fit.step(model,opt,bx,by,.001))
            self.assertTrue(np.isfinite(history).all())
            if m=='masked':
                self.assertEqual(model[0].weight.grad[:,:3].abs().sum().item(),0.)
                self.assertGreater(model[0].weight.grad[:,3].abs().sum().item(),0.)
                self.assertTrue(torch.equal(model[0].weight[:,:3],fit.model(m,101)[0].weight[:,:3]))
            altered=self.x[0].copy();altered[:3]+=.1
            diff=fit.forward(model,altered,self.stats,m)-fit.forward(model,self.x[0],self.stats,m)
            self.assertEqual(bool((diff!=0).any()),m=='multi')
            with tempfile.TemporaryDirectory() as d:
                path=Path(d)/'tiny.npz';fit.output(path,model);chk=fit.restore(path,m,101)
                self.assertEqual(fit.net_hash(model),fit.net_hash(chk))
                self.assertTrue(torch.equal(model(bx),chk(bx)))
class Field(unittest.TestCase):
    def test_strides(self):
        q=np.random.default_rng(731).choice([2,4,5,6],(512,512),p=[.0002,.38,.49,.1298])
        expected=[(2*i,2*j) for i in range(0,433,8) for j in range(0,433,8) if acquire.all_clear(q[i:i+80,j:j+80])]
        expected.sort(key=lambda p:((p[0]-432)**2+(p[1]-432)**2,p))
        self.assertTrue(expected)
        self.assertEqual(acquire.window_sites(q),expected)
        self.assertFalse(acquire.intersects(160,0,[dict(row=0,col=0)]))
        self.assertTrue(acquire.intersects(159,159,[dict(row=0,col=0)]))
    def test_region_weighting(self):
        v=np.random.default_rng(173).normal(size=(2,4,160,160))
        lo=op.degrade(v)
        dup=lo[[0,0,0,1]]
        np.testing.assert_allclose(fit.norm_inputs(dup,[1/3]*3+[1]),fit.norm_inputs(lo),atol=1e-14)
        for m in (False,True):
            ref=op.linear_fit(zip(v,lo),m)
            new=op.linear_fit([(v[0],lo[0],1/3)]*3+[(v[1],lo[1],1)],m)
            for k,z in new.items():np.testing.assert_allclose(z,ref[k],rtol=1e-6,atol=1e-9)
    def test_grouped(self):
        a=fit.grouped_draws(101,[1,4])
        np.testing.assert_array_equal(a,fit.grouped_draws(101,[1,4]))
        self.assertEqual(a.shape,(1536,6,4))
        self.assertTrue(((a>=0)&(a<[5,17,17,8])).all())
        counts=np.bincount(a[:,:,0].ravel(),minlength=5)/a[:,:,0].size
        np.testing.assert_allclose(counts,[.5,.125,.125,.125,.125],atol=.016)
        self.assertEqual(len(set(a[:,:,3].ravel())),8)
if __name__=='__main__':unittest.main(verbosity=2)
