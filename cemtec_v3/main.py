import sys
import logging

# =========================================================================
# O SEGREDO DA ESTABILIDADE: ACORDAR O HARDWARE ANTES DA INTERFACE!
# =========================================================================
try:
    import fnv.cam
    print("Iniciando SDK da FLIR e reservando memória do Windows...")
    # Isso tranca o Windows no modo MTA (que a FLIR precisa)
    _dummy_finder = fnv.cam.CameraFinder() 
    print("Memória de hardware alocada com sucesso.")
except ImportError:
    print("Aviso: SDK 'fnv' não encontrado. Operando em modo Mock.")
except Exception as e:
    print(f"Aviso ao inicializar FLIR: {e}")

# =========================================================================
# AGORA SIM, ACORDAMOS A INTERFACE (PYQT6)
# =========================================================================
from PyQt6.QtWidgets import QApplication
from src.ui.app_window import AppWindow

def main():
    app = QApplication(sys.argv)
    
    # Aplica o tema escuro que construímos
    app.setStyle("Fusion")
    
    window = AppWindow()
    window.show()
    
    sys.exit(app.exec())

if __name__ == "__main__":
    main()