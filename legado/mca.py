import numpy as np
import pandas as pd
from scipy.linalg import svd
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.preprocessing import OneHotEncoder
from typing import Literal

class ModernMCA(BaseEstimator, TransformerMixin):
    """
    MCA Otimizada para pipelines do scikit-learn.
    Suporta correções de Benzécri e Greenacre sem corromper a geometria espacial.
    """
    def __init__(self, n_components=2, correction='greenacre'):
        """
        correction: 'none', 'benzecri' ou 'greenacre'
        """
        self.n_components = n_components
        self.correction = str(correction).lower()
        
        # Atributos Matemáticos
        self.eigenvalues_raw_ = None  # Usado para COORDENADAS (Intocável)
        self.eigenvalues_corr_ = None # Usado para VARIÂNCIA EXPLICADA
        self.total_inertia_ = None
        self.explained_variance_ratio_ = None
        
        # Decomposição
        self.V_ = None 
        self.U_ = None 
        
        # Metadados
        self.column_masses_ = None
        self.row_masses_ = None
        self.categories_ = None

    def fit(self, X, y=None):
        is_dataframe = isinstance(X, pd.DataFrame)
        if is_dataframe:
            self.feature_names_in_ = X.columns.tolist()
            self.row_names_ = X.index.tolist()
            X = X.values
        else:
            self.feature_names_in_ = None
            self.row_names_ = None

        self.encoder_ = OneHotEncoder(sparse_output=False, dtype=np.float64)
        Z = self.encoder_.fit_transform(X)
        
        if is_dataframe:
            self.categories_ = self.encoder_.get_feature_names_out(self.feature_names_in_)
        else:
            self.categories_ = self.encoder_.get_feature_names_out()
            
        total_N = np.sum(Z)
        P = Z / total_N
        
        r = np.sum(P, axis=1)
        c = np.sum(P, axis=0) 
        self.column_masses_ = c
        self.row_masses_ = r
        
        expected = np.outer(r, c)
        denom = np.sqrt(np.outer(r, c))
        denom[denom == 0] = 1e-10
        
        S = (P - expected) / denom
        
        # Atenção ao gargalo: SVD Denso em matriz NxJ. 
        U, s, Vt = svd(S, full_matrices=False)
        
        # Autovalores crus da Matriz de Burt (s^2 da matriz indicadora)
        lambda_raw = s ** 2
        self.eigenvalues_raw_ = lambda_raw.copy()
        
        self.n_components = min(self.n_components, len(s))
        
        Q = X.shape[1]
        J = Z.shape[1]
        average_inertia = 1.0 / Q

        if self.correction in ['benzecri', 'greenacre']:
            valid_idx = lambda_raw >= average_inertia
            lambda_valid = lambda_raw[valid_idx]
            
            # Autovalores corrigidos (numerador é igual para Benzécri e Greenacre)
            lambda_corr = ((Q / (Q - 1.0)) * (lambda_valid - average_inertia)) ** 2
            
            # Preenche os autovalores corrigidos no array final (zeros para os inválidos)
            self.eigenvalues_corr_ = np.zeros_like(lambda_raw)
            self.eigenvalues_corr_[:len(lambda_corr)] = lambda_corr
            
            if self.correction == 'benzecri':
                # Benzécri: Inércia total é a soma da própria correção (Otimista)
                self.total_inertia_ = np.sum(lambda_corr)
                
            elif self.correction == 'greenacre':
                # Greenacre: Inércia total exata off-diagonal (Rigoroso)
                sum_sq_lambda = np.sum(lambda_raw ** 2)
                self.total_inertia_ = (Q / (Q - 1.0)) * (sum_sq_lambda - ((J - Q) / (Q ** 2)))
                
        else: # 'none'
            self.eigenvalues_corr_ = lambda_raw.copy()
            self.total_inertia_ = np.sum(lambda_raw)

        # Trunca para o número de componentes solicitado
        self.eigenvalues_corr_ = self.eigenvalues_corr_[:self.n_components]
        self.explained_variance_ratio_ = self.eigenvalues_corr_ / self.total_inertia_

        self.V_ = Vt.T[:, :self.n_components]
        self.U_ = U[:, :self.n_components] 

        return self

    def get_row_stats(self):
        if self.U_ is None:
            raise ValueError("Modelo não treinado.")

        # CORREÇÃO CRÍTICA: Coordenadas usam autovalores CRUS!
        scale_factor = np.sqrt(self.eigenvalues_raw_[:self.n_components])
        coords = self.U_ * scale_factor / np.sqrt(self.row_masses_)[:, None]
        
        cols = [f"Dim {i+1} ({self.explained_variance_ratio_[i]*100:.1f}%)" for i in range(self.n_components)]
        
        index = self.row_names_ if self.row_names_ is not None else range(coords.shape[0])
        return pd.DataFrame(coords, index=index, columns=cols)
        
    def get_column_stats(self):
        if self.V_ is None:
            raise ValueError("Modelo não treinado.")
            
        # CORREÇÃO CRÍTICA: Coordenadas usam autovalores CRUS!
        scale_factor = np.sqrt(self.eigenvalues_raw_[:self.n_components])
        coords = self.V_ * scale_factor / np.sqrt(self.column_masses_)[:, None]
        
        cols = [f"Dim {i+1}" for i in range(self.n_components)]
        df_coords = pd.DataFrame(coords, index=self.categories_, columns=cols)
        
        # Contribuições também usam as métricas brutas originais
        contrib = (self.column_masses_[:, None] * coords**2) / self.eigenvalues_raw_[:self.n_components]
        df_contrib = pd.DataFrame(contrib * 100, index=self.categories_, columns=[f"Contr {i+1}" for i in range(self.n_components)])
        
        return df_coords, df_contrib

    def transform(self, X):
        Z_new = self.encoder_.transform(X)
        Z_new = Z_new / np.sum(Z_new, axis=1)[:, None]
        
        col_coords, _ = self.get_column_stats()
        coords = Z_new @ col_coords.values
        
        # Transição usa autovalores CRUS
        for i in range(self.n_components):
            if self.eigenvalues_raw_[i] > 0:
                coords[:, i] /= np.sqrt(self.eigenvalues_raw_[i])
                
        return pd.DataFrame(coords, columns=[f"Dim {i+1}" for i in range(self.n_components)])