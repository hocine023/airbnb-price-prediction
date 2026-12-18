"""Comparaison des candidats sur partitions communes. Les hôtes ne servent qu'au découpage."""
import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.cluster import KMeans
from sklearn.compose import ColumnTransformer, TransformedTargetRegressor
from sklearn.dummy import DummyRegressor
from sklearn.ensemble import HistGradientBoostingRegressor, RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LinearRegression, Ridge, Lasso
from sklearn.metrics import (mean_absolute_error, median_absolute_error, mean_absolute_percentage_error,
                             root_mean_squared_error, r2_score)
from sklearn.model_selection import GroupKFold, GroupShuffleSplit
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import MinMaxScaler, OneHotEncoder, OrdinalEncoder
from threadpoolctl import threadpool_limits
from .collecte import ROOT, SOURCES, EQUIPEMENTS

ML = ROOT / 'reports/ml'
SEED = 173
BASE = ['accommodates','bedrooms','beds','bathrooms','minimum_nights']
NUM = BASE + list(EQUIPEMENTS)
CAT = ['zone','quartier','room_type','famille']
APP = NUM + CAT
GPS = ['latitude','longitude']
COURS = ['accommodates','review_scores_rating','reviews_per_month']
V1 = 'Recette V1 locale'
HGB = 'Boosting log global'
GEO = 'Boosting log + GPS'
# Valeurs = famille d'algorithme, un modèle par territoire, log de la cible, feuilles.
CONFIG = {
    'Médiane locale': ('med',True,False,0),
    'Régression simple': ('simple',True,False,0),
    'Multiple avec avis': ('cours',True,False,0),
    'Multiple sans avis': ('ols',False,False,0),
    'Ridge log': ('ridge',False,True,0),
    'Lasso log': ('lasso',False,True,0),
    'Forêt log': ('rf',False,True,0),
    V1: ('v1',True,False,15),
    'Boosting absolu': ('abs',False,False,15),
    'Boosting log 15': ('boost',False,True,15),
    HGB: ('boost',False,True,31),
    'Boosting log local': ('boost',True,True,31),
    GEO: ('geo',False,True,31),
}


def partition(d):
    train, test = next(GroupShuffleSplit(n_splits=1,test_size=.40,random_state=SEED).split(d,groups=d.groupe))
    a,b = d.iloc[train].copy(),d.iloc[test].copy()
    assert set(a.groupe).isdisjoint(b.groupe)
    return a,b


def metriques(y, p):
    return {'MAE': mean_absolute_error(y,p), 'MedAE': median_absolute_error(y,p),
            'RMSE': root_mean_squared_error(y,p), 'R2': r2_score(y,p),
            'MAPE_pct': 100*mean_absolute_percentage_error(y,p),
            'P90': np.quantile(np.abs(np.asarray(y)-p),.9)}


class Secteurs(TransformerMixin, BaseEstimator):
    """Regroupement par ville sur une approximation du plan tangent local."""
    def __init__(self, k=12):
        self.k = k

    def fit(self, X, y=None):
        self.centres_ = {}
        for zone, s in X.groupby('zone'):
            xy = s[GPS].to_numpy()
            coeff = np.array([111.2,111.2*np.cos(np.deg2rad(xy[:,0].mean()))])
            kmeans = KMeans(n_clusters=self.k,n_init=5,random_state=SEED).fit(xy*coeff)
            self.centres_[zone] = (coeff,kmeans)
        return self

    def transform(self, X):
        t = X.copy()
        t['secteur'] = ''
        for zone,s in t.groupby('zone'):
            coeff,kmeans = self.centres_[zone]
            pred = kmeans.predict(s[GPS].to_numpy()*coeff)
            t.loc[s.index,'secteur'] = [f'{zone}-{i}' for i in pred]
        return t


def variables(nom):
    algo = CONFIG[nom][0]
    if algo in ['med','simple']:
        return ['accommodates']
    if algo == 'cours':
        return COURS
    if algo == 'v1':
        return BASE+['quartier','room_type']
    return APP + (GPS if algo == 'geo' else [])


