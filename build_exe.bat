@echo off
setlocal
REM Build a single-file Windows executable with PyInstaller.
REM Close any running YouTubeAudioBatchDownloader.exe before rebuilding.
python -m PyInstaller ^
  --noconfirm ^
  --clean ^
  --onefile ^
  --windowed ^
  --name "YouTubeAudioBatchDownloader" ^
  --icon assets/app_icon.ico ^
  --add-data "styles/dark_theme.qss;styles" ^
  --add-data "styles/light_theme.qss;styles" ^
  --add-data "assets/app_icon.ico;assets" ^
  --collect-all qfluentwidgets ^
  --collect-all qframelesswindow ^
  --hidden-import yt_dlp.extractor.youtube ^
  --hidden-import PySide6.QtNetwork ^
  --exclude-module PySide6.QtWebEngineCore ^
  --exclude-module PySide6.QtWebEngineWidgets ^
  --exclude-module PySide6.QtPdf ^
  --exclude-module PySide6.QtPdfWidgets ^
  --exclude-module PySide6.QtQml ^
  --exclude-module PySide6.QtQuick ^
  --exclude-module PySide6.Qt3DCore ^
  --exclude-module PySide6.QtCharts ^
  main.py
echo.
echo Build finished. Executable: dist\YouTubeAudioBatchDownloader.exe
endlocal
