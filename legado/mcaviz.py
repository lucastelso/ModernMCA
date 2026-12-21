import matplotlib.pyplot as plt
import matplotlib.cm as cm
import matplotlib as mpl
import numpy as np
from itertools import cycle
import plotly.graph_objects as go
import plotly.express as px

# Controle de dependência externa
try:
    from adjustText import adjust_text
    HAS_ADJUST_TEXT = True
except ImportError:
    HAS_ADJUST_TEXT = False
    print("Aviso: 'adjustText' não instalado. Os rótulos podem se sobrepor.")

class MCAVisualizer:
    def __init__(self, mca_model):
        self.mca = mca_model

    def _extract_variable_groups(self, feature_names=None):
        """Agrupa categorias pelas chaves sociológicas do pipeline."""
        groups = {}
        for feat in feature_names:
            if feat.startswith('V1'): var_name = 'Capital Econômico'
            elif feat.startswith('V2'): var_name = 'Capital Tecnológico Objetivado'
            elif feat.startswith('Porte'): var_name = 'Porte da Organização'
            elif feat.startswith('V5'): var_name = 'Tipo de Consultoria'
            elif feat.startswith('V6'): var_name = 'Ecossistema Dependente'
            elif feat.startswith('V7'): var_name = 'Oferta Especialização'
            elif feat.startswith('V4'): var_name = 'Incorporação da Doxa'
            elif feat.startswith('V8'): var_name = 'Modelo Comercializado'
            elif feat.startswith('V9'): var_name = 'Academy ou Treinamento'
            elif feat.startswith('V10'): var_name = 'Serviços'
            elif feat.startswith('Cli'): var_name = 'Clientes'
            else: var_name = 'Outros'
            
            if var_name not in groups: groups[var_name] = []
            groups[var_name].append(feat)
        return groups

    def plot_interactive(self, dims=(0, 1), show_rows=True, show_cols=True,
                         row_color='#A0A0A0', map_labels=None, 
                         title="Espaço Social das Consultorias de Dados (Plotly)"):
        """
        Renderiza o mapa da ACM em HTML interativo usando Plotly.
        Preserva rigorosamente a métrica de distância Qui-Quadrado Euclidiana.
        """
        # Extrai coordenadas e contribuições usando a nossa ModernMCA
        col_coords_df, col_contrib_df = self.mca.get_column_stats()
        
        # Puxa a variância explicada já corrigida (Greenacre/Benzécri)
        pct_dim_x = self.mca.explained_variance_ratio_[dims[0]] * 100
        pct_dim_y = self.mca.explained_variance_ratio_[dims[1]] * 100
        
        fig = go.Figure()

        # --- CAMADA 1: CONSULTORIAS / OCORRÊNCIAS (Linhas) ---
        if show_rows:
            row_coords_df = self.mca.get_row_stats()
            rx = row_coords_df.iloc[:, dims[0]]
            ry = row_coords_df.iloc[:, dims[1]]
            
            # Formata o hover text para mostrar o index (Nome da Consultoria/ID do B.O.)
            hover_text = row_coords_df.index.astype(str)

            fig.add_trace(go.Scatter(
                x=rx, y=ry,
                mode='markers',
                marker=dict(size=7, color=row_color, opacity=0.6, 
                            line=dict(width=0.5, color='white')),
                name='Observações',
                text=hover_text,
                # Mostra o nome e a coordenada apenas ao passar o mouse
                hovertemplate="<b>%{text}</b><br>Eixo X: %{x:.2f}<br>Eixo Y: %{y:.2f}<extra></extra>",
                showlegend=False
            ))

        # --- CAMADA 2: CATEGORIAS (Colunas) ---
        if show_cols:
            groups = self._extract_variable_groups(col_coords_df.index)
            
            # Paleta de cores vibrantes do Plotly apropriada para telas (Dark mode ou Light mode)
            colors = px.colors.qualitative.Bold 
            
            for i, (var_name, categories) in enumerate(groups.items()):
                color = colors[i % len(colors)]
                
                # Coordenadas
                cx = col_coords_df.loc[categories].iloc[:, dims[0]]
                cy = col_coords_df.loc[categories].iloc[:, dims[1]]
                
                # Contribuições (para o Tooltip inteligente)
                contrib_x = col_contrib_df.loc[categories].iloc[:, dims[0]]
                contrib_y = col_contrib_df.loc[categories].iloc[:, dims[1]]
                
                valid_indices, final_labels = [], []
                for idx, cat in enumerate(categories):
                    # Filtra a categoria base do dummy trap
                    if cat.endswith('_0') and not cat.startswith('cap_tec'):
                        continue
                    valid_indices.append(idx)
                    final_labels.append(map_labels.get(cat, cat) if map_labels else cat)
                
                if not valid_indices:
                    continue
                    
                cx_f = cx.iloc[valid_indices]
                cy_f = cy.iloc[valid_indices]
                ctx_f = contrib_x.iloc[valid_indices]
                cty_f = contrib_y.iloc[valid_indices]
                
                # Empacota os dados de contribuição para injeção no HTML
                custom_data = np.stack((ctx_f, cty_f), axis=-1)
                
                # Tooltip Avançado (O "Pulo do Gato" Analítico)
                hover_template = (
                    "<b>%{text}</b><br><br>" +
                    f"<i>Dim {dims[0]+1}</i><br>  Coord: %{{x:.3f}}<br>  Contrib: <b>%{{customdata[0]:.1f}}%</b><br><br>" +
                    f"<i>Dim {dims[1]+1}</i><br>  Coord: %{{y:.3f}}<br>  Contrib: <b>%{{customdata[1]:.1f}}%</b>" +
                    "<extra></extra>"
                )

                fig.add_trace(go.Scatter(
                    x=cx_f, y=cy_f,
                    mode='markers+text',
                    marker=dict(size=14, color=color, symbol='circle',
                                line=dict(width=1.5, color='white')),
                    name=var_name,
                    text=final_labels,
                    textposition="top center",
                    textfont=dict(size=11, color=color, family="Arial, sans-serif", weight='bold'),
                    customdata=custom_data,
                    hovertemplate=hover_template
                ))

        # --- AUDITORIA GEOMÉTRICA E ESTILIZAÇÃO ---
        fig.update_layout(
            title=dict(text=title, font=dict(size=22, family="Arial Black")),
            xaxis=dict(
                title=dict(text=f"Dimensão {dims[0]+1} (Inércia Corrigida: {pct_dim_x:.1f}%)", font=dict(size=14, weight='bold')),
                zeroline=True, zerolinewidth=2, zerolinecolor='rgba(0,0,0,0.5)',
                showgrid=True, gridwidth=1, gridcolor='rgba(0,0,0,0.1)'
            ),
            yaxis=dict(
                title=dict(text=f"Dimensão {dims[1]+1} (Inércia Corrigida: {pct_dim_y:.1f}%)", font=dict(size=14, weight='bold')),
                zeroline=True, zerolinewidth=2, zerolinecolor='rgba(0,0,0,0.5)',
                showgrid=True, gridwidth=1, gridcolor='rgba(0,0,0,0.1)',
                
                # A LINHA DE CÓDIGO MAIS IMPORTANTE DESTE MÉTODO:
                # Trava a proporção de 1 unidade do Eixo X para 1 unidade do Eixo Y
                scaleanchor="x", scaleratio=1  
            ),
            plot_bgcolor='white',
            hovermode='closest',
            width=1100, height=900,  # Dá espaço de sobra para a legenda não esmagar o gráfico
            legend=dict(
                title=dict(text="Tipologia de Capitais", font=dict(size=14, weight='bold')),
                orientation="v", yanchor="top", y=1, xanchor="left", x=1.02,
                bgcolor='rgba(255,255,255,0.8)', bordercolor='rgba(0,0,0,0.2)', borderwidth=1
            ),
            margin=dict(l=60, r=200, t=80, b=60) # Deixa margem na direita para a legenda
        )

        return fig
    
    def plot_coordinates(self, dims=(0, 1), show_rows=True, show_cols=True,
                                row_alpha=0.5, row_color='#888888', map_labels=None, 
                                title="Espaço Social das Consultorias de Dados", 
                                figsize=(16, 16)):
                
            col_coords_df, _ = self.mca.get_column_stats()
            
            pct_dim_x = self.mca.explained_variance_ratio_[dims[0]] * 100
            pct_dim_y = self.mca.explained_variance_ratio_[dims[1]] * 100
            
            fig, ax = plt.subplots(figsize=figsize)
            
            ax.set_aspect('equal')
            
            ax.axhline(0, color='#333333', linestyle='--', linewidth=1.2, alpha=0.5, zorder=1)
            ax.axvline(0, color='#333333', linestyle='--', linewidth=1.2, alpha=0.5, zorder=1)
            ax.grid(True, linestyle=':', alpha=0.4, zorder=0)

            texts = []
            global_x, global_y = [], [] 

            # --- CAMADA 1: CONSULTORIAS (Linhas) ---
            if show_rows:
                row_coords_df = self.mca.get_row_stats()
                rx = row_coords_df.iloc[:, dims[0]].values
                ry = row_coords_df.iloc[:, dims[1]].values
                
                ax.scatter(rx, ry, alpha=row_alpha, s=40, c=row_color, label='Consultorias', zorder=2)
                
                global_x.extend(rx)
                global_y.extend(ry)
                
                # TRADE-OFF TÉCNICO: 
                # Em plots estáticos de ACM, evite plotar as labels dos indivíduos (linhas) a menos que
                # seja uma sub-amostra muito restrita. Eles poluem o sinal das categorias (colunas).
                for label, _x, _y in zip(row_coords_df.index, rx, ry):
                    if label is not None:
                        # Fonte ajustada para 8, mantendo sutileza mas dando área real pro Bounding Box
                        texts.append(ax.text(_x, _y, str(label), fontsize=8, color='#666666', 
                                            fontstyle='italic', zorder=3))

            # --- CAMADA 2: CATEGORIAS (Colunas) ---
            if show_cols:
                groups = self._extract_variable_groups(col_coords_df.index)
                marker_cycle = cycle(['o', 's', '^', 'D', 'v', 'p', '*', 'h', 'X'])
                
                colors = mpl.colormaps.get_cmap('tab10').resampled(len(groups))
                
                for i, (var_name, categories) in enumerate(groups.items()):
                    marker = next(marker_cycle)
                    color = colors(i)
                    
                    cx = col_coords_df.loc[categories].iloc[:, dims[0]]
                    cy = col_coords_df.loc[categories].iloc[:, dims[1]]
                    
                    valid_indices, final_labels = [], []
                    for idx, cat in enumerate(categories):
                        if cat.endswith('_0') and not cat.startswith('cap_tec'):
                            continue
                        valid_indices.append(idx)
                        final_labels.append(map_labels.get(cat, cat) if map_labels else cat)
                    
                    cx_f = cx.iloc[valid_indices]
                    cy_f = cy.iloc[valid_indices]
                    
                    global_x.extend(cx_f.values)
                    global_y.extend(cy_f.values)
                    
                    if len(valid_indices) > 0:
                        ax.scatter(cx_f, cy_f, label=var_name, marker=marker, color=color, 
                                s=200, edgecolors='white', linewidth=1.5, zorder=4)
                        
                        for label, _x, _y in zip(final_labels, cx_f, cy_f):
                            # BUGFIX: fontsize=2 removido. Ajustado para 10 para cálculo correto do layout.
                            texts.append(ax.text(_x, _y, label, fontsize=10, color=color, 
                                                fontweight='bold', zorder=5, 
                                                bbox=dict(facecolor='white', alpha=0.7, edgecolor='none', pad=1.5)))

            if global_x and global_y:
                x_margin = (max(global_x) - min(global_x)) * 0.15
                y_margin = (max(global_y) - min(global_y)) * 0.15
                ax.set_xlim(min(global_x) - x_margin, max(global_x) + x_margin)
                ax.set_ylim(min(global_y) - y_margin, max(global_y) + y_margin)

            # --- AJUSTE DE SOBREPOSIÇÃO (Otimizado) ---
            if HAS_ADJUST_TEXT and texts:
                print("Aplicando otimização elástica nas labels...")
                # PARAMETRIZAÇÃO CIRÚRGICA:
                adjust_text(texts, ax=ax,
                            # Setas com pontas (->) e mais escuras conectam o label errante à sua origem sociológica
                            arrowprops=dict(arrowstyle="->", color='#555555', lw=0.8, alpha=0.8),
                            # Redução agressiva da margem fantasma: permite que textos fiquem colados, mas legíveis
                            expand_points=(1.01, 1.01), 
                            expand_text=(1.01, 1.01),   
                            # Reduzimos a força de repulsão. O texto prefere sobrepor minimamente a decolar.
                            force_text=(0.02, 0.05),      
                            force_points=(0.01, 0.02),    
                            # Cortamos o processamento estúpido. Se não resolver em 400 iterações, 
                            # é porque a região é densa demais e a deriva infinita vai distorcer a análise.
                            max_iter=400)              

            ax.set_xlabel(f"Eixo {dims[0]+1} (Inércia Corrigida: {pct_dim_x:.1f}%)", fontsize=12, fontweight='bold')
            ax.set_ylabel(f"Eixo {dims[1]+1} (Inércia Corrigida: {pct_dim_y:.1f}%)", fontsize=12, fontweight='bold')
            ax.set_title(title, fontsize=16, fontweight='bold', pad=20)
            
            ax.spines['top'].set_visible(False)
            ax.spines['right'].set_visible(False)
            
            handles, labels = ax.get_legend_handles_labels()
            by_label = dict(zip(labels, handles))
            ax.legend(by_label.values(), by_label.keys(), title="Tipologia de Capitais", 
                    loc='center left', bbox_to_anchor=(1.02, 0.5), frameon=True, shadow=True, fontsize=10)
            
            plt.tight_layout()
            plt.show()






























