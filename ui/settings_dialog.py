"""Settings dialog."""
from __future__ import annotations

from pathlib import Path

from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
)

from config.settings import VALID_QUALITIES, Settings
from core.audio_converter import ffmpeg_version, find_ffmpeg


class SettingsDialog(QDialog):
    def __init__(self, settings: Settings, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Settings")
        self.setMinimumWidth(520)
        self.settings = settings
        self._resolved_ffmpeg = find_ffmpeg(settings.ffmpeg_path)

        layout = QVBoxLayout(self)
        form = QFormLayout()
        form.setSpacing(12)

        self.quality_combo = QComboBox()
        for quality in VALID_QUALITIES:
            self.quality_combo.addItem(f"{quality} kbps", quality)
        index = self.quality_combo.findData(settings.normalize_quality(settings.quality))
        self.quality_combo.setCurrentIndex(max(0, index))
        form.addRow("Audio Quality (MP3)", self.quality_combo)

        self.format_label = QLabel("MP3 (fixed)")
        self.format_label.setObjectName("hint")
        form.addRow("Output Format", self.format_label)

        output_row = QHBoxLayout()
        self.output_edit = QLineEdit(settings.output_dir)
        output_button = QPushButton("Browse...")
        output_button.clicked.connect(self._pick_output)
        output_row.addWidget(self.output_edit, 1)
        output_row.addWidget(output_button)
        form.addRow("Output Folder", output_row)

        ffmpeg_row = QHBoxLayout()
        self.ffmpeg_edit = QLineEdit(settings.ffmpeg_path)
        ffmpeg_button = QPushButton("Browse...")
        ffmpeg_button.clicked.connect(self._pick_ffmpeg)
        auto_button = QPushButton("Auto detect")
        auto_button.clicked.connect(self._auto_detect)
        ffmpeg_row.addWidget(self.ffmpeg_edit, 1)
        ffmpeg_row.addWidget(auto_button)
        ffmpeg_row.addWidget(ffmpeg_button)
        form.addRow("FFmpeg Path", ffmpeg_row)

        self.ffmpeg_status = QLabel()
        self._update_ffmpeg_status()
        form.addRow("", self.ffmpeg_status)

        self.notify_check = QCheckBox("แสดง Notification เมื่อดาวน์โหลดเสร็จ")
        self.notify_check.setChecked(bool(settings.notifications))
        form.addRow("", self.notify_check)

        self.mode_label = QLabel(
            "การดาวน์โหลดทีละรายการเปิดใช้งานเสมอ เพื่อควบคุมการใช้ทรัพยากร"
        )
        self.mode_label.setObjectName("hint")
        form.addRow("", self.mode_label)
        layout.addLayout(form)

        buttons = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def _pick_output(self) -> None:
        path = QFileDialog.getExistingDirectory(
            self, "เลือกโฟลเดอร์จัดเก็บ MP3", self.output_edit.text()
        )
        if path:
            self.output_edit.setText(path)

    def _pick_ffmpeg(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self, "เลือก ffmpeg.exe", "", "FFmpeg (ffmpeg.exe);;All Files (*)"
        )
        if path:
            self.ffmpeg_edit.setText(path)
            self._resolved_ffmpeg = find_ffmpeg(path)
            self._update_ffmpeg_status()

    def _auto_detect(self) -> None:
        found = find_ffmpeg()
        self.ffmpeg_edit.setText(found)
        self._resolved_ffmpeg = found
        self._update_ffmpeg_status()

    def _update_ffmpeg_status(self) -> None:
        if self._resolved_ffmpeg:
            version = ffmpeg_version(self._resolved_ffmpeg)
            self.ffmpeg_status.setObjectName("badgeOk")
            self.ffmpeg_status.setText(f"✓ พบ FFmpeg: {version[:70]}")
        else:
            self.ffmpeg_status.setObjectName("badgeBad")
            self.ffmpeg_status.setText("✗ ไม่พบ FFmpeg — ดาวน์โหลดจะไม่ทำงานจนกว่าจะติดตั้ง")
        self.ffmpeg_status.style().unpolish(self.ffmpeg_status)
        self.ffmpeg_status.style().polish(self.ffmpeg_status)

    def apply_settings(self) -> Settings:
        self.settings.quality = int(
            self.quality_combo.currentData() or self.settings.quality
        )
        self.settings.output_dir = self.output_edit.text().strip() or self.settings.output_dir
        self.settings.ffmpeg_path = self.ffmpeg_edit.text().strip()
        self.settings.notifications = self.notify_check.isChecked()
        Path(self.settings.output_dir).mkdir(parents=True, exist_ok=True)
        self.settings.save()
        return self.settings
