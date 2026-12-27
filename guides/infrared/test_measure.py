"""Synthetic holdout, coding and decision checks without real data."""
import unittest,tempfile,contextlib,json
import numpy as np
import torch
from pathlib import Path
import metrics as mm, evaluate as ev, validate as val, learn, operators as op
from design import hashbytes
class Spectra(unittest.TestCase):
    def test_dark(self):
        value=np.zeros((1,4,2,2))
        value[0,:,:,:]=np.array([.01,.02,.03,.04])[:,None,None]
        mask=np.ones((1,2,2),bool)
        obs=mm.spectral(value,value.copy(),mask)
        self.assertAlmostEqual(obs['angle'],0.,5)
        self.assertAlmostEqual(obs['ndvi_mae'],0.)
        other=2*value
        self.assertAlmostEqual(mm.spectral(value,other,mask)['angle'],0.,5)
    def test_bad(self):
        t=np.ones((1,4,2,2))*.1
        valid=np.ones((1,2,2),bool)
        entry=mm.spectral(t,t*0,valid)
        self.assertEqual(entry['bad_norm'],4);self.assertIsNone(entry['angle'])
        self.assertIsNone(mm.spectral(t,t,~valid)['ndvi_mae'])
        self.assertEqual(mm.spectral(t,t,~valid)['usable'],0)
    def test_dn_boundary(self):
        ref=np.zeros((1,4,160,160))
        ref[0,2]=11*.0001;ref[0,3]=489*.0001
        mask=mm.features(ref,op.degrade(ref))['bright']
        self.assertTrue(mask.all())
        ref[0,3]=488*.0001
        self.assertFalse(mm.features(ref,op.degrade(ref))['bright'].any())
    def test_formula(self):
        y=np.array([.07,.09,.11,.33])[None,:,None,None]
        z=np.array([.07,.09,.11,.11])[None,:,None,None]
        r=mm.spectral(y,z,np.ones((1,1,1),bool))
        self.assertAlmostEqual(r['ndvi_mae'],.5)
        h=y.ravel();p=z.ravel()
        self.assertAlmostEqual(r['angle'],np.rad2deg(np.arccos(h@p/np.linalg.norm(h)/np.linalg.norm(p))))
    def test_per_pixel(self):
        y=np.ones((3,4,160,160))*.25;lo=op.degrade(y)
        b=mm.features(y,lo)
        self.assertEqual(b['bright'].sum(),96**2*3)
        z=y[:,3].copy();z[0]+=1.
        s=mm.score(z,b)
        self.assertAlmostEqual(s['rmse'],1/np.sqrt(3))
        self.assertAlmostEqual(s['bias'],1/3)
        self.assertEqual(s['above'],96**2)
        self.assertEqual(s['pixels'],3*96**2)
        self.assertAlmostEqual(s['consistency'],1/np.sqrt(3))
        self.assertEqual(mm.score(z,mm.features(y,lo,64))['pixels'],3*64**2)
    def test_delta_apertures(self):
        hi=np.zeros((4,160,160));hi[3,0:4,:4]=1.
        for sig in op.BLURS:
            z=op.interpolate(op.degrade(hi[3],sig),sig)
            for name in ('cubic','back1','back2'):self.assertLess(np.max(abs(op.inner(z[name],64))),1e-12)
            for name in ('linear','cubic','replicate'):self.assertLess(np.max(abs(op.inner(z[name],96))),1e-12)
    def test_one_sensor(self):
        rng=np.random.default_rng(876)
        ref=rng.normal(size=(3,4,160,160))
        altered=ref.copy();altered[1]*=4
        for z in [ref,altered]:
            for blur in op.BLURS:np.testing.assert_allclose(op.degrade(z,blur),np.stack([op.degrade(i,blur) for i in z]),rtol=0,atol=1e-14)
        np.testing.assert_array_equal(op.degrade(ref)[0],op.degrade(altered)[0])
