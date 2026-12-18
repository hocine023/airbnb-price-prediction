import unittest
import pandas as pd
from src.collecte import DATA
from src.apprentissage import partition, APP, ML, HGB, V1, retenir
from sklearn.model_selection import GroupKFold


class Modelisation(unittest.TestCase):
    def test_separation(self):
        exemple = pd.DataFrame({'groupe':[1,1,2,3,4,5,6,6,7,8,9,10]*4})
        train,test = partition(exemple)
        self.assertFalse(set(train.groupe)&set(test.groupe))

    def test_selection(self):
        cv = pd.read_csv(ML/'validation.csv',index_col=0)
        choix,gain = retenir(cv)
        self.assertEqual(choix,HGB)
        self.assertLess(gain,.01)
        self.assertTrue(set(APP).isdisjoint({'reviews_per_month','groupe','price','latitude','longitude'}))
        r = pd.read_csv(ML/'test.csv')
        self.assertTrue(r.groupby('zone').n.nunique().eq(1).all())

    @unittest.skipUnless((DATA/'annonces.csv.gz').exists(),'Table individuelle hors du dépôt')
    def test_hotes_reels(self):
        d = pd.read_csv(DATA/'annonces.csv.gz')
        a,b = partition(d)
        self.assertEqual(len(b),22746)
        self.assertFalse(set(a.groupe)&set(b.groupe))
        for t,v in GroupKFold(3).split(a,groups=a.groupe):
            self.assertFalse(set(a.iloc[t].groupe)&set(a.iloc[v].groupe))
