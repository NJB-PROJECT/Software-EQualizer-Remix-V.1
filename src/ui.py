from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QSlider, QLabel, QFileDialog, QComboBox, QGroupBox,
    QFrame
)
from PyQt6.QtCore import Qt, QTimer, pyqtSlot
from PyQt6.QtGui import QIcon, QColor, QPalette, QPainter, QLinearGradient, QBrush

import sys
import os

# Cyberpunk Stylesheet
STYLESHEET = """
QMainWindow {
    background-color: #0d0d0d;
    color: #00ffcc;
}

QLabel {
    color: #00ffcc;
    font-family: 'Segoe UI', sans-serif;
    font-weight: bold;
}

QGroupBox {
    border: 1px solid #333;
    border-radius: 5px;
    margin-top: 10px;
    color: #ff00ff;
    font-size: 14px;
}

QGroupBox::title {
    subcontrol-origin: margin;
    subcontrol-position: top center;
    padding: 0 3px;
}

QPushButton {
    background-color: #1a1a1a;
    border: 1px solid #00ffcc;
    color: #00ffcc;
    padding: 8px;
    border-radius: 4px;
    font-weight: bold;
}

QPushButton:hover {
    background-color: #00ffcc;
    color: #000;
}

QPushButton:pressed {
    background-color: #00ccaa;
}

QSlider::groove:vertical {
    background: #333;
    width: 6px;
    border-radius: 3px;
}

QSlider::handle:vertical {
    background: #ff00ff;
    border: 1px solid #ff00ff;
    height: 14px;
    width: 14px;
    margin: 0 -4px;
    border-radius: 7px;
}

QSlider::add-page:vertical {
    background: #333;
}

QSlider::sub-page:vertical {
    background: #ff00ff; /* The part below the handle */
    border-radius: 3px;
}

/* Horizontal Slider (Volume) */
QSlider::groove:horizontal {
    background: #333;
    height: 6px;
    border-radius: 3px;
}

QSlider::handle:horizontal {
    background: #00ffcc;
    width: 14px;
    height: 14px;
    margin: -4px 0;
    border-radius: 7px;
}

QSlider::sub-page:horizontal {
    background: #00ffcc;
}

QComboBox {
    background-color: #1a1a1a;
    color: #00ffcc;
    border: 1px solid #00ffcc;
    padding: 5px;
    border-radius: 3px;
}

QComboBox QAbstractItemView {
    background-color: #1a1a1a;
    color: #00ffcc;
    selection-background-color: #00ffcc;
    selection-color: black;
}
"""

class EQSlider(QWidget):
    def __init__(self, band_freq, parent=None):
        super().__init__(parent)
        self.freq = band_freq
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout()
        layout.setContentsMargins(2, 2, 2, 2)

        # Slider
        self.slider = QSlider(Qt.Orientation.Vertical)
        self.slider.setRange(-120, 120) # -12.0 to +12.0 dB (scaled by 10)
        self.slider.setValue(0)
        self.slider.setTickPosition(QSlider.TickPosition.TicksBothSides)
        self.slider.setTickInterval(30) # 3dB

        # Label
        freq_str = f"{self.freq}" if self.freq < 1000 else f"{self.freq/1000:.0f}k"
        self.label = QLabel(freq_str)
        self.label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        # Value Label
        self.val_label = QLabel("0")
        self.val_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.val_label.setStyleSheet("color: #888; font-size: 10px;")

        self.slider.valueChanged.connect(self.update_val_label)

        layout.addWidget(self.val_label)
        layout.addWidget(self.slider)
        layout.addWidget(self.label)
        self.setLayout(layout)

    def update_val_label(self, value):
        db = value / 10.0
        self.val_label.setText(f"{db:+.1f}")

    def value(self):
        return self.slider.value() / 10.0

    def setValue(self, db):
        self.slider.setValue(int(db * 10))


