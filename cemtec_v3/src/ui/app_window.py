from PyQt6.QtWidgets import (QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
                             QPushButton, QLabel, QFileDialog, QFrame, QGroupBox, 
                             QStatusBar, QMessageBox, QInputDialog)
from PyQt6.QtCore import Qt, QTimer

from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
import numpy as np
import time

# Importações do projeto
from src.ui.widgets import CollapsibleSection, ROIListItem
from src.ui.roi_manager import ROIManager
from src.domain.processing import load_from_csv
from src.hardware.camera_adapter import CameraAdapter

class AppWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("CEMTEC V3 | Thermal Research Studio")
        self.setMinimumSize(1200, 800)
        
        # 1. Motores e Estado Base
        self.camera_adapter = CameraAdapter()
        self.current_frame = None
        self.image_artist = None 
        self.cursor_label = None
        self.bg_cache = None

        # Controle de FPS
        self.fps_last_time = time.time()
        self.fps_counter = 0
        self.current_fps = 0

        self.update_timer = QTimer()
        self.update_timer.timeout.connect(self.stream_update)

        # =========================================================
        # 2. A ORDEM DE INICIALIZAÇÃO CORRETA (Ovo -> Ninho -> Galinha)
        # =========================================================
        
        # Passo A: Cria o terreno (Canvas e Layouts)
        self._setup_core_ui()       
        
        # Passo B: Instancia o Gerente (Ele já vai achar o Canvas pronto)
        self.roi_manager = ROIManager(self) 
        
        # Passo C: Constrói os botões (Eles já vão achar o Gerente pronto)
        self._build_sidebar()       

        self.setStatusBar(QStatusBar())

    def _setup_core_ui(self):
        """Cria apenas a infraestrutura visual básica e o Matplotlib."""
        self.central_widget = QWidget()
        self.setCentralWidget(self.central_widget)
        self.main_layout = QHBoxLayout(self.central_widget)
        self.main_layout.setContentsMargins(10, 10, 10, 10)
        self.main_layout.setSpacing(10)

        # Sidebar Frame (Apenas a caixa vazia por enquanto)
        self.sidebar = QFrame()
        self.sidebar.setFixedWidth(280)
        self.sidebar.setStyleSheet("background-color: #2b2b2b; border-radius: 5px;")
        self.sidebar_layout = QVBoxLayout(self.sidebar)
        self.main_layout.addWidget(self.sidebar)

        # Viewport (Matplotlib) - Nasce ANTES do ROIManager
        self.figure = Figure(facecolor='black')
        self.canvas = FigureCanvas(self.figure)
        self.main_layout.addWidget(self.canvas, stretch=1)

        # ATENÇÃO: O nome aqui é ax_img
        self.ax_img = self.figure.add_subplot(111)

        self.cursor_annotation = self.ax_img.annotate(
            "", xy=(0, 0), xytext=(15, 15), textcoords="offset points",
            bbox=dict(boxstyle="round,pad=0.3", fc="yellow", alpha=0.8),
            animated=True, visible=False, color="black", fontweight='bold'
        )

        self.ax_img.set_axis_off()
        
        self.canvas.mpl_connect("motion_notify_event", self.on_mouse_move)


    def _build_sidebar(self):
        """Constrói as seções da barra lateral."""
        group_style = "QGroupBox { color: #5dade2; font-weight: bold; border: 1px solid #444; margin-top: 15px; padding-top: 10px; } "
        btn_style = "QPushButton { background-color: #3d3d3d; color: white; border: 1px solid #555; padding: 5px; } " \
                    "QPushButton:hover { background-color: #555; }"

        # --- SEÇÃO: ARQUIVOS E HARDWARE ---
        group_io = QGroupBox("📁 ARQUIVOS E HARDWARE")
        group_io.setStyleSheet(group_style)
        layout_io = QVBoxLayout()
        
        self.btn_import = QPushButton("📂 Importar CSV")
        self.btn_export = QPushButton("💾 Exportar CSV")
        self.btn_search_cam = QPushButton("🔍 Conectar Câmera")
        self.btn_snapshot = QPushButton("📸 Snapshot CSV")
        
        for btn in [self.btn_import, self.btn_export, self.btn_search_cam, self.btn_snapshot]:
            btn.setStyleSheet(btn_style)
            btn.setFixedHeight(30)
            layout_io.addWidget(btn)
        
        group_io.setLayout(layout_io)
        self.sidebar_layout.addWidget(group_io)

        # --- SEÇÃO: PROCESSAMENTO ---
        group_proc = QGroupBox("⚙️ PROCESSAMENTO")
        group_proc.setStyleSheet(group_style)
        layout_proc = QVBoxLayout()
        
        self.btn_to_rad = QPushButton("✨ Para Radiância")
        self.btn_to_counts = QPushButton("↩️ Para Counts")
        
        for btn in [self.btn_to_rad, self.btn_to_counts]:
            btn.setStyleSheet(btn_style)
            layout_proc.addWidget(btn)
            
        group_proc.setLayout(layout_proc)
        self.sidebar_layout.addWidget(group_proc)

        # --- SEÇÃO: ROI (ZONAS DE INTERESSE) ---
        self.section_rois = CollapsibleSection("Zonas de Interesse (ROI)")
        self.roi_list_layout = QVBoxLayout()
        self.roi_list_layout.setSpacing(2)
        self.roi_list_layout.setAlignment(Qt.AlignmentFlag.AlignTop)

        self.btn_create_roi = QPushButton("➕ Criar Novo Retângulo")
        self.btn_create_roi.setStyleSheet("""
            QPushButton { background-color: #2e4053; color: #00ffff; border: 1px solid #00ffff; padding: 8px; font-weight: bold; margin-bottom: 5px;}
            QPushButton:hover { background-color: #00ffff; color: #2e4053; }
        """)
        
        self.section_rois.content_layout.addWidget(self.btn_create_roi)
        self.section_rois.content_layout.addLayout(self.roi_list_layout)
        self.sidebar_layout.addWidget(self.section_rois)

        # --- SEÇÃO: MÉTRICAS (CORRIGIDA) ---
        self.section_metrics = CollapsibleSection("MÉTRICAS: GLOBAL")
        metrics_layout = QVBoxLayout()
        
        self.lbl_max = QLabel("Máximo: --")
        self.lbl_min = QLabel("Mínimo: --")
        self.lbl_avg = QLabel("Média: --")
        self.lbl_std = QLabel("DP (σ): --")
        self.lbl_pixels = QLabel("Pixels: --")
        
        for lbl in [self.lbl_max, self.lbl_min, self.lbl_avg, self.lbl_std, self.lbl_pixels]:
            lbl.setStyleSheet("color: white; font-size: 12px; font-family: Consolas; padding: 2px;")
            metrics_layout.addWidget(lbl)
            
        self.section_metrics.content_layout.addLayout(metrics_layout)
        self.sidebar_layout.addWidget(self.section_metrics)

        self.sidebar_layout.addStretch()
        
        # Conexões Gerais
        self.btn_import.clicked.connect(self.handle_import)
        self.btn_export.clicked.connect(self.handle_export)
        self.btn_search_cam.clicked.connect(self.handle_camera_search)
        self.btn_to_rad.clicked.connect(self.convert_to_radiance_action)
        self.btn_to_counts.clicked.connect(self.convert_to_counts_action)
        self.btn_snapshot.clicked.connect(self.capture_snapshot_csv)
        self.btn_create_roi.clicked.connect(self.roi_manager.activate_rect_tool)

    # =========================================================================
    # MÉTODOS DE HARDWARE E STREAM
    # =========================================================================

    def handle_camera_search(self):
        print("\n[UI DEBUG] A. Botão pressionado. Chamando adapter.connect()...")
        success, message = self.camera_adapter.connect()
        
        print(f"[UI DEBUG] B. Retorno do adapter: {success}")
        if success:
            print("[UI DEBUG] C. Chamando adapter.start_stream()...")
            if self.camera_adapter.start_stream():
                print("[UI DEBUG] D. start_stream sobreviveu! Iniciando QTimer da tela...")
                self.update_timer.start(33)
            else:
                print("[UI DEBUG] -> Falha no start_stream.")
    def stream_update(self):
        """Loop principal de processamento em tempo real (Disparado pelo QTimer)."""
        import time # Garantir o import
        try:
            # --- CÁLCULO DE FPS ---
            self.fps_counter += 1
            elapsed = time.time() - self.fps_last_time
            if elapsed >= 1.0:
                self.current_fps = self.fps_counter / elapsed
                self.fps_counter = 0
                self.fps_last_time = time.time()
                self.statusBar().showMessage(f"Stream Ativo | FPS Real: {self.current_fps:.1f}")
            # ----------------------

            raw_matrix = self.camera_adapter.get_raw_frame()
            if raw_matrix is None: return

            from src.domain.data_models import FrameData
            self.current_frame = FrameData(data=raw_matrix)
            display_data = self.current_frame.data

            # =========================================================
            # MOTOR DE RENDERIZAÇÃO (BLITTING PARA ALTA PERFORMANCE)
            # =========================================================
            if self.image_artist is None:
                # FRAME 1: Construção da "tela em branco". A flag animated=True é vital aqui.
                self.image_artist = self.ax_img.imshow(display_data, cmap='inferno', animated=True)
                self.figure.tight_layout(pad=0)
                
                # Força o Matplotlib a desenhar os eixos uma única vez
                self.canvas.draw()
                
                # Salva a "foto" do fundo na memória RAM (O Cache)
                self.bg_cache = self.canvas.copy_from_bbox(self.ax_img.bbox)
            else:
                # FRAMES SEGUINTES: Renderização rápida (Substitui o canvas.draw())
                
                # 1. Limpa a tela restaurando o fundo perfeito do cache
                self.canvas.restore_region(self.bg_cache)
                
                # 2. Atualiza os dados numéricos e limites da matriz
                self.image_artist.set_data(display_data)
                vmin, vmax = np.min(display_data), np.max(display_data)
                if vmin != vmax:
                    self.image_artist.set_clim(vmin=vmin, vmax=vmax)
                
                # 3. Carimba a imagem térmica na tela
                self.ax_img.draw_artist(self.image_artist)
                
                # 4. Carimba as ROIs (retângulos vermelhos) por cima do vídeo
                if hasattr(self, 'roi_manager'):
                    for roi_name, roi_info in self.roi_manager.rois.items():
                        if roi_info.get('patch'):
                            self.ax_img.draw_artist(roi_info['patch'])

                if hasattr(self, 'cursor_annotation') and self.cursor_annotation.get_visible():
                    self.ax_img.draw_artist(self.cursor_annotation)
                
                # 5. Manda tudo para o monitor
                self.canvas.blit(self.ax_img.bbox)
                
                # 6. Força o PyQt a ler os movimentos do usuário
                self.canvas.flush_events()
                
                # 5. Manda tudo para o monitor
                self.canvas.blit(self.ax_img.bbox)
                
                # 6. O SALVADOR DO MOUSE: Força o PyQt a ler os movimentos do usuário
                self.canvas.flush_events()
            # =========================================================

            # --- Lógica de processamento: Global vs ROI ---
            target_data = self.current_frame.data
            title = "MÉTRICAS: GLOBAL"

            if self.roi_manager.selected_roi_id:
                name = self.roi_manager.selected_roi_id
                roi = self.roi_manager.rois[name]
                
                if not roi['is_locked']:
                    # Recorta a matriz para a ROI
                    x, y, w, h = [int(c) for c in roi['coords']]
                    target_data = self.current_frame.data[y:y+h, x:x+w]
                    title = f"MÉTRICAS: {name.upper()}"
                else:
                    # ROI Travada exibe dados congelados
                    self._display_stats(roi['stats_cache'], title=f"MÉTRICAS: {name.upper()} (LOCKED)")
                    return

            stats = {
                'max': np.max(target_data),
                'min': np.min(target_data),
                'avg': np.mean(target_data),
                'std': np.std(target_data),
                'pixels': target_data.size
            }
            self._display_stats(stats, title)

        except Exception as e:
            self.update_timer.stop()
            self.camera_adapter.stop_stream()
            self.statusBar().showMessage("ERRO: Conexão interrompida.")
            from PyQt6.QtWidgets import QMessageBox
            QMessageBox.critical(self, "Erro de Stream", f"A captura falhou:\n{str(e)}")

    # =========================================================================
    # MÉTODOS DE ROI (ZONAS DE INTERESSE)
    # =========================================================================

    def add_roi_to_sidebar_list(self, name):
        """Adiciona dinamicamente um item na lista de ROIs."""
        item_widget = ROIListItem(name)
        
        item_widget.clicked.connect(self.roi_manager.select_roi)
        item_widget.lock_toggled.connect(self.handle_roi_lock)
        # Conexão vitalícia para a lixeira
        item_widget.delete_requested.connect(lambda r_name: self.handle_roi_delete(r_name, item_widget))
        
        self.roi_list_layout.addWidget(item_widget)

    def handle_roi_lock(self, name):
        """Trava o dado da ROI para comparação estática."""
        is_locked = self.roi_manager.toggle_lock(name)
        if is_locked and self.current_frame:
            roi = self.roi_manager.rois[name]
            x, y, w, h = [int(c) for c in roi['coords']]
            data_slice = self.current_frame.data[y:y+h, x:x+w]
            
            roi['stats_cache'] = {
                'max': np.max(data_slice), 'min': np.min(data_slice),
                'avg': np.mean(data_slice), 'std': np.std(data_slice),
                'pixels': data_slice.size
            }

    def handle_roi_delete(self, name, widget):
        """Apaga a ROI do gráfico e remove o item da Sidebar."""
        self.roi_manager.delete_roi(name)
        self.roi_list_layout.removeWidget(widget)
        widget.deleteLater()
        
        # Reseta o painel se a ROI excluída era a selecionada
        if self.roi_manager.selected_roi_id is None:
            self.section_metrics.btn_toggle.setText("▼ MÉTRICAS: GLOBAL")

    # =========================================================================
    # MANIPULAÇÃO DE DADOS, ARQUIVOS E APRESENTAÇÃO
    # =========================================================================

    def _display_stats(self, stats, title):
        """Apresenta os dados formatados na sidebar."""
        self.section_metrics.btn_toggle.setText(f"▼ {title}")
        self.lbl_max.setText(f"Máx: {stats['max']:.2f}")
        self.lbl_min.setText(f"Mín: {stats['min']:.2f}")
        self.lbl_avg.setText(f"Média: {stats['avg']:.2f}")
        self.lbl_std.setText(f"DP (σ): {stats['std']:.2f}")
        self.lbl_pixels.setText(f"Pixels: {stats.get('pixels', '--'):,}")

    def _update_plot(self, frame):
        self.ax_img.clear()
        self.ax_img.set_axis_off()
        self.figure.subplots_adjust(left=0, right=1, top=1, bottom=0)
        
        self.image_artist = self.ax_img.imshow(
            frame.data, cmap='inferno', aspect='equal', interpolation='nearest'
        )
        
        # Tooltip para exibir valor sobre o mouse
        self.cursor_label = self.ax_img.annotate(
            "", xy=(0, 0), xytext=(15, 15), textcoords="offset points",
            bbox=dict(boxstyle="round,pad=0.3", fc="black", alpha=0.7),
            color="white", fontsize=10, zorder=10
        )
        self.cursor_label.set_visible(False)
        self.canvas.draw()

    def set_cursor(self, cursor_type):
        """Altera o cursor entre Seta e Cruz de desenho."""
        if cursor_type == "crosshair":
            self.setCursor(Qt.CursorShape.CrossCursor)
        else:
            self.setCursor(Qt.CursorShape.ArrowCursor)

    def on_mouse_move(self, event):
        """Atualiza a posição e os dados do cursor (Sem causar lag)."""
        # Se o mouse saiu do gráfico ou não há dados, esconde o cursor
        if not event.inaxes == self.ax_img or not hasattr(self, 'current_frame') or self.current_frame is None:
            if hasattr(self, 'cursor_annotation') and self.cursor_annotation.get_visible():
                self.cursor_annotation.set_visible(False)
            return

        # Pega as coordenadas inteiras da matriz
        x, y = int(event.xdata), int(event.ydata)
        
        # Proteção para não dar erro se o mouse sair da borda exata da imagem
        h, w = self.current_frame.data.shape
        if 0 <= x < w and 0 <= y < h:
            valor = self.current_frame.data[y, x]
            
            # Atualiza o texto e a posição da etiqueta
            # (Você pode mudar o formatador .1f para .2f dependendo da sua unidade)
            self.cursor_annotation.set_text(f"{valor:.1f}")
            self.cursor_annotation.xy = (event.xdata, event.ydata)
            self.cursor_annotation.set_visible(True)

    def force_metrics_update(self):
        """Força o cálculo e atualização das métricas para imagens estáticas (CSV)."""
        if not self.current_frame:
            return

        target_data = self.current_frame.data
        title = "MÉTRICAS: GLOBAL"

        # Verifica se há uma ROI selecionada na Sidebar
        if self.roi_manager.selected_roi_id:
            name = self.roi_manager.selected_roi_id
            roi = self.roi_manager.rois[name]
            
            if not roi['is_locked']:
                x, y, w, h = [int(c) for c in roi['coords']]
                target_data = self.current_frame.data[y:y+h, x:x+w]
                title = f"MÉTRICAS: {name.upper()}"
            else:
                self._display_stats(roi['stats_cache'], title=f"MÉTRICAS: {name.upper()} (LOCKED)")
                return

        # Calcula e exibe
        stats = {
            'max': np.max(target_data),
            'min': np.min(target_data),
            'avg': np.mean(target_data),
            'std': np.std(target_data),
            'pixels': target_data.size
        }
        self._display_stats(stats, title)

    # --- FUNÇÕES DE IMPORT/EXPORT E CONVERSÃO ---

    def handle_import(self):
        file_path, _ = QFileDialog.getOpenFileName(self, "Abrir Matriz", "", "CSV Files (*.csv)")
        if file_path:
            items = ["COUNTS", "RADIANCE", "TEMPERATURE"]
            unit, ok = QInputDialog.getItem(self, "Unidade do Arquivo", 
                                            "Selecione a unidade dos dados importados:", items, 0, False)
            if ok and unit:
                self.current_frame = load_from_csv(file_path)
                self.current_frame.unit = unit
                self._update_plot(self.current_frame)
                self.force_metrics_update()

                self.statusBar().showMessage(f"Importado: {unit}")
                
    def capture_snapshot_csv(self):
        if self.current_frame is None: return
        data_to_save = self.current_frame.data.copy()
        unit = self.current_frame.unit
        file_path, _ = QFileDialog.getSaveFileName(
            self, "Salvar Snapshot CSV", f"snapshot_{unit.lower()}_{int(time.time())}.csv", "CSV Files (*.csv)"
        )
        if file_path:
            try:
                np.savetxt(file_path, data_to_save, delimiter=",")
                self.statusBar().showMessage(f"Snapshot salvo: {file_path}")
            except Exception as e:
                QMessageBox.critical(self, "Erro", f"Falha ao salvar CSV: {e}")

    def handle_export(self):
        if self.current_frame is None: return
        file_path, _ = QFileDialog.getSaveFileName(
            self, "Exportar Matriz", f"export_{self.current_frame.unit.lower()}.csv", "CSV Files (*.csv)"
        )
        if file_path:
            try:
                np.savetxt(file_path, self.current_frame.data, delimiter=",")
                self.statusBar().showMessage(f"Salvo com sucesso em: {file_path}")
            except Exception as e:
                QMessageBox.critical(self, "Erro na Exportação", f"Falha ao salvar: {e}")

    def convert_to_radiance_action(self):
        if self.current_frame and self.current_frame.convert_to_radiance():
            self._update_plot(self.current_frame)
            self.statusBar().showMessage("Matriz convertida para RADIANCE.")
            self.force_metrics_update()
        else:
            QMessageBox.warning(self, "Aviso", "Não é possível converter (ou falta dado).")

    def convert_to_counts_action(self):
        if self.current_frame and self.current_frame.convert_to_counts():
            self._update_plot(self.current_frame)
            self.statusBar().showMessage("Matriz convertida para COUNTS.")
            self.force_metrics_update()
        else:
            QMessageBox.warning(self, "Aviso", "Não é possível converter (ou falta dado).")