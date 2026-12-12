# YTToMp3

[![Download Windows .exe](https://img.shields.io/badge/Download-Windows%20.exe-2f7cf6?style=for-the-badge&logo=windows&logoColor=white)](https://github.com/marlort/YTToMp3/releases/latest/download/YouTubeAudioBatchDownloader.exe)

<a href="https://github.com/marlort/YTToMp3/releases/latest/download/YouTubeAudioBatchDownloader.exe">
  <img src="https://img.shields.io/badge/%E0%B8%94%E0%B8%B2%E0%B8%A7%E0%B8%99%E0%B9%8C%E0%B8%AB%E0%B8%A5%E0%B8%94-EXE--%E0%B8%AA%E0%B8%B3%E0%B8%AB%E0%B8%A3%E0%B8%B1%E0%B8%9A%20Windows-00d2a8?style=for-the-badge" alt="ดาวน์โหลด YTToMp3">
</a>

**YTToMp3** คือโปรแกรม Desktop สำหรับ Windows ที่รับลิงก์ YouTube หลายรายการ แล้วดาวน์โหลดเฉพาะ **เสียง** ออกมาเป็นไฟล์ **MP3** พร้อมระบบจัดการคิว ความคืบหน้าแบบ Real-time ประวัติการดาวน์โหลด และหน้าตาแบบแบ่งซ้าย–ขวา ดีไซน์ทันสมัยด้วย **Fluent Design** (PySide6-Fluent-Widgets) พร้อมสลับ **Dark / White mode** ได้

> โปรแกรมทำงานเฉพาะกับเนื้อหาที่แหล่งต้นทาง **อนุญาตให้ดาวน์โหลดตามสิทธิ์**  
> หากวิดีโอเป็นแบบส่วนตัว, Members-only, ถูกจำกัดพื้นที่, ต้องยืนยันอายุ หรือต้องเข้าสู่ระบบ  
> โปรแกรมจะแจ้งผู้ใช้ทันที และ **ไม่พยายามหลบเลี่ยงข้อจำกัด** (ไม่ใช้ cookie bypass / geo-bypass / pot provider)

---

## สิ่งที่ได้จากโปรแกรม

| ฟีเจอร์ | รายละเอียด |
|---|---|
| ใส่หลายลิงก์ | เพิ่มช่อง URL ได้สูงสุด 50 ช่อง, รองรับ Paste หลายบรรทัดจาก Clipboard |
| ตรวจสอบลิงก์ | ตรวจรูปแบบ/ลิงก์ซ้ำ/ช่องว่างอัตโนมัติ ไม่เพิ่มลงคิวถ้าไม่ผ่าน |
| Download This | ใช้ได้เฉพาะเมื่อมีลิงก์ **1 รายการ** (ปุ่มสีฟ้า) หากมีหลายลิงก์ปุ่มจะ **จางและกดไม่ได้** |
| Download All | ใช้ได้ตั้งแต่ 1 ลิงก์ขึ้นไป ดาวน์โหลดตามลำดับคิว |
| Queue | แสดงไอคอน thumbnail และชื่อวิดีโอ **บรรทัดเดียว** (ถ้าดึงข้อมูลได้) พร้อมระยะเวลา, สถานะ, progress รายรายการ, ขนาดไฟล์, ปุ่มยกเลิก หากดึงข้อมูลไม่ได้จะแสดง URL บรรทัดเดียวในการ์ดขนาดกะทัดรัด |
| Progress 2 ระดับ | ความคืบหน้ารายเพลง + ความคืบหน้ารวม เช่น “ดาวน์โหลดแล้ว 3 จาก 10” |
| MP3 | 128 / 192 / 256 / 320 kbps (ค่าเริ่มต้น 192) ใช้ชื่อเพลงเป็นชื่อไฟล์ และไม่เขียนทับไฟล์เดิม |
| Pause / Cancel | Pause อย่างปลอดภัย (หยุดก่อนรายการถัดไป), ยกเลิกรายการเดี่ยว หรือ Cancel All |
| History | เก็บประวัติทั้งสำเร็จ/ล้มเหลว/ยกเลิก ล้างประวัติได้ |
| ตั้งค่า | เลือกโฟลเดอร์ปลายทาง, ระบุ FFmpeg, เปิด/ปิด Notification จดจำค่าเมื่อเปิดใหม่ |
| ดีไซน์ Fluent | ใช้ PySide6-Fluent-Widgets พร้อม **Dark / White mode** สลับได้ด้วยไอคอนพระอาทิตย์/พระจันทร์บน Header และจดจำโหมดที่เลือก |
| ไม่ทำให้ UI ค้าง | ใช้ `QThread` แยกงานดาวน์โหลดออกจาก GUI |

---

## ดาวน์โหลดและใช้งาน (สำหรับผู้ที่ไม่มี Python)

1. กดปุ่ม **Download Windows .exe** ด้านบน (หรือ [ลิงก์ตรงนี้](https://github.com/marlort/YTToMp3/releases/latest/download/YouTubeAudioBatchDownloader.exe))
2. นำ `YouTubeAudioBatchDownloader.exe` ไปไว้ในโฟลเดอร์ที่ต้องการ แล้วดับเบิลคลิกเพื่อเปิด
3. ยังต้องมี **FFmpeg** ในเครื่อง (ดูวิธีติดตั้งด้านล่าง) หรือระบุพาธใน Settings
4. ใส่ลิงก์ YouTube ทางด้าน **ซ้าย** แล้วกดปุ่มดาวน์โหลด
5. ติดตามสถานะทางด้าน **ขวา** (แท็บ Download Queue / History)

> หมายเหตุ: Windows Defender หรือ SmartScreen อาจแจ้งเตือนไฟล์ `.exe` ที่โหลดจากอินเทอร์เน็ต
> ให้ตรวจสอบว่าเป็นไฟล์จาก Release ของ repository นี้ก่อนอนุญาต

---

## ติดตั้ง FFmpeg (จำเป็นสำหรับการแปลง MP3)

แนะนำบน Windows 10/11:

```powershell
winget install --id Gyan.FFmpeg -e --accept-source-agreements --accept-package-agreements
```

โปรแกรมค้นหา FFmpeg อัตโนมัติจาก:

1. พาธที่ระบุใน **Settings → FFmpeg Path**
2. `PATH` ของระบบ
3. ตำแหน่งที่ติดตั้งด้วย winget / Scoop / Chocolatey / `C:\ffmpeg\bin\ffmpeg.exe`

ถ้าไม่พบ โปรแกรมจะแจ้งเตือน **“ไม่พบ FFmpeg”** และปุ่มดาวน์โหลดจะถูกปิดจนกว่าจะระบุพาธให้ถูกต้อง

---

## รันจาก Source Code (นักพัฒนา)

ต้องการ Python **3.12+** (พัฒนาและทดสอบบน 3.13.7)

```powershell
git clone https://github.com/marlort/YTToMp3.git
cd YTToMp3
pip install -r requirements.txt
python main.py
```

รันทดสอบ:

```powershell
python -m pytest -q
```

สร้าง `.exe` เอง:

```powershell
.\build_exe.bat
```

ผลลัพธ์อยู่ที่ `dist\YouTubeAudioBatchDownloader.exe`  
(ปิดแอปที่เปิดอยู่ก่อน build ซ้ำ มิฉะนั้นอาจขึ้น `PermissionError`)

---

## ภาพรวมหน้าตาโปรแกรม

```
┌──────────────────────────────────────────────────────────────┐
│ Header · ชื่อโปรแกรม · ปุ่มสลับ Dark/White · ปุ่ม Settings    │
├───────────────────────────────┬──────────────────────────────┤
│ 1 · ใส่ลิงก์และเริ่มดาวน์โหลด  │ 2 · ติดตามสถานะและประวัติ     │
│                               │                              │
│ [01] [ YouTube URL        ][✕]│ ┌──────────────────────────┐ │
│ [02] [ YouTube URL        ][✕]│ │ Download Queue | History │ │
│ [03] [ YouTube URL        ][✕]│ ├──────────────────────────┤ │
│                               │ │ ความคืบหน้ารวม 30%       │ │
│ [＋Add URL] [📋Paste] [Clear] │ │ ███████░░░░░░░░░░░░░░░░ │ │
│                               │ │ 🎵 ชื่อวิดีโอ บรรทัดเดียว │ │
│ [▶ Download This]            │ │ status · progress · size │ │
│ [⏬ Download All]             │ └──────────────────────────┘ │
│                               │ [⏸Pause][⛔Cancel All][📂Open]│
└───────────────────────────────┴──────────────────────────────┘
```

### พฤติกรรมของปุ่มดาวน์โหลด

| จำนวนลิงก์ที่ถูกต้อง | Download This | Download All |
|---|---|---|
| 0 | สีเทาจาง · กดไม่ได้ | สีเทาจาง · กดไม่ได้ |
| 1 | **สีฟ้า · กดได้** | สีปกติ · กดได้ |
| 2 ขึ้นไป | **สีเทาจาง · กดไม่ได้** | สีปกติ · กดได้ (ดาวน์โหลดตามลำดับคิว) |

ปุ่มที่ “กดไม่ได้” ถูกปิดด้วย `setEnabled(False)` จริง ๆ ไม่ใช่แค่เปลี่ยนสี

---

## วิธีใช้งานแบบละเอียด

1. ใส่ลิงก์ YouTube ในช่องด้านซ้าย  
   รองรับ `youtube.com/watch`, `youtu.be`, `/shorts`, `/live`, `/playlist`
2. ระบบจะตรวจสอบความถูกต้องและเพิ่มลงคิวอัตโนมัติภายใน ~0.3 วินาที
3. กด **＋ Add URL** เพื่อเพิ่มช่อง หรือ **📋 Paste** เพื่อวางหลายลิงก์พร้อมกัน
4. เลือกกด:
   - **Download This** เมื่อมีลิงก์เดียว
   - **Download All** เมื่อมีหลายลิงก์
5. ระหว่างดาวน์โหลด:
   - ดูสถานะได้ที่ด้านขวา
   - การ์ดในคิวจะแสดง thumbnail และชื่อวิดีโอเมื่อดึงข้อมูลได้
   - กด **✕ ยกเลิก** ของรายการนั้น หรือ **⛔ Cancel All**
   - กด **⏸ Pause** เพื่อหยุดหลังรายการปัจจุบันเสร็จ (ปลอดภัยต่อไฟล์)
6. เมื่อรายการใด **เสร็จสมบูรณ์**:
   - ช่อง URL และการ์ดในคิวของรายการนั้นจะหายไปอัตโนมัติ
   - ประวัติในแท็บ **History** ยังเก็บอยู่เหมือนเดิม
7. กด **📂 Open Folder** เพื่อเปิดโฟลเดอร์ MP3  
   กด **Clear History** ในแท็บ History เพื่อล้างประวัติ
8. กดไอคอน **พระอาทิตย์/พระจันทร์** บน Header เพื่อสลับ Dark/White mode (จำค่าไว้)

---

## โครงสร้างโปรเจกต์

```
YTToMp3/
├── main.py                    # entry point, Fluent theme, error boundary
├── requirements.txt
├── pytest.ini
├── build_exe.bat              # คำสั่ง build ด้วย PyInstaller
├── config/settings.py         # บันทึกการตั้งค่า (JSON)
├── core/
│   ├── models.py              # DownloadItem / ItemStatus
│   ├── queue_manager.py       # จัดการคิว + observer
│   ├── downloader.py          # yt-dlp engine + แปล error
│   ├── audio_converter.py     # ค้นหา FFmpeg + แปลง MP3
│   └── history.py             # ประวัติ (JSON)
├── workers/download_worker.py # QThread ประมวลผลทีละรายการ
├── ui/
│   ├── main_window.py         # ประกอบ UI แบบ 2 คอลัมน์ + wiring
│   ├── url_input.py           # ช่องกรอก + validate + sync คิว
│   ├── download_queue.py      # การ์ดรายการ + progress รวม
│   ├── history_panel.py
│   ├── settings_dialog.py
│   ├── theme.py               # Fluent dark/light theme + accent/status colours
│   └── icons.py               # สร้างไอคอนด้วย QPainter
├── styles/
│   ├── dark_theme.qss
│   └── light_theme.qss
├── utils/{validators,logger,paths}.py
├── tests/
├── assets/app_icon.ico
├── output/                    # ที่เก็บ MP3 เริ่มต้น
└── logs/                      # download.log
```

### การไหลของข้อมูล

```
UrlInputPanel (validate + debounce)
      ↓
QueueManager  →  MainWindow  →  DownloadQueuePanel
      ↓
DownloadWorker (QThread)  →  YouTubeDownloader (yt-dlp)  →  FFmpeg
      ↓ Signals (queued กลับเข้ากลุ่ม GUI thread)
MainWindow slots  →  อัปเดตคิว / ประวัติ / Notification
```

UI ไม่ถูกแก้จาก worker thread โดยตรง จึงไม่เกิดอาการค้างหรือ race condition

---

## การจัดการข้อผิดพลาด

| กรณี | การแสดงผล |
|---|---|
| URL ผิดรูปแบบ / ซ้ำ / ว่าง | แจ้งเตือนทันที + ไฮไลต์ช่องสีแดง ไม่เพิ่มลงคิว |
| ไม่มีสิทธิ์ / เนื้อหาถูกจำกัด | ข้อความเรื่องสิทธิ์โดยเฉพาะ + log รายละเอียด |
| อินเทอร์เน็ตหลุด | แจ้งให้ตรวจสอบการเชื่อมต่อ |
| ไม่พบ FFmpeg | แจ้งติดตั้ง/ระบุพาธ + ปิดปุ่มดาวน์โหลด |
| พื้นที่ไม่พอ (< 50 MB) | แจ้งเปลี่ยนโฟลเดอร์ปลายทาง |
| ไฟล์ถูกใช้งาน / เขียนไม่ได้ | แจ้งปิดโปรแกรมอื่นแล้วลองใหม่ |
| แปลง MP3 ล้มเหลว | แจ้งข้อความจาก FFmpeg + log |
| ผู้ใช้ยกเลิก | สถานะ `Cancelled`, ลบไฟล์ชั่วคราว/ไฟล์ที่ค้าง |

Log อยู่ที่ `logs/download.log` (rotate 2 MB × 3)

---

## สถานะการทดสอบ

```powershell
python -m pytest -q
```

ผลล่าสุด: **34 passed** (Qt headless `offscreen`)

ครอบคลุม: validation, กันลิงก์ซ้ำ, ลำดับคิว, ปุ่ม Single/All, ยกเลิก, layout 2 คอลัมน์,  
Fluent widgets/dark–light theme toggle, tabs แบบไม่มีปุ่มปิด/เพิ่ม, queue card บรรทัดเดียว,  
settings dialog, การลบ URL/คิวหลังดาวน์โหลดสำเร็จแต่ยังเก็บ History,  
worker แบบ sequential + metadata signal, และ **ดาวน์โหลดจริงจาก local HTTP server → แปลงเป็น MP3 → ตรวจสอบด้วย FFmpeg ว่าเป็น `Audio: mp3`**

> **ไม่ได้อ้างว่าทดสอบดาวน์โหลดจาก YouTube จริงผ่าน**  
> ใช้ไฟล์ตัวอย่างที่สร้างขึ้นเองและเสิร์ฟผ่าน localhost ตามที่โจทย์กำหนด หากต้องการลองกับ YouTube  
> ให้ใช้ลิงก์ของเนื้อหาที่คุณมีสิทธิ์เท่านั้น

---

## ข้อจำกัดและข้อควรระวัง

- ดาวน์โหลด **ทีละรายการ** เสมอเพื่อควบคุมการใช้ทรัพยากร
- ไม่รองรับวิดีโอถ่ายทอดสด
- Playlist URL จะประมวลผลเป็นวิดีโอเดียว (`noplaylist: True`)
- Pause แบบปลอดภัย = หยุดก่อนเริ่มรายการถัดไป (yt-dlp ไม่มี pause กลาง stream ที่เชื่อถือได้)
- ไม่มีระบบหลบเลี่ยง geo-restriction / login wall / bot check
- ไฟล์ `.exe` ไม่ได้รวม FFmpeg ไว้ด้วย ต้องติดตั้งแยกหรือระบุพาธ

---

## License

Copyright (C) 2026 marlort

Distributed under the **GNU General Public License v3.0 (GPLv3)**. ดู [LICENSE](LICENSE) สำหรับรายละเอียด

โปรเจกต์นี้ใช้ [PySide6-Fluent-Widgets](https://github.com/zhiyiYo/PySide6-Fluent-Widgets) ซึ่งเผยแพร่ภายใต้ GPLv3
จึงต้องเผยแพร่โปรแกรม (รวมถึงไฟล์ `.exe` ที่ build) ภายใต้ GPLv3 เช่นกัน