class VisualizerWidget(QWidget):
    def __init__(self, audio_engine):
        super().__init__()
        self.engine = audio_engine
        self.bars = 60
        self.data = [0.0] * self.bars

        self.timer = QTimer()
        self.timer.setInterval(33) # ~30 FPS
        self.timer.timeout.connect(self.update_data)
        self.timer.start()

        self.setMinimumHeight(150)

    def update_data(self):
        if self.engine and hasattr(self.engine, 'get_spectrum'):
            # Safely get data
            new_data = self.engine.get_spectrum()
            if new_data is not None and len(new_data) > 0:
                self.data = new_data
        self.update() # Trigger paintEvent

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        # Black Background
        painter.fillRect(self.rect(), QColor("#000000"))

        w = self.width()
        h = self.height()

        if len(self.data) == 0:
            return

        bar_width = w / len(self.data)
        gap = 1

        # Create Gradient Brush
        gradient = QLinearGradient(0, h, 0, 0) # From bottom to top
        gradient.setColorAt(0.0, QColor(0, 255, 0))   # Green
        gradient.setColorAt(0.5, QColor(255, 255, 0)) # Yellow
        gradient.setColorAt(1.0, QColor(255, 0, 0))   # Red

        painter.setBrush(QBrush(gradient))
        painter.setPen(Qt.PenStyle.NoPen)

        for i, value in enumerate(self.data):
            # value is 0.0 to 1.0
            bar_height = value * h
            x = i * bar_width
            y = h - bar_height

            # Draw Bar
            if bar_width > gap:
                painter.drawRect(int(x), int(y), int(bar_width - gap), int(bar_height))
            else:
                 painter.drawRect(int(x), int(y), int(bar_width), int(bar_height))


