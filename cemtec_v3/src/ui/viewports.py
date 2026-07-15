import matplotlib.pyplot as plt
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure

class ThermalView(FigureCanvas):
    def __init__(self):
        # Criamos a figura com fundo escuro para destacar a térmica
        self.fig = Figure(facecolor='black')
        self.ax = self.fig.add_subplot(111)
        
        # Removemos margens e eixos para maximizar a imagem
        self.fig.subplots_adjust(left=0, right=1, top=1, bottom=0)
        self.ax.axis('off')
        
        super().__init__(self.fig)
        
        self.image_artist = None

    def update_view(self, matrix, colormap='inferno'):
        """Resgata a lógica de alta performance do seu V2."""
        if self.image_artist is None:
            # Primeira renderização (Cria o artista)
            self.image_artist = self.ax.imshow(
                matrix, 
                cmap=colormap, 
                origin='upper', 
                interpolation='nearest' # Mantém a nitidez do sinal digital
            )
            self.draw()
        else:
            # Atualização rápida (Igual ao seu V2)
            self.image_artist.set_data(matrix)
            # Auto-ajuste de contraste
            self.image_artist.set_clim(vmin=matrix.min(), vmax=matrix.max())
            self.draw_idle() # Redesenha apenas quando o sistema estiver ocioso (mais leve)import matplotlib.pyplot as plt
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure

class ThermalView(FigureCanvas):
    def __init__(self):
        # Criamos a figura com fundo escuro para destacar a térmica
        self.fig = Figure(facecolor='black')
        self.ax = self.fig.add_subplot(111)
        
        # Removemos margens e eixos para maximizar a imagem
        self.fig.subplots_adjust(left=0, right=1, top=1, bottom=0)
        self.ax.axis('off')
        
        super().__init__(self.fig)
        
        self.image_artist = None

    def update_view(self, matrix, colormap='inferno'):
        """Resgata a lógica de alta performance do seu V2."""
        if self.image_artist is None:
            # Primeira renderização (Cria o artista)
            self.image_artist = self.ax.imshow(
                matrix, 
                cmap=colormap, 
                origin='upper', 
                interpolation='nearest' # Mantém a nitidez do sinal digital
            )
            self.draw()
        else:
            # Atualização rápida (Igual ao seu V2)
            self.image_artist.set_data(matrix)
            # Auto-ajuste de contraste
            self.image_artist.set_clim(vmin=matrix.min(), vmax=matrix.max())
            self.draw_idle() # Redesenha apenas quando o sistema estiver ocioso (mais leve)