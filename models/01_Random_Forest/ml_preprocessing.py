
import json
import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.preprocessing import OneHotEncoder, MultiLabelBinarizer
from sklearn.impute import SimpleImputer
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline

BASE_FEATURES=['gender','country_code','age_2024','disciplines','nb_events']
HEIGHT_FEATURES=BASE_FEATURES+['height','height_missing']

def _lists(X):
    values=X.iloc[:,0] if isinstance(X,pd.DataFrame) else (X if isinstance(X,pd.Series) else np.asarray(X,dtype=object).ravel())
    out=[]
    for v in values:
        if isinstance(v,(list,tuple)):t=list(v)
        elif pd.isna(v):t=[]
        else:t=json.loads(str(v))
        if not isinstance(t,list) or not all(isinstance(k,str) for k in t):raise ValueError('disciplines doit être un tableau JSON de chaînes')
        out.append(list(dict.fromkeys(k.strip() for k in t if k.strip())))
    return out

class DisciplineMultiHot(BaseEstimator,TransformerMixin):
    def fit(self,X,y=None):
        self.encoder_=MultiLabelBinarizer(sparse_output=True)
        self.encoder_.fit(_lists(X));self.classes_=self.encoder_.classes_
        return self
    def transform(self,X):
        known=set(self.classes_)
        return self.encoder_.transform([[k for k in row if k in known] for row in _lists(X)])
    def get_feature_names_out(self,input_features=None):
        return np.array(['discipline_'+str(k) for k in self.classes_],dtype=object)

def feature_columns(with_height=False):
    return HEIGHT_FEATURES.copy() if with_height else BASE_FEATURES.copy()

def prepare_X(frame,with_height=False):
    X=frame.loc[:,feature_columns(with_height)].copy()
    for c in ['gender','country_code','disciplines']:
        X[c]=X[c].astype(object).where(X[c].notna(),np.nan)
    for c in ['age_2024','nb_events']+(['height','height_missing'] if with_height else []):
        X[c]=pd.to_numeric(X[c],errors='raise').astype(float)
    return X

def build_preprocessor(with_height=False):
    numeric=['age_2024','nb_events']+(['height','height_missing'] if with_height else [])
    return ColumnTransformer([
       ('categorical',Pipeline([('missing',SimpleImputer(strategy='constant',fill_value='__MISSING__')),
                               ('onehot',OneHotEncoder(handle_unknown='ignore',sparse_output=True))]),['gender','country_code']),
       ('discipline',DisciplineMultiHot(),['disciplines']),
       ('numeric',SimpleImputer(strategy='median',keep_empty_features=True),numeric)],
       remainder='drop',sparse_threshold=1.0)

def load_ml_table(path):
    return pd.read_csv(path,dtype={'athlete_code':'string','gender':'string','country_code':'string','disciplines':'string'},
                       keep_default_na=False,na_values=[''],encoding='utf-8')
