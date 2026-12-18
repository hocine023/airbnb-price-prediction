import unittest
import pandas as pd
import numpy as np
from src.collecte import montant,bains,equiper,devis,DATA,REPORTS,SOURCES


class Nettoyage(unittest.TestCase):
    def test_centimes(self):
        r = montant(pd.Series(['$1,204.50','EUR?','1,1','€80.00',None]))
        np.testing.assert_allclose(r,[1204.5,np.nan,np.nan,80,np.nan],equal_nan=True)

    def test_devis(self):
        self.assertEqual(devis('{"quote":{"currency":"EUR","is_monthly_priced":false}}'),('EUR',False))
        self.assertEqual(devis('invalide'),(None,None))

    def test_demi_bain(self):
        a = bains(pd.Series(['half-bath','1.5 baths',None,'2,5 shared baths']))
        np.testing.assert_allclose(a,[.5,1.5,np.nan,2.5],equal_nan=True)

    def test_equipements(self):
        self.assertTrue(np.isnan(equiper(None)).all())
        self.assertEqual(sum(equiper('[]')),0)
        self.assertEqual(equiper('["Fast wifi","Kitchen","Pool table","Elevator"]'),[1,1,1,0,0,0,0,0])

    def test_flux(self):
        d = pd.read_csv(REPORTS/'nettoyage.csv')
        self.assertTrue(d.iloc[:,5:11].sum(axis=1).eq(d.brut).all())
        self.assertEqual(d.brut.sum(),110198)
        self.assertEqual(d.prix_non_concordants.sum(),0)
        self.assertEqual(set(d.zone),set(SOURCES))
