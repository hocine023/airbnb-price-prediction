import json
import tempfile
import unittest
from pathlib import Path
import numpy as np
import pandas as pd
from src.collecte import DATA
from src import visuels

FICHIER = DATA / 'annonces.csv.gz'


class VisuelsUnitaires(unittest.TestCase):
    def test_groupe_capacite(self):
        self.assertEqual(visuels.groupe_capacite(1), '1')
        self.assertEqual(visuels.groupe_capacite(5), '5')
        self.assertEqual(visuels.groupe_capacite(6), '6+')
        self.assertEqual(visuels.groupe_capacite(16), '6+')

    def test_stats_prix(self):
        s = visuels.stats_prix([10, 20, 30, 40])
        self.assertEqual(s['effectif'], 4)
        self.assertEqual(s['moyenne'], 25)
        self.assertEqual(s['quartiles']['mediane'], 25)
        self.assertEqual(len(s['classes']), visuels.CLASSES)
        self.assertEqual(sum(c['effectif'] for c in s['classes']), 4)
        self.assertTrue(all(c['borne_inf'] <= c['borne_sup'] for c in s['classes']))

    def test_stats_sans_classes(self):
        s = visuels.stats_prix([10, 20, 30], classes=False)
        self.assertNotIn('classes', s)
        self.assertEqual(s['quartiles']['q25'], 15.0)


@unittest.skipUnless(FICHIER.exists(), 'table locale absente du poste')
class Marche(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.df = visuels.charger()
        cls.catalogue = visuels.marche(cls.df)

    def test_table(self):
        self.assertEqual(len(self.df), 57072)
        self.assertEqual(len(self.df.columns), 27)

    def test_seuil(self):
        self.assertTrue(all(s['effectif'] >= visuels.SEUIL
                            for s in self.catalogue['selections']))

    def test_413_selections(self):
        self.assertEqual(len(self.catalogue['selections']), 413)

    def test_niveaux(self):
        sel = self.catalogue['selections']
        zone_seul = [s for s in sel if s['quartier'] is None and s['room_type'] is None]
        self.assertEqual(len(zone_seul), 4)
        self.assertEqual(sum(s['effectif'] for s in zone_seul), 57072)

    def test_popincourt(self):
        sel = next(s for s in self.catalogue['selections']
                   if s['zone'] == 'Paris' and s['quartier'] == 'Popincourt'
                   and s['room_type'] == 'Logement entier')
        self.assertEqual(sel['effectif'], 2706)
        self.assertEqual(sel['quartiles']['mediane'], 221)
        self.assertEqual(sel['capacites']['2']['effectif'], 1157)
        self.assertEqual(sel['capacites']['2']['quartiles']['mediane'], 171.33)

    def test_classes(self):
        for s in self.catalogue['selections']:
            self.assertEqual(len(s['classes']), 10)
            self.assertEqual(sum(c['effectif'] for c in s['classes']), s['effectif'])
            self.assertTrue(set(s['capacites']) <= set(visuels.CAPACITES))

    def test_export_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            chemin = Path(tmp) / 'marche.json'
            catalogue = visuels.exporter_marche(self.df, chemin)
            relu = json.loads(chemin.read_text(encoding='utf-8'))
            self.assertEqual(len(relu['selections']), len(catalogue['selections']))
            self.assertEqual(relu['seuil'], visuels.SEUIL)
            self.assertEqual(sum(z['annonces'] for z in relu['zones'].values()), 57072)

    def test_decrire(self):
        t = visuels.decrire(self.df)
        self.assertEqual(set(t.index), set(self.df.zone.unique()))
        self.assertTrue((t.au_dessus >= 0).all())
        self.assertTrue((t.borne_haute > t.q75).all())


if __name__ == '__main__':
    unittest.main()
