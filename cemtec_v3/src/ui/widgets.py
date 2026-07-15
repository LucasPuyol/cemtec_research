from PyQt6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel, QFrame
from PyQt6.QtCore import Qt, pyqtSignal

class CollapsibleSection(QWidget):
    """Widget customizado para criar seções retráteis estilo VSCode na Sidebar."""
    def __init__(self, title, parent=None):
        super().__init__(parent)
        
        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(0, 0, 0, 0)
        self.layout.setSpacing(0)

        # O Botão que serve como Cabeçalho
        self.btn_toggle = QPushButton(f"▼ {title}")
        self.btn_toggle.setCheckable(True)
        self.btn_toggle.setChecked(True)
        self.btn_toggle.setStyleSheet("""
            QPushButton {
                background-color: #333;
                color: #5dade2;
                text-align: left;
                font-weight: bold;
                border: none;
                padding: 5px;
            }
            QPushButton:hover { background-color: #444; }
        """)
        
        # A "caixa" onde os itens de dentro vão ficar
        self.content_area = QFrame()
        self.content_layout = QVBoxLayout(self.content_area)
        self.content_layout.setContentsMargins(5, 5, 5, 5)
        
        self.layout.addWidget(self.btn_toggle)
        self.layout.addWidget(self.content_area)

        # Conecta o clique do botão à função de esconder/mostrar
        self.btn_toggle.toggled.connect(self.on_toggle)

    def on_toggle(self, checked):
        # Muda a setinha e a visibilidade
        self.btn_toggle.setText(f"{'▼' if checked else '▶'} {self.btn_toggle.text()[2:]}")
        self.content_area.setVisible(checked)


class ROIListItem(QWidget):
    """Representa uma única ROI na lista da Sidebar."""
    
    # Sinais vitais que a AppWindow vai "escutar"
    clicked = pyqtSignal(str)
    lock_toggled = pyqtSignal(str)
    delete_requested = pyqtSignal(str) # Preparando o terreno para exclusão

    def __init__(self, name):
        super().__init__()
        self.roi_name = name
        self.is_locked = False
        
        layout = QHBoxLayout(self)
        layout.setContentsMargins(5, 2, 5, 2)
        
        # Nome da ROI (Clicável)
        self.lbl_name = QLabel(name)
        self.lbl_name.setStyleSheet("color: white; font-weight: bold;")
        self.lbl_name.setCursor(Qt.CursorShape.PointingHandCursor)
        
        # Botão de Travar (Cadeado)
        self.btn_lock = QPushButton("🔓")
        self.btn_lock.setFixedWidth(25)
        self.btn_lock.setStyleSheet("background: transparent; border: none; color: white;")
        
        # Botão de Excluir (Lixeira)
        self.btn_delete = QPushButton("❌")
        self.btn_delete.setFixedWidth(25)
        self.btn_delete.setStyleSheet("background: transparent; border: none; color: #ff4444;")
        
        layout.addWidget(self.lbl_name)
        layout.addStretch() # Empurra os botões para a direita
        layout.addWidget(self.btn_lock)
        layout.addWidget(self.btn_delete)
        
        # Eventos (O gatilho dos Sinais)
        self.lbl_name.mousePressEvent = self._on_label_clicked
        self.btn_lock.clicked.connect(self._on_lock_clicked)
        self.btn_delete.clicked.connect(lambda: self.delete_requested.emit(self.roi_name))

    def _on_label_clicked(self, event):
        """Dispara quando o usuário clica no nome da ROI."""
        self.clicked.emit(self.roi_name)

    def _on_lock_clicked(self):
        """Alterna o visual do cadeado e avisa a AppWindow."""
        self.is_locked = not self.is_locked
        self.btn_lock.setText("🔒" if self.is_locked else "🔓")
        self.lock_toggled.emit(self.roi_name)