class MainWindow(QMainWindow):
    def __init__(self, audio_engine):
        super().__init__()
        self.engine = audio_engine
        self.setWindowTitle("CyberEQ Player")
        self.resize(1000, 700)

        # Apply Style
        self.setStyleSheet(STYLESHEET)

        # Main Layout
        main_widget = QWidget()
        self.setCentralWidget(main_widget)
        self.layout = QVBoxLayout(main_widget)

        # 1. Visualizer Area
        self.vis_group = QGroupBox("Spectrum Analyzer")
        self.vis_layout = QVBoxLayout(self.vis_group)
        self.visualizer = VisualizerWidget(self.engine)
        self.vis_layout.addWidget(self.visualizer)

        self.layout.addWidget(self.vis_group, stretch=2)

        # 2. Controls Area
        controls_layout = QHBoxLayout()

        # 2a. EQ Sliders
        self.eq_group = QGroupBox("Equalizer (10-Band)")
        self.eq_layout = QHBoxLayout(self.eq_group)
        self.eq_sliders = []
        for band in self.engine.bands:
            slider_widget = EQSlider(band)
            slider_widget.slider.valueChanged.connect(self.update_eq)
            self.eq_layout.addWidget(slider_widget)
            self.eq_sliders.append(slider_widget)

        controls_layout.addWidget(self.eq_group, stretch=3)

        # 2b. Right Panel (Volume, Preamp, Presets)
        right_panel = QWidget()
        right_layout = QVBoxLayout(right_panel)

        # Preamp
        preamp_group = QGroupBox("Pre-Amp")
        preamp_layout = QVBoxLayout(preamp_group)
        self.preamp_slider = QSlider(Qt.Orientation.Horizontal)
        self.preamp_slider.setRange(-120, 120)
        self.preamp_slider.setValue(0)
        self.preamp_slider.valueChanged.connect(self.update_preamp)
        preamp_layout.addWidget(self.preamp_slider)
        right_layout.addWidget(preamp_group)

        # Presets
        preset_group = QGroupBox("Presets")
        preset_layout = QVBoxLayout(preset_group)
        self.preset_combo = QComboBox()
        self.preset_combo.addItems(["Flat", "Rock", "Pop", "Jazz", "Classical", "Bass Boost", "Vocal Boost"])
        self.preset_combo.currentTextChanged.connect(self.apply_preset)
        preset_layout.addWidget(self.preset_combo)
        right_layout.addWidget(preset_group)

        # Playback Controls
        play_group = QGroupBox("Controls")
        play_layout = QVBoxLayout(play_group)

        btn_layout = QHBoxLayout()
        self.btn_open = QPushButton("OPEN")
        self.btn_play = QPushButton("PLAY")
        self.btn_pause = QPushButton("PAUSE")
        self.btn_stop = QPushButton("STOP")

        self.btn_open.clicked.connect(self.open_file)
        self.btn_play.clicked.connect(self.play_audio)
        self.btn_pause.clicked.connect(self.pause_audio)
        self.btn_stop.clicked.connect(self.stop_audio)

        btn_layout.addWidget(self.btn_open)
        btn_layout.addWidget(self.btn_play)
        btn_layout.addWidget(self.btn_pause)
        btn_layout.addWidget(self.btn_stop)
        play_layout.addLayout(btn_layout)

        right_layout.addWidget(play_group)

        controls_layout.addWidget(right_panel, stretch=1)
        self.layout.addLayout(controls_layout, stretch=3)

        # Initialize
        self.apply_preset("Flat")

    def update_eq(self):
        for i, slider_widget in enumerate(self.eq_sliders):
            db = slider_widget.value()
            self.engine.update_filter(i, db)

    def update_preamp(self):
        db = self.preamp_slider.value() / 10.0
        self.engine.set_preamp(db)

    def apply_preset(self, name):
        # Define Presets
        presets = {
            "Flat": [0]*10,
            "Rock": [4, 3, 2, 1, -1, -1, 1, 2, 3, 4],
            "Pop": [-1, -1, 0, 2, 4, 4, 2, 0, -1, -2],
            "Jazz": [2, 2, 0, 2, -2, -2, 0, 2, 3, 3],
            "Classical": [4, 3, 2, 2, -2, -2, 0, 2, 3, 3], # Adjusted
            "Bass Boost": [6, 5, 4, 2, 0, 0, 0, 0, 0, 0],
            "Vocal Boost": [-2, -2, -1, 1, 4, 5, 4, 2, 0, -1]
        }

        values = presets.get(name, [0]*10)

        # Block signals to prevent 10 separate updates
        for slider in self.eq_sliders:
            slider.slider.blockSignals(True)

        for i, val in enumerate(values):
            if i < len(self.eq_sliders):
                self.eq_sliders[i].setValue(val)

        for slider in self.eq_sliders:
            slider.slider.blockSignals(False)

        # Update engine
        for i, val in enumerate(values):
            self.engine.update_filter(i, val)

    def open_file(self):
        file_name, _ = QFileDialog.getOpenFileName(self, "Open Audio File", "", "Audio Files (*.mp3 *.wav *.mp4 *.ogg *.flac)")
        if file_name:
            if self.engine.load_file(file_name):
                self.statusBar().showMessage(f"Loaded: {os.path.basename(file_name)}")
                self.play_audio()
            else:
                self.statusBar().showMessage("Failed to load file.")

    def play_audio(self):
        self.engine.play()
        self.statusBar().showMessage("Playing...")

    def pause_audio(self):
        self.engine.pause()
        self.statusBar().showMessage("Paused")

    def stop_audio(self):
        self.engine.stop()
        self.statusBar().showMessage("Stopped")

if __name__ == "__main__":
    # Dummy engine for testing UI
    class DummyEngine:
        bands = [31, 62, 125, 250, 500, 1000, 2000, 4000, 8000, 16000]
        def update_filter(self, i, db): print(f"Filter {i} -> {db}dB")
        def set_preamp(self, db): print(f"Preamp -> {db}dB")
        def load_file(self, f): return True
        def play(self): pass
        def pause(self): pass
        def stop(self): pass

    app = QApplication(sys.argv)
    window = MainWindow(DummyEngine())
    window.show()
    sys.exit(app.exec())
