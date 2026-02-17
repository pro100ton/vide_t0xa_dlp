import sys
import os
import threading
import yt_dlp
from PyQt6.QtWidgets import (
    QApplication, QWidget, QLabel, QLineEdit, QPushButton,
    QProgressBar, QFileDialog, QHBoxLayout, QVBoxLayout, QMessageBox,
    QComboBox, QCheckBox
)
from PyQt6.QtCore import Qt, pyqtSignal, QObject


class Signals(QObject):
    progress = pyqtSignal(float, str)
    finished = pyqtSignal(str)
    error = pyqtSignal(str)


class DownloaderApp(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("yt-dlp Downloader")
        self.setMinimumWidth(520)
        self.output_dir = os.path.expanduser("~/Downloads")
        self.signals = Signals()
        self.signals.progress.connect(self._on_progress)
        self.signals.finished.connect(self._on_finished)
        self.signals.error.connect(self._on_error)
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(10)
        layout.setContentsMargins(16, 16, 16, 16)

        # URL row
        url_row = QHBoxLayout()
        url_row.addWidget(QLabel("Video URL:"))
        self.url_input = QLineEdit()
        self.url_input.setPlaceholderText("https://...")
        self.url_input.returnPressed.connect(self.start_download)
        url_row.addWidget(self.url_input)
        layout.addLayout(url_row)

        # Directory row
        dir_row = QHBoxLayout()
        dir_row.addWidget(QLabel("Save to:"))
        self.dir_input = QLineEdit(self.output_dir)
        self.dir_input.setReadOnly(True)
        dir_row.addWidget(self.dir_input)
        browse_btn = QPushButton("Browse")
        browse_btn.clicked.connect(self.choose_dir)
        dir_row.addWidget(browse_btn)
        layout.addLayout(dir_row)

        # Cookies row
        cookies_row = QHBoxLayout()
        self.cookies_check = QCheckBox("Use cookies from browser:")
        cookies_row.addWidget(self.cookies_check)
        self.browser_combo = QComboBox()
        self.browser_combo.addItems(["chrome", "firefox", "safari", "edge", "chromium", "brave"])
        self.browser_combo.setEnabled(False)
        self.cookies_check.toggled.connect(self.browser_combo.setEnabled)
        cookies_row.addWidget(self.browser_combo)
        cookies_row.addStretch()
        layout.addLayout(cookies_row)

        # Download button
        self.dl_btn = QPushButton("Download")
        self.dl_btn.setFixedHeight(36)
        self.dl_btn.setStyleSheet("background-color: #4CAF50; color: white; font-weight: bold;")
        self.dl_btn.clicked.connect(self.start_download)
        layout.addWidget(self.dl_btn)

        # Progress bar
        self.progress = QProgressBar()
        self.progress.setValue(0)
        layout.addWidget(self.progress)

        # Status label
        self.status_label = QLabel("Ready")
        self.status_label.setAlignment(Qt.AlignmentFlag.AlignLeft)
        self.status_label.setWordWrap(True)
        layout.addWidget(self.status_label)

    def choose_dir(self):
        chosen = QFileDialog.getExistingDirectory(self, "Select folder", self.dir_input.text())
        if chosen:
            self.dir_input.setText(chosen)

    def start_download(self):
        url = self.url_input.text().strip()
        if not url:
            QMessageBox.warning(self, "No URL", "Please enter a video URL.")
            return
        self.dl_btn.setEnabled(False)
        self.progress.setValue(0)
        self.status_label.setText("Starting download...")
        threading.Thread(target=self._download, args=(url,), daemon=True).start()

    def _download(self, url):
        def hook(d):
            if d["status"] == "downloading":
                total = d.get("total_bytes") or d.get("total_bytes_estimate")
                downloaded = d.get("downloaded_bytes", 0)
                pct = (downloaded / total * 100) if total else 0
                speed = d.get("_speed_str", "")
                eta = d.get("_eta_str", "")
                info = "  ".join(filter(None, [f"{pct:.1f}%", speed, f"ETA {eta}" if eta else ""]))
                self.signals.progress.emit(pct, info)
            elif d["status"] == "finished":
                self.signals.progress.emit(100, "Processing file...")

        opts = {
            "outtmpl": os.path.join(self.dir_input.text(), "%(title)s.%(ext)s"),
            "progress_hooks": [hook],
            "quiet": True,
            "no_warnings": True,
        }
        if self.cookies_check.isChecked():
            opts["cookiesfrombrowser"] = (self.browser_combo.currentText(),)
        try:
            with yt_dlp.YoutubeDL(opts) as ydl:
                ydl.download([url])
            self.signals.finished.emit(self.dir_input.text())
        except Exception as e:
            self.signals.error.emit(str(e))

    def _on_progress(self, pct, info):
        self.progress.setValue(int(pct))
        self.status_label.setText(info)

    def _on_finished(self, folder):
        self.progress.setValue(100)
        self.status_label.setText(f"Done! Saved to: {folder}")
        self.dl_btn.setEnabled(True)

    def _on_error(self, msg):
        self.progress.setValue(0)
        self.status_label.setText(f"Error: {msg}")
        self.dl_btn.setEnabled(True)
        QMessageBox.critical(self, "Download failed", msg)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = DownloaderApp()
    window.show()
    sys.exit(app.exec())
