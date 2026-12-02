import unittest
from run import bootstrap,price,risk,shift,interpolate,TENORS
class RatesTest(unittest.TestCase):
    def test_par_bootstrap(self):
        par=[.04+i*.001 for i in range(len(TENORS))];d=bootstrap(par)
        for k in range(1,61):
            t=k/2;c=interpolate(TENORS,par,t)
            self.assertAlmostEqual(price(('par',t,c,100),d),100,places=10)
    def test_DV01_and_PnL(self):
        i,n,s,pv,dv,k=risk([.04]*9)
        self.assertGreater(dv,0);self.assertAlmostEqual(dv,k,places=2)
        self.assertLess(s[0]['fully_repriced_pnl_usd'],0);self.assertGreater(s[1]['fully_repriced_pnl_usd'],0)
    def test_bp_units(self):
        self.assertAlmostEqual(shift([.04],[100])[0],.05)
    def test_bad_date_grid(self):
        with self.assertRaises(ValueError):price(('bad',1.2,.03,100),bootstrap([.04]*9))
