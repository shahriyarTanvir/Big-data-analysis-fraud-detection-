import unittest
import pandas as pd
from prepare import engineer,FEATURES
class TemporalTest(unittest.TestCase):
    def test_strict_prior_and_future_invariance(self):
        t=pd.to_datetime(['2020-01-01 10:00:00','2020-01-01 10:05:00','2020-01-01 10:05:00','2020-01-01 10:06:00'])
        d=pd.DataFrame({'timestamp':t,'trans_num':['a','b','c','d'],'card_id':['x']*4,'merchant':['m']*4,'category':['c']*4,'amt':[10.,20.,1000.,500.],'lat':[0.]*4,'long':[0.]*4,'merch_lat':[0.]*4,'merch_long':[0.]*4})
        o=engineer(d); self.assertEqual(o.count_5min.tolist(),[0,1,1,2]);self.assertEqual(o.previous_merchant_count.tolist(),[0,1,1,3]);self.assertAlmostEqual(o.amount_ratio_30d.iloc[1],2.);self.assertAlmostEqual(o.amount_ratio_30d.iloc[2],100.)
        d.loc[3,'amt']=999999; revised=engineer(d);pd.testing.assert_frame_equal(o.loc[:2,FEATURES],revised.loc[:2,FEATURES]); self.assertEqual(o.has_history.iloc[0],0)
if __name__=='__main__':unittest.main()