def pipeline(nom):
    algo,local,log,feuilles = CONFIG[nom]
    chiffres = make_pipeline(SimpleImputer(strategy='median'), MinMaxScaler())
    if algo == 'med':
        return DummyRegressor(strategy='median')
    if algo in ('simple','cours'):
        return make_pipeline(chiffres,LinearRegression())
    num = BASE if algo=='v1' else NUM
    cat = ['quartier','room_type'] if algo=='v1' else CAT.copy()
    if algo=='geo':
        cat.append('secteur')
    arbres = algo in ['boost','v1','abs','geo']
    if arbres:
        encode = OrdinalEncoder(handle_unknown='use_encoded_value',unknown_value=-1)
        reg = HistGradientBoostingRegressor(
            loss='absolute_error' if algo in ['abs','v1'] else 'squared_error',
            categorical_features=[False]*len(num)+[True]*len(cat),
            max_iter=160, learning_rate=.07, max_leaf_nodes=feuilles,
            min_samples_leaf=20, l2_regularization=1, early_stopping=False,
            random_state=42)
    else:
        encode = OneHotEncoder(handle_unknown='ignore', min_frequency=15)
        reg = {'ols':LinearRegression(), 'ridge':Ridge(alpha=4,solver='lsqr'),
               'lasso':Lasso(alpha=.0003,max_iter=5000),
               'rf':RandomForestRegressor(n_estimators=60,min_samples_leaf=6,max_depth=16,
                                           max_features=.75,random_state=SEED,n_jobs=2)}[algo]
    categories = make_pipeline(SimpleImputer(strategy='most_frequent'),encode)
    transfo = ColumnTransformer([('chiffres',chiffres,num),('categories',categories,cat)])
    steps = [transfo,reg]
    if algo=='geo':
        steps.insert(0,Secteurs())
    pipe = make_pipeline(*steps)
    if log:
        return TransformedTargetRegressor(regressor=pipe, func=np.log1p, inverse_func=np.expm1)
    return pipe


def groupes(d, local):
    return d.groupby('zone') if local else [('ensemble', d)]


def ajuster(train, nom):
    local = CONFIG[nom][1]
    cols = variables(nom)
    return {'nom':nom,'champs':cols,'local':local,
            'pipelines':{z:pipeline(nom).fit(g[cols],g.price) for z,g in groupes(train,local)}}


def predire(paquet, d):
    p = pd.Series(index=d.index,dtype=float)
    for z,g in groupes(d,paquet['local']):
        p.loc[g.index] = paquet['pipelines'][z].predict(g[paquet['champs']])
    if not np.isfinite(p).all():
        raise ValueError('Prédiction non finie')
    return p


def validation(train):
    ML.mkdir(exist_ok=True, parents=True)
    lignes, detail = [], []
    plis = list(GroupKFold(n_splits=3).split(train,groups=train.groupe))
    with threadpool_limits(limits=1):
        for nom in CONFIG:
            print(nom,flush=True)
            for i,(a,b) in enumerate(plis,1):
                t,v = train.iloc[a],train.iloc[b]
                assert set(t.groupe).isdisjoint(v.groupe)
                modele = ajuster(t,nom)
                p = predire(modele,v)
                lignes.append(dict(modele=nom,pli=i,n=len(v),
                                   MAE_train=mean_absolute_error(t.price,predire(modele,t)),
                                   **metriques(v.price,p)))
                for zone,g in v.groupby('zone'):
                    detail.append(dict(modele=nom,zone=zone,pli=i,**metriques(g.price,p.loc[g.index])))
    brut = pd.DataFrame(lignes)
    brut.to_csv(ML/'plis.csv',index=False)
    pd.DataFrame(detail).to_csv(ML/'plis_territoires.csv',index=False)
    r = brut.drop(columns=['pli','n']).groupby('modele').mean()
    r['ecart_type_MAE'] = brut.groupby('modele').MAE.std()
    r['eligible'] = ~r.index.isin(['Multiple avec avis',GEO])
    r = r.sort_values('MAE')
    r.to_csv(ML/'validation.csv')
    return r


def retenir(r):
    # Le formulaire ne demande pas de GPS. Seul un gain validé justifierait de l'ajouter.
    gain = 1 - r.loc[GEO,'MAE']/r.loc[HGB,'MAE']
    choix = r.loc[r.eligible,'MAE'].idxmin()
    return choix, gain


def evaluer(train,test,choix):
    scores, sorties = [], {}
    with threadpool_limits(limits=1):
        for nom in dict.fromkeys(['Médiane locale','Régression simple','Multiple avec avis',
                                  'Multiple sans avis',V1,choix]):
            obj = ajuster(train,nom)
            if nom==choix:
                final = obj
            pred = predire(obj,test)
            sorties[nom] = pred
            for z,g in [('Ensemble',test), *list(test.groupby('zone'))]:
                scores.append(dict(zone=z,modele=nom,n=len(g),**metriques(g.price,pred.loc[g.index])))
    resultats = pd.DataFrame(scores)
    resultats.to_csv(ML/'test.csv',index=False)
    return final, resultats, sorties
