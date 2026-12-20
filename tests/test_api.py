"""Contrats exécutables sur la version distribuée, sans CSV local."""
import json
import unittest
from fastapi.testclient import TestClient
from backend.main import app
from src.collecte import ROOT
from src.apprentissage import APP


class Api(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app).__enter__()
        cls.bien = json.loads((ROOT/'docs/exemple.json').read_text(encoding='utf-8'))

    @classmethod
    def tearDownClass(cls):
        cls.client.__exit__(None,None,None)

    def test_sante_et_swagger(self):
        self.assertEqual(self.client.get('/api/health').json()['version'],2)
        self.assertEqual(self.client.get('/docs').status_code,200)
        self.assertIn('/api/predict',self.client.get('/openapi.json').json()['paths'])

    def test_site(self):
        for url in ['/','/static/style.css','/static/app.js','/static/salon.png','/static/signe.svg']:
            self.assertEqual(self.client.get(url).status_code,200)

    def test_inference_quatre_territoires(self):
        zones = self.client.get('/api/zones').json()
        self.assertEqual(len(zones),4)
        for z,info in zones.items():
            rep = self.client.post('/api/predict',json={**self.bien,'zone':z,'quartier':info['quartiers'][0]})
            self.assertEqual(rep.status_code,200)
            self.assertGreater(rep.json()['prix'],0)
            self.assertGreaterEqual(rep.json()['reference']['n'],30)
            self.assertEqual(rep.json()['devise'],'EUR')

    def test_reproductibilite(self):
        r = self.client.post('/api/predict',json=self.bien).json()
        self.assertEqual(self.client.post('/api/predict',json=self.bien).json(),r)
        self.assertEqual(set(APP),set(self.bien))
        self.assertEqual(r['reference']['n'],2706)
        self.assertAlmostEqual(r['reference']['mediane'],221)
        self.assertAlmostEqual(r['prix'],176.75,delta=.1)

    def test_donnees_interdites(self):
        for champ in ['price','host_id','groupe','latitude','review_scores_rating','reviews_per_month','price_quote_raw']:
            r = self.client.post('/api/predict',json={**self.bien,champ:1})
            self.assertEqual(r.status_code,422)

    def test_valeurs_hors_domaine(self):
        for k,v in [('zone','Marseille'),('quartier','Biarritz'),('room_type','Garage'),
                    ('famille','Inconnue'),('accommodates',0),('accommodates',17),('beds',-1),
                    ('bathrooms',1.25),('wifi','oui'),('minimum_nights',31)]:
            with self.subTest(champ=k):
                self.assertEqual(self.client.post('/api/predict',json={**self.bien,k:v}).status_code,422)

    def test_champ_absent(self):
        self.assertEqual(self.client.post('/api/predict',json={}).status_code,422)

    def test_repli(self):
        test = {**self.bien,'room_type':'Chambre partagée'}
        rep = self.client.post('/api/predict',json=test).json()
        self.assertIsNotNone(rep['avertissement'])
        self.assertNotIn('quartier',rep['reference'])

    def test_statistiques(self):
        r = self.client.get('/api/market').json()
        self.assertEqual(sum(row['n'] for row in r['lignes'] if not row.get('quartier') and not row.get('room_type')),57072)
        for row in r['lignes']:
            self.assertEqual(sum(row['hist']),row['n'])
            self.assertGreaterEqual(row['n'],r['seuil'])
            self.assertLessEqual(row['q1'],row['mediane'])
            self.assertLessEqual(row['mediane'],row['q3'])
            self.assertTrue({'groupe','id','latitude','longitude','host_id'}.isdisjoint(row))
        self.assertEqual(self.client.get('/api/market?zone=Paris&quartier=Biarritz').status_code,404)
        self.assertEqual(self.client.get('/api/market?quartier=Paris').status_code,422)

    def test_concordance_estimation_marche(self):
        params = {k:self.bien[k] for k in ['zone','quartier','room_type']}
        self.assertEqual(self.client.get('/api/market',params=params).json(),
                         self.client.post('/api/predict',json=self.bien).json()['reference'])
