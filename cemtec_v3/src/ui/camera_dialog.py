from PyQt6.QtWidgets import QDialog, QVBoxLayout, QListWidget, QPushButton, QLabel, QHBoxLayout
from PyQt6.QtCore import QTimer

# A QThread (CameraScannerWorker) foi COMPLETAMENTE removida.

class CameraSelectionDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Gerenciador de Dispositivos FLIR")
        self.setFixedSize(400, 300)
        self.selected_device = None

        # Pega o adaptador oficial da AppWindow (Thread Principal)
        self.adapter = parent.camera_adapter 

        layout = QVBoxLayout(self)
        self.label = QLabel("Buscando dispositivos disponíveis...")
        layout.addWidget(self.label)

        self.list_widget = QListWidget()
        self.list_widget.itemSelectionChanged.connect(self._on_selection_changed)
        layout.addWidget(self.list_widget)

        btn_layout = QHBoxLayout()
        self.btn_connect = QPushButton("Conectar")
        self.btn_connect.setEnabled(False) 
        self.btn_connect.clicked.connect(self.accept)
        
        self.btn_cancel = QPushButton("Cancelar")
        self.btn_cancel.clicked.connect(self.reject)

        btn_layout.addWidget(self.btn_cancel)
        btn_layout.addWidget(self.btn_connect)
        layout.addLayout(btn_layout)

        # O TRUQUE: Em vez de usar Thread, usamos um QTimer de 100ms.
        # Isso permite que a janela "desenhe" na tela primeiro (mostrando a mensagem "Buscando..."),
        # e logo em seguida execute a busca de forma segura na mesma Thread.
        QTimer.singleShot(100, self._scan_cameras_safely)

    def _scan_cameras_safely(self):
        """Executa a busca na Thread Principal. É à prova de falhas para C++."""
        self.label.setText("Buscando hardware... Por favor, aguarde.")
        
        # Força o Windows a renderizar a frase acima antes do processador ser ocupado
        from PyQt6.QtWidgets import QApplication
        QApplication.processEvents() 
        
        # Faz a busca real. Tudo acontece no mesmo ambiente de memória.
        devices = self.adapter.discover_cameras()
        
        for dev in devices:
            self.list_widget.addItem(dev)
            
        if self.list_widget.count() > 0:
            self.label.setText(f"{self.list_widget.count()} dispositivo(s) encontrado(s):")
        else:
            self.label.setText("Nenhuma câmera encontrada. Verifique o cabo USB.")

    def _on_selection_changed(self):
        self.selected_device = self.list_widget.currentItem().text()
        self.btn_connect.setEnabled(True)
        self.btn_connect.setStyleSheet("background-color: #2e7d32; color: white; font-weight: bold;")