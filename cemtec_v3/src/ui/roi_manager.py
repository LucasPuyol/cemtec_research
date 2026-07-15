import numpy as np
from matplotlib.patches import Rectangle
from matplotlib.widgets import RectangleSelector
from PyQt6.QtCore import QObject

class ROIManager(QObject):
    def __init__(self, app_instance):
        super().__init__()
        self.app = app_instance
        self.canvas = app_instance.canvas
        self.ax = app_instance.ax_img
        
        # Estrutura: { 'Nome': { 'type': str, 'coords': tuple, 'is_locked': bool, 'patch': obj, 'stats_cache': dict } }
        self.rois = {}
        self.selected_roi_id = None

        # Ferramenta interativa de desenho do Matplotlib
        self.selector = RectangleSelector(
            self.ax, self.on_selector_release,
            useblit=True, 
            button=[1],           # Apenas botão esquerdo do mouse
            interactive=True,     # Permite redimensionar após desenhar
            props=dict(facecolor='none', edgecolor='#00ffff', alpha=0.5, linestyle='--')
        )
        self.selector.set_active(False) # Começa desligada

    def activate_rect_tool(self):
        """Ativa a ferramenta de seleção de retângulo no gráfico."""
        if self.selector:
            self.selector.set_active(True)
            self.app.set_cursor("crosshair")
            self.app.statusBar().showMessage("Modo ROI: Clique e arraste na imagem para criar um retângulo.")

    def on_selector_release(self, eclick, erelease):
        """Calcula a área desenhada e cria a ROI oficial."""
        x1, y1 = eclick.xdata, eclick.ydata
        x2, y2 = erelease.xdata, erelease.ydata
        
        # Evita cliques fora da área da imagem (retornam None)
        if x1 is None or y1 is None or x2 is None or y2 is None:
            return

        # Normalização para o NumPy não dar erro de índice negativo
        xmin, xmax = min(x1, x2), max(x1, x2)
        ymin, ymax = min(y1, y2), max(y1, y2)
        w, h = xmax - xmin, ymax - ymin
        
        # Só cria se não for um clique acidental (área mínima)
        if w > 1 and h > 1:
            self.add_new_roi('rectangle', (xmin, ymin, w, h))
        
        # Após criar, desativamos a ferramenta para voltar ao modo normal de navegação
        self.selector.set_active(False)
        self.app.set_cursor("arrow")
        
    def add_new_roi(self, roi_type, coords, name=None):
        """Cria os dados da ROI, desenha na tela e avisa a UI."""
        if name is None:
            name = f"{roi_type.capitalize()} {len(self.rois) + 1}"
        
        # Configuração visual inicial: Ciano (Ativo)
        patch = None
        if roi_type == 'rectangle':
            x, y, w, h = coords
            patch = Rectangle((x, y), w, h, facecolor='none', 
                              edgecolor='#00ffff', linewidth=1.5, alpha=0.8)
            self.ax.add_patch(patch)

        self.rois[name] = {
            'type': roi_type,
            'coords': coords,
            'is_locked': False,
            'patch': patch,
            'stats_cache': None
        }
        
        # Avisa a AppWindow para criar o item visual (o Widget) na Sidebar
        self.app.add_roi_to_sidebar_list(name)
        self.canvas.draw_idle()

    def select_roi(self, name):
        """Gerencia a seleção visual. Os cálculos reais são feitos pela AppWindow."""
        # Se clicar na que já estava selecionada, deseleciona
        if self.selected_roi_id == name:
            self._set_highlight(self.selected_roi_id, active=False)
            self.selected_roi_id = None
        else:
            # Se havia outra selecionada, tira o destaque dela
            if self.selected_roi_id:
                self._set_highlight(self.selected_roi_id, active=False)
            
            # Seleciona a nova
            self.selected_roi_id = name
            self._set_highlight(name, active=True)
        
        self.canvas.draw_idle()

    def _set_highlight(self, name, active):
        """Muda a espessura e cor da linha baseado no estado."""
        roi = self.rois.get(name)
        if roi and roi['patch']:
            # Linha grossa se estiver selecionada na sidebar
            roi['patch'].set_linewidth(3.0 if active else 1.5)
            # Branco se travada (locked), Ciano se dinâmica
            color = '#ffffff' if roi['is_locked'] else '#00ffff'
            roi['patch'].set_edgecolor(color)

    def toggle_lock(self, name):
        """Trava ou destrava a ROI e atualiza a cor."""
        if name in self.rois:
            roi = self.rois[name]
            roi['is_locked'] = not roi['is_locked']
            
            # Atualiza o feedback visual imediatamente
            self._set_highlight(name, active=(self.selected_roi_id == name))
            self.canvas.draw_idle()
            return roi['is_locked']
        return False

    def delete_roi(self, name):
        """Remove a ROI da memória e apaga o desenho da tela."""
        if name in self.rois:
            roi = self.rois[name]
            
            # Remove o retângulo do Matplotlib
            if roi['patch']:
                roi['patch'].remove()
            
            # Remove do dicionário de memória
            del self.rois[name]
            
            # Se ela estava selecionada, limpamos a seleção
            if self.selected_roi_id == name:
                self.selected_roi_id = None
                
            self.canvas.draw_idle()