class Decision(unittest.TestCase):
    def factory(self):
        d={}
        for spec in ('nominal','box','soft','inner'):
            d[spec]={}
            for i in range(20):
                row={m:{'rmse':v,'edge_rmse':v,'consistency':v,'angle':2*v,'ndvi_mae':3*v} for m,v in (
                    ('multi',.019),('nir',.020),('masked',.02005),('lin1_1',.0202))}
                d[spec]['ABCDEF'[i%6]+str(i)]={'methods':row}
        return d,dict(control='nir',short_control='lin1_1')
    def test_on_off(self):
        d,sel=self.factory()
        r=mm.decide(d,sel)
        self.assertTrue(all(r['gates'].values()))
        self.assertAlmostEqual(r['primary']['difference'],-.001)
        self.assertAlmostEqual(r['primary']['interval'][0],-.001)
        self.assertEqual(r['primary']['wins'],20)
        for row in d['box'].values():row['methods']['multi']['rmse']=.0201
        q=mm.decide(d,sel)
        self.assertFalse(q['gates']['recommend']);self.assertTrue(q['gates']['primary'])
        self.assertFalse(q['gates']['blur'])
    def test_hold_empty(self):
        d,sel=self.factory()
        first=next(iter(d['nominal'].values()))
        first['methods']['nir']['angle']=None
        self.assertFalse(mm.decide(d,sel)['gates']['spectral'])
    def test_mask_hold(self):
        d,sel=self.factory()
        for r in d['nominal'].values():r['methods']['masked']['rmse']=.01899
        s=mm.decide(d,sel)
        self.assertTrue(s['gates']['primary']);self.assertFalse(s['gates']['visible_attribution'])
        self.assertFalse(s['gates']['recommend'])
    def test_effect_size(self):
        for val0 in (.01991,.01985,.0201):
            d,sel=self.factory()
            for r in d['nominal'].values():r['methods']['multi']['rmse']=val0
            self.assertFalse(mm.decide(d,sel)['gates']['primary'])
    def test_ties(self):
        keys=val.BASES+sum(val.BRANCHES.values(),[])+sum(val.LINEAR.values(),[])
        scores={m:1. for m in keys}
        self.assertEqual(val.pick(scores)['control'],'replicate')
        scores['masked_512']=.01;scores['lin4_3']=.1;scores['nir_1024']=.2;scores['back8']=.18
        picked=val.pick(scores)
        self.assertEqual(picked,dict(control='back8',short_control='nir',ridge={'1':'lin1_0','4':'lin4_3'},step={'nir':1024,'multi':512,'masked':512}))
        self.assertAlmostEqual(val.pool_predictions([{'a':9},{'a':16}])['a'],np.sqrt(12.5))
    def test_integrated(self):
        rng=np.random.default_rng(882)
        tiles=rng.uniform(.01,.7,(2,4,160,160))
        lo=op.degrade(tiles);stats=learn.norm_inputs(lo)
        nets={(m,512):[learn.model(m,s) for s in op.SEEDS] for m in op.NETS}
        fits={k:v for m in [False,True] for k,v in op.linear_fit(zip(tiles,lo),m).items() if k.endswith('_0')}
        outer,inside,pred=ev.per_site(tiles,.6,stats,fits,nets,True)
        self.assertEqual(len(pred),21)
        self.assertEqual(outer['fields'],2)
        self.assertEqual(inside['fields'],2)
        self.assertAlmostEqual(outer['methods']['multi']['rmse'],outer['methods']['cubic']['rmse'])
        self.assertAlmostEqual(inside['methods']['multi']['rmse'],op.rmse(op.inner(tiles[:,3],64),op.inner(pred['multi'],64)))
        validation=val.evaluate_site(tiles,stats,fits,nets)
        self.assertAlmostEqual(validation['multi_512'],outer['methods']['multi']['rmse'])
    def test_cubic_no_touched_output(self):
        grid=np.arange(40**2).reshape(40,40)
        x=np.stack([grid,grid**2,grid**3,grid])/1000
        z=op.enlarge(x[-1]);r=op.interpolate(x[-1])
        np.testing.assert_array_equal(z,r['cubic'])
if __name__=='__main__':unittest.main(verbosity=2)
