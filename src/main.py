import sys
from PyQt6.QtWidgets import QApplication
from ui import MainWindow
from audio_engine import AudioEngine

def main():
    app = QApplication(sys.argv)
    app.setStyle('Fusion') # Good base for dark themes

    # Initialize Audio Engine
    engine = AudioEngine()

    # Initialize Main Window
    window = MainWindow(engine)
    window.show()

    # Run Event Loop
    exit_code = app.exec()

    # Cleanup
    engine.stop()
    sys.exit(exit_code)

if __name__ == "__main__":
    main()
