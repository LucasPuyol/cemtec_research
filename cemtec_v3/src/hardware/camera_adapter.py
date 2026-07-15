import numpy as np
import time
import logging
import threading
from PyQt6.QtCore import QObject, pyqtSignal

# Configuração de Mock para desenvolvimento sem hardware
ENABLE_MOCK_CAMERA = False

try:
    import fnv.cam
    import fnv
    import fnv.file
except ImportError:
    fnv = None
    logging.warning("SDK 'fnv' não encontrado. Operando em modo MOCK.")

class CameraAdapter(QObject):
    # Sinal opcional caso decida migrar 100% para arquitetura orientada a eventos depois
    frame_ready = pyqtSignal(np.ndarray)
    error_occurred = pyqtSignal(str)

    def __init__(self):
        super().__init__()
        self.camera = None
        self.device_info = None
        self.is_connected = False
        self.is_acquiring = False
        self.is_recording = False
        self.video_writer = None
        
        # Cache de metadados
        self.width = 0
        self.height = 0
        
        # Cache de câmeras para evitar crash no SDK por múltiplas chamadas
        self._finder = None
        self._found_cams = []
        
        # Controles de Concorrência (Thread)
        self._latest_frame = None
        self._frame_lock = threading.Lock()
        self._stream_thread = None

    def connect(self, identity=None):
        print("\n--- INICIANDO CONEXÃO (DEBUG) ---")
        if ENABLE_MOCK_CAMERA or not fnv: return True, "Mock"

        try:
            print("[DEBUG] 1. Instanciando CameraFinder...")
            finder = fnv.cam.CameraFinder()
            
            print("[DEBUG] 2. Chamando finder.find()...")
            cams = finder.find()
            
            if not cams:
                print("[DEBUG] -> Nenhuma câmera achada.")
                return False, "Nenhuma câmera."

            print(f"[DEBUG] 3. Câmeras achadas: {len(cams)}. Criando objeto Camera()...")
            self.camera = fnv.cam.Camera()
            
            print("[DEBUG] 4. Injetando camera_info...")
            self.camera.camera_info = cams[0]
            
            print("[DEBUG] 5. ATENÇÃO: Chamando camera.connect() AGORA...")
            if not self.camera.connect():
                print("[DEBUG] -> Falha no camera.connect() do C++")
                return False, "Falha física."
            
            print("[DEBUG] 6. camera.connect() sobreviveu! Lendo unidades...")
            sup = self.camera.supported_units
            if fnv.Unit.OBJECT_SIGNAL in sup: self.camera.unit = fnv.Unit.OBJECT_SIGNAL
            elif fnv.Unit.COUNTS in sup: self.camera.unit = fnv.Unit.COUNTS
            elif sup: self.camera.unit = sup[0]

            self.is_connected = True
            print("[DEBUG] 7. Conexão concluída com sucesso no Adapter!")
            return True, "Conectado"
            
        except Exception as e:
            print(f"[DEBUG] -> EXCEÇÃO PYTHON: {e}")
            return False, str(e)

    def start_stream(self):
        """Inicia a aquisição de vídeo e a Thread de captura."""
        if ENABLE_MOCK_CAMERA:
            self.is_acquiring = True
            self.acquisition_thread = threading.Thread(target=self._acquisition_loop, daemon=True)
            self.acquisition_thread.start()
            return True

        if not self.is_connected or not self.camera:
            return False

        try:
        
            # Limpa o buffer antigo e avisa o hardware para começar a gerar imagens
            self.camera.flush()
            self.camera.start_acquire()

            self.is_acquiring = True
            self.acquisition_thread = threading.Thread(target=self._acquisition_loop, daemon=True)
            self.acquisition_thread.start()
            return True
        except Exception as e:
            print(f"Erro ao iniciar stream: {e}")
            return False

    def stop_stream(self):
        """Para a Thread e desliga a aquisição do hardware."""
        self.is_acquiring = False
        
        # Espera a Thread terminar de ler o último frame com segurança
        if hasattr(self, 'acquisition_thread') and self.acquisition_thread:
            self.acquisition_thread.join(timeout=1.0)

        # Desliga o motor de hardware da FLIR
        if not ENABLE_MOCK_CAMERA and self.camera:
            try:
                self.camera.end_acquire() 
            except Exception as e:
                print(f"Erro ao parar hardware: {e}")

    def _acquisition_loop(self):
        """MOTOR DA THREAD: Roda em background isolando o hardware da UI."""
        while self.is_acquiring:
            try:
                if ENABLE_MOCK_CAMERA:
                    raw_data = np.random.randint(4000, 12000, (self.height, self.width), dtype=np.uint16)
                    reshaped_frame = raw_data
                    time.sleep(0.033)
                else:
                   if self.camera.grab_frame():
                        
                        self.width = self.camera.width
                        self.height = self.camera.height
                        

                        raw_data = np.array(self.camera.final, copy=True)
                        reshaped_frame = raw_data.reshape((self.height, self.width))
                
                if raw_data is not None:
                    # Atualiza o "balcão" para a AppWindow pegar
                    with self._frame_lock:
                        self._latest_frame = reshaped_frame

            except Exception as e:
                logging.error(f"Erro no loop de aquisição: {e}")
                time.sleep(0.1)

    def get_raw_frame(self):
        """
        Ponte com a AppWindow: O QTimer chama esta função.
        Retorna a cópia do último frame de forma atômica e segura.
        """
        with self._frame_lock:
            if self._latest_frame is not None:
                return self._latest_frame.copy()
        return None

    # --- MÓDULO DE GRAVAÇÃO (.SEQ) ---
    def start_recording(self, filename):
        if not self.is_connected or not self.camera: 
            return False
            
        try:
            if not filename.lower().endswith('.seq') or not filename.lower().endswith('.ats'): 
                filename += '.ats'
                
            if not ENABLE_MOCK_CAMERA:
               
                # Se estivermos em Radiância, a gravação pode ficar esticada ao abrir no Research Studio.
                if self.camera.unit != fnv.Unit.COUNTS:
                    logging.warning("Iniciando gravação .seq fora do modo COUNTS. O arquivo pode apresentar cores distorcidas em outros players.")
                
                # Instancia o gravador C++ oficial da FLIR
                self.video_writer = fnv.file.ImagerFileWriter(filename, self.camera.reduce_objects)
            
            self.is_recording = True
            logging.info(f"Gravação de vídeo iniciada: {filename}")
            return True
        except Exception as e:
            logging.error(f"Erro ao iniciar gravação: {e}")
            return False

    def stop_recording(self):
        self.is_recording = False
        if self.video_writer:
            try: self.video_writer.close()
            except: pass
            self.video_writer = None

    # --- PARÂMETROS DE OBJETO (RADIANÇA) ---
    def get_object_parameters(self):
        if not self.is_connected: return None
        if ENABLE_MOCK_CAMERA: return {'emissivity': 0.95, 'distance': 2.0}
        
        try:
            p = self.camera.object_parameters
            return {
                'emissivity': p.emissivity, 'distance': p.distance,
                'reflected_temp': p.reflected_temp, 'atmospheric_temp': p.atmosphere_temp,
                'relative_humidity': p.relative_humidity, 'transmission': p.atmospheric_transmission
            }
        except: return None

    def set_object_parameters(self, params):
        if not self.is_connected: return False
        try:
            p = self.camera.object_parameters
            if 'emissivity' in params: p.emissivity = float(params['emissivity'])
            if 'distance' in params: p.distance = float(params['distance'])
            self.camera.object_parameters = p
            self.camera.update_frame()
            return True
        except: return False

    # --- CONTROLE DE HARDWARE (X6801SC) ---
    def get_hardware_info(self):
        if not self.is_connected or ENABLE_MOCK_CAMERA: return None
        try:
            ctrl = self.camera.controller
            return {
                'frame_rates': [ctrl.get_frame_rate(i) for i in range(ctrl.number_of_presets)],
                'integration_times': [ctrl.get_integration_time(i) for i in range(ctrl.number_of_presets)],
                'window_sizes': ctrl.window_sizes
            }
        except: return None