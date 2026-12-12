"""Settings dialog built with Fluent widgets."""
from __future__ import annotations

from pathlib import Path

from PySide6.QtWidgets import (
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
)
from qfluentwidgets import (
    BodyLabel,
    CaptionLabel,
    ComboBox,
    FluentIcon,
    LineEdit,
    MessageBoxBase,
    PushButton,
    SubtitleLabel,
    SwitchButton,
)

from config.settings import VALID_QUALITIES, Settings
from core.audio_converter import ffmpeg_version, find_ffmpeg
from ui.theme import DANGER, DANGER_LIGHT, MUTED, MUTED_LIGHT, SUCCESS, SUCCESS_LIGHT


class SettingsDialog(MessageBoxBase):
    def __init__(self, settings: Settings, parent=None) -> None:
        super().__init__(parent)
        self.settings = settings
        self._resolved_ffmpeg = find_ffmpeg(settings.ffmpeg_path)

        self.titleLabel = SubtitleLabel("Settings")
        self.viewLayout.addWidget(self.titleLabel)

        form = QFormLayout()
        form.setSpacing(12)
        form.setHorizontalSpacing(18)

        self.quality_combo = ComboBox()
        for quality in VALID_QUALITIES:
            self.quality_combo.addItem(f"{quality} kbps", userData=quality)
        index = self.quality_combo.findData(settings.normalize_quality(settings.quality))
        self.quality_combo.setCurrentIndex(max(0, index))
        form.addRow(BodyLabel("Audio Quality (MP3)"), self.quality_combo)

        self.format_label = CaptionLabel("MP3 (fixed)")
        self.format_label.setTextColor(MUTED_LIGHT, MUTED)
        form.addRow(BodyLabel("Output Format"), self.format_label)

        output_row = QHBoxLayout()
        output_row.setSpacing(8)
        self.output_edit = LineEdit()
        self.output_edit.setText(settings.output_dir)
        output_button = PushButton(FluentIcon.FOLDER, "Browse")
        output_button.clicked.connect(self._pick_output)
        output_row.addWidget(self.output_edit, 1)
        output_row.addWidget(output_button)
        form.addRow(BodyLabel("Output Folder"), output_row)

        ffmpeg_row = QHBoxLayout()
        ffmpeg_row.setSpacing(8)
        self.ffmpeg_edit = LineEdit()
        self.ffmpeg_edit.setText(settings.ffmpeg_path)
        auto_button = PushButton(FluentIcon.SYNC, "Auto detect")
        auto_button.clicked.connect(self._auto_detect)
        ffmpeg_button = PushButton(FluentIcon.FOLDER, "Browse")
        ffmpeg_button.clicked.connect(self._pick_ffmpeg)
        ffmpeg_row.addWidget(self.ffmpeg_edit, 1)
        ffmpeg_row.addWidget(auto_button)
        ffmpeg_row.addWidget(ffmpeg_button)
        form.addRow(BodyLabel("FFmpeg Path"), ffmpeg_row)

        self.ffmpeg_status = CaptionLabel()
        self._update_ffmpeg_status()
        form.addRow(CaptionLabel(""), self.ffmpeg_status)

        self.notify_check = SwitchButton("แสดง Notification เมื่อดาวน์โหลดเสร็จ")
        self.notify_check.setChecked(bool(settings.notifications))
        form.addRow(CaptionLabel(""), self.notify_check)

        self.mode_label = CaptionLabel(
            "การดาวน์โหลดทีละรายการเปิดใช้งานเสมอ เพื่อควบคุมการใช้ทรัพยากร"
        )
        self.mode_label.setTextColor(MUTED_LIGHT, MUTED)
        self.mode_label.setWordWrap(True)
        form.addRow(CaptionLabel(""), self.mode_label)
        self.viewLayout.addLayout(form)

        self.yesButton.setText("Save")
        self.cancelButton.setText("Cancel")
        self.widget.setMinimumWidth(620)
        self.widget.setMaximumWidth(700)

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
            self.ffmpeg_status.setText(f"✓ พบ FFmpeg: {version[:70]}")
            self.ffmpeg_status.setTextColor(SUCCESS_LIGHT, SUCCESS)
        else:
            self.ffmpeg_status.setText(
                "✗ ไม่พบ FFmpeg — ดาวน์โหลดจะไม่ทำงานจนกว่าจะติดตั้ง"
            )
            self.ffmpeg_status.setTextColor(DANGER_LIGHT, DANGER)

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
