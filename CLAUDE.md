# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## 🌏 Language Preference

**IMPORTANT: Always communicate in Korean (한국어) when interacting with the user.**

- All explanations, descriptions, and conversations should be in Korean
- Code comments can remain in English for consistency
- Technical documentation can be in English, but summaries should be in Korean
- When explaining changes or providing status updates, use Korean

## 📋 Communication Pattern: How to Display Lists

**CRITICAL INSTRUCTION**: When user requests list or output display (리스트 보여줘, 출력해줘, 전체 다 보여줘), follow these rules:

**DO THIS** ✅:
- Show the raw data immediately in plain formatted text
- Display ALL items without truncation or summary
- Use proper spacing and alignment for readability
- No commentary before or after the list

**NEVER DO THIS** ❌:
- Summarize or analyze instead of showing actual data
- Say "I showed X items" without displaying them
- Search through files when user asks for output
- Explain what the output contains instead of showing it

**Example Format for Lists**:
```
    1. romiDaily            | SceneDesc: tp_c0078ma_e200_romi_daily                         | Type: cha
    2. kite                 | SceneDesc: tp_c0082ma_e200_kite                               | Type: cha
    3. heartsping           | SceneDesc: tp_c0086ma_e200_heartsping                         | Type: cha
    [... continues for all items ...]
   71. leftBehindIsland     | SceneDesc: tp_b0059ma_e200_seakingdom_left_behind_island      | Type: env
```

**User's Instruction** (recorded 2025-11-20):
> "내가 리스트 출력해서 전체 다 보여 달라고 하면 다음에는 이런 식으로 보여줘. claude.md 에 꼭 기록해줘."
>
> Translation: "When I ask to output and show me a complete list, show it like this next time. Make sure to record this in claude.md."

### 📊 FTP Asset Report Format (recorded 2025-11-24)

**User's Instruction**:
> "ftp 폴더에서 json 데이터들 구조화해서 보여달라고 하면 /tmp/ftp_report.txt 형식으로 보여줘"

**Required Format** (Reference: `/tmp/ftp_report.txt`):

```
====================================================================================================
                                   FTP ASSET DISTRIBUTION REPORT
====================================================================================================

📦 일반 에셋 배포 현황
----------------------------------------------------------------------------------------------------
Asset Name                                         Type   배포횟수     배포 날짜
----------------------------------------------------------------------------------------------------
mastercam_set                                      N/A    1        251106
tp_b0056ma_e200_emotionkingdom_int_centerhall      N/A    1        251112
tp_c0078ma_e200_romi_daily                         N/A    2        251103, 251106
...
총 일반 에셋: 74개

====================================================================================================
📂 공용 폴더 배포 현황
====================================================================================================

📁 Models (bg)
   배포 횟수: 3회
   배포 날짜: 251106, 251119, 251120
   여러 날짜 중첩 에셋: 31개

   중첩 에셋 경로                                                     배포횟수       날짜
   ------------------------------------------------------------------------------------------
   proxy                                                        4          251106, 251106, 251110, 251119
   proxy/sea_Shells                                             2          251106, 251119
   proxy/sea_Shells/Big_Murex_Sea_Shell                         2          251106, 251119
   ...
   📝 여러 날짜에 업데이트됨 - 복사 시 병합 필요

📁 forest_proxy (bg)
   배포 횟수: 1회
   배포 날짜: 251106
   ℹ️  단일 날짜 배포만 존재
```

**Key Features**:
1. **일반 에셋**: 테이블 형식 (Asset Name, Type, 배포횟수, 배포 날짜)
2. **공용 폴더**: Models, forest_proxy, town_proxy를 별도 섹션으로 구분
3. **중첩 에셋 경로**: 공용 폴더 내부 하위 폴더들을 들여쓰기로 표시
4. **여러 날짜 중첩**: 같은 폴더가 여러 날짜에 업데이트된 경우 "병합 필요" 메모 추가
5. **구분선**: `=` (100자), `-` (100자) 사용하여 섹션 구분
6. **이모지**: 📦 (일반 에셋), 📂 (공용 폴더), 📁 (폴더명), 📝 (메모), ℹ️ (정보)

## Project Overview

Maya Data Converter - A production tool for converting Maya file texture paths from Windows to Linux format and submitting conversion jobs to the Tractor render farm.

**Primary Purpose**: Automate texture path conversion (Windows → Linux) for Maya scenes and manage render farm job submission.

**Technology Stack**:
- UI Framework: PySide6 (Qt6) with Qt Widgets
- Development Tool: Qt MCP (qtlivedevtools MCP) - AI-assisted UI development
- Backend: Python 3.13
- Platform: Rocky Linux 9 (development), Rocky Linux 8 (deployment)
- Render Farm: Pixar Tractor integration
- UI Reference: React/JSX prototype (`maya_converter_final.jsx`)

## Environment Setup

This project runs in an M83 VFX studio environment with the following Maya versions available:
- Maya 2025 (m25_rez)

## ⚠️ CRITICAL: File System Restrictions

**ALLOWED DIRECTORIES ONLY**:
- `/tmp` - Temporary files and scripts
- `/storage/.NAS5/rocky9_core/TD/users/chulho/project/TPM2/MayaDataConverter` - Project directory

**FORBIDDEN**:
- ❌ DO NOT modify ANY other directories
- ❌ DO NOT create/edit files outside allowed directories
- ❌ This is a critical security constraint

**Development Environment**:
```bash
# Run with PySide6 via Rez
rez-env qt pyside6 python-3.13 -- python src/main.py
```

## Development Commands

### Running the Application

```bash
# Development mode (PySide6)
rez-env qt pyside6 python-3.13 -- python src/main.py
```

### Testing Maya Integration

```bash
# Test Maya standalone connection
python script/test_mayapy_standalone.py

# Test Maya connection
python script/test_maya_connection.py
```

### FTP Asset Distribution Report

**Location**: `automation/data_scanner/display_ftp_report.py`

**Purpose**: Generate structured report of FTP asset distribution across dates, including common folders and multi-date nested assets.

**Usage**:
```bash
# Basic execution (displays full report)
cd automation/data_scanner
python3 display_ftp_report.py

# Save to file with timestamp
python3 display_ftp_report.py > ftp_report_$(date +%Y%m%d).txt
```

**Report Contents**:
- General assets (74 items): name, type, distribution count, dates
- Common folders (3 folders): Models, forest_proxy, town_proxy
  - Multi-date nested asset tracking (31 nested assets)
  - Shows which nested assets appear across multiple dates
- Data source: `.asset_distribution.json` generated by `scan_ftp_assets.py`

**When to Use**:
- User requests: "리포트 필요해", "FTP 데이터 보여줘", "배포 현황 출력"
- Checking which assets were distributed across multiple dates
- Identifying common folders that need merging during copy operations

**User's Instruction** (recorded 2025-11-23):
> "이 리포트도 내가 리포트 필요해 라고 하면 출력해 줄 수 있도록 claude.md 에 기록해 두는게 좋겠지?"
>
> Translation: "This report should also be recorded in claude.md so you can output it when I say 'I need a report'."

## Current Implementation Status

### In Progress

**Main Application Window**:
- TODO: Main window with header
- TODO: Mode tabs (Converting / Data Pub)
- TODO: Settings panel
- TODO: File list table
- TODO: Status tabs
- TODO: Right sidebar

**Backend Services**:
- Partial: `src/services/maya_service.py` (placeholder)
- Partial: `src/services/tractor_service.py` (placeholder)

### Architecture Pattern

**Current Approach**:
- PySide6 Qt Widgets (no QML)
- Signal/Slot for component communication
- Custom QSS stylesheets for dark theme
- Modular widget design (separate files per major component)

## Project Structure

```
MayaDataConverter/
├── src/                          # Main source code (PySide6)
│   ├── main.py                   # Application entry point
│   ├── services/                 # Business logic layer
│   │   ├── maya_service.py       # Maya API integration
│   │   └── tractor_service.py    # Tractor API integration
│   └── (Main UI widgets to be developed)
├── script/                       # Maya batch conversion scripts
│   ├── texture_ch.py             # Texture path conversion
│   ├── reference_ch.py           # Reference path conversion
│   ├── vray_ch.py                # V-Ray specific conversion
│   └── xgen_ch.py                # XGen path conversion
├── user_manager.py               # User authentication/profile
├── history_manager.py            # Conversion history tracking
├── maya_converter_final.jsx      # UI design reference (React)
└── CLAUDE.md                     # This file
```

## Core Features

### Two Operating Modes

1. **컨버팅 (Converting Mode)**:
   - Converts texture paths from Windows to Linux format
   - Submits jobs to Tractor render farm with configurable priority
   - Tracks conversion status (QUEUED → RUNNING → DONE/FAILED)
   - Maya version selection
   - Source directory: `/show/TPM2/scenes`
   - Destination: `/show/TPM2`

2. **데이터 펍 (Data Pub Mode)**:
   - File copying/publishing workflow
   - Source directory: `/show/TPM2/work`
   - Destination: `/show/TPM2/X`

### UI Components (Reference: maya_converter_final.jsx)

The UI should be implemented using PySide6 Qt Widgets, following the design from the React prototype:

- **Header**: App title, user profile, settings
- **Mode Tabs**: Switch between Converting and Data Pub modes
- **Settings Panel**: Project (TPM2), Maya version, source/destination directories
- **File List Table** with columns:
  - SELECT, ASSET, SCENE PATH, STATUS, LAST CONVERT, SCENE MTIME, LATEST, JOB ID
- **Status Tabs**: All, Pending, Processing, Completed, Failed, History
- **Right Sidebar**: Selected file details (size, status, texture count, notes)
- **History View**: Date-grouped past conversion jobs

### Status Management

- **QUEUED** (blue): Waiting for processing
- **RUNNING** (yellow): Currently processing
- **DONE** (green): Successfully completed
- **FAILED** (red): Conversion failed
- **LATEST** column: ✓/✗ indicator showing if scene was modified after last conversion

### Action Buttons

**Converting Mode**:
- 파일 스캔 (File Scan)
- Tractor 변환 (Tractor Convert)
- Priority selector (50, 100, 150, 200)

**Data Pub Mode**:
- 파일 스캔 (File Scan)
- 데이터 복사 (Data Copy)

## Technical Requirements

### Qt MCP Integration

This project uses Qt MCP (qtlivedevtools MCP) for UI development:
- Qt MCP provides AI-assisted Qt widget creation and layout design
- Use Qt MCP to generate PySide6 widget code based on the React prototype
- Follow Qt best practices for signal/slot connections and event handling
- Qt MCP enables live preview and rapid UI iteration

### Maya Integration

- Maya Python APIs: `maya.cmds`, `maya.OpenMaya`
- Standalone Maya scripts require `maya.standalone.initialize()`
- Batch processing for texture path conversion
- Scene file formats: `.ma` (ASCII), `.mb` (Binary)

**Maya Conversion Scripts** (in `script/` directory):
- `texture_ch.py` - Main texture path conversion logic
- `reference_ch.py` - Reference file path handling
- `vray_ch.py` - V-Ray specific texture/cache paths
- `xgen_ch.py` - XGen description and palette paths

### Tractor Integration

- Job submission with priority control (50, 100, 150, 200)
- Job status monitoring via Job ID
- Real-time status updates (QUEUED → RUNNING → DONE/FAILED)
- Tractor API location: rez-env tractor

### ShotGrid Integration

- Shotgun API location: rez-env shotgun_api3

**⚠️ CRITICAL: ShotGrid Data Policy**

**NEVER CREATE SHOTGRID DATA DIRECTLY**:
- ❌ DO NOT create Shots in ShotGrid through automated tools
- ❌ DO NOT create Assets in ShotGrid through automated tools
- ❌ DO NOT modify existing ShotGrid entities without explicit approval
- ✅ READ-ONLY operations are allowed (list_assets, list_shots, etc.)
- ✅ All ShotGrid data creation MUST be done manually or through approved workflows

**Reasoning**:
- ShotGrid is the production database of record
- Automated data creation can pollute the database with duplicates or incorrect entries
- All data creation must go through proper production workflows and approval processes
- This tool should only READ from ShotGrid, never WRITE or CREATE

**User's Instruction** (recorded 2025-11-21):
> "shotgun 에 shot 이나 asset 은 직접 만들면 안돼."
>
> Translation: "Don't create shots or assets directly in ShotGrid."

### File Scanning

- Recursively scan Maya scene directories
- Compare scene modification time (MTIME) with last conversion date
- Identify files requiring conversion (LATEST = false)
- Extract texture references from Maya files

### Path Conversion

- Windows path format → Linux path format
- Handle texture file references within Maya scenes
- Preserve scene integrity during conversion
- Support multiple path types: textures, references, V-Ray, XGen

## Data Management

### History Storage

- **Location**: `~/.mayaDataConverter/history/`
- **Format**: Monthly JSON files (e.g., `2025-11.json`, `2025-10.json`)
- **Structure**:
  ```json
  {
    "month": "2025-11",
    "jobs": [
      {
        "id": 1,
        "date": "2025-11-13",
        "startTime": "09:15:23",
        "endTime": "09:45:10",
        "asset": "A001",
        "scenePath": "/proj/showA/scenes/A001_lgt.ma",
        "status": "completed",
        "jobId": "123456",
        "user": "john",
        "mayaVersion": "Maya 2024",
        "textures": 15,
        "note": ""
      }
    ]
  }
  ```
- **Retention**: Keep 12 months, auto-delete older files
- **Config**: `~/.mayaDataConverter/config.json` stores webhook URL and settings

### Google Chat Notification

- **Webhook URL**: Stored in `config.json`
- **Trigger**: Automatic notification when Tractor job completes
- **Message Format**: `"✅ Tractor 작업 완료: [Asset] (Job ID: [JobID])"`
- **Implementation**: HTTP POST with JSON payload
  ```bash
  curl -X POST \
    -H "Content-Type: application/json; charset=UTF-8" \
    -d '{"text": "✅ Tractor 작업 완료: A001_lgt (Job ID: 123456)"}' \
    "[WEBHOOK_URL]"
  ```

## UI Design Principles

Reference the sample1, sample2 for visual design:
- Dark theme with gradient backgrounds (slate-900, slate-800)
- Compact table layout with minimal padding
- Status badges with color coding
- Real-time status indicators with animations
- Responsive sidebar with file details
- Date-grouped history view

**Qt Widget Implementation**:
- Use `QTableWidget` for file list display
- Use `QTabWidget` for mode switching and status filtering
- Use `QPushButton` with custom stylesheets for status badges
- Use `QSplitter` for resizable sidebar
- Apply custom stylesheets to match the dark theme

**Icon Implementation (SVG Best Practices)**:
- **ALWAYS use SVG files** for icons, not emoji or text
- **Widget Type**: Use `QLabel` (not `QPushButton`) for icon display
- **Loading Method**: Use `pixmap` property to load SVG files
- **Transparency Control**: Apply `stroke-opacity` or `fill-opacity` in SVG file itself
  - Example: `<svg stroke-opacity="0.5">` for 50% transparency
  - Qt StyleSheet `opacity` does NOT work for SVG icons in QLabel
- **Sizing**: Use `scaledContents: true` for auto-scaling
- **File Structure**:
  ```
  ui/
  ├── icon/
  │   ├── user.svg          # Profile icon
  │   ├── settings.svg      # Settings icon (with stroke-opacity="0.5")
  │   └── [other icons]
  ```
- **XML Example**:
  ```xml
  <widget class="QLabel" name="iconLabel">
    <property name="pixmap">
      <pixmap>icon/settings.svg</pixmap>
    </property>
    <property name="scaledContents">
      <bool>true</bool>
    </property>
  </widget>
  ```
- **SVG Namespace**: `xmlns="http://www.w3.org/2000/svg"` is just an identifier, does NOT require internet connection

## Studio Integration

This project is part of the M83 VFX studio pipeline:
- `smash`: Auto ref change tool in Maya
- Standard project directory structure: `/show/[PROJECT]/scenes/`
- Render farm: Pixar Tractor
- Rez package manager for environment control

## Development Context

- **Platform**: Rocky Linux 9 (development)
- **Deployment Platform**: Rocky Linux 8
- **Working Directory**: `/storage/.NAS5/rocky9_core/TD/users/chulho/project/TPM2/MayaDataConverter`
- **Project**: TPM2 (production project name)
- **UI Development**: Use Qt skiils (QtLiveSkills) for AI-assisted widget creation

## Team-Based Development Workflow

**⚠️ IMPORTANT: MUST READ `TEAM_WORKFLOW.md` FOR SUBAGENT INSTRUCTIONS**

This project uses a team-based subagent workflow for UI development. Before starting any UI development task, **you MUST read and follow the instructions in `TEAM_WORKFLOW.md`**.

**Key Points**:
- 6 specialized teams work in parallel using subagents
- Team Leader evaluates UI and assigns scores to each team member
- Target score: 95/100 or higher
- Iteration continues until target is reached
- Each team has specific responsibilities (see TEAM_WORKFLOW.md for details)

**Quick Reference**:
```bash
# Read the team workflow documentation
cat TEAM_WORKFLOW.md
```

---

## 📧 Email/Google Chat Notification Styles (recorded 2025-11-28)

### Style 1 (기존 스타일)
*Reserved for future documentation*

### Style 2 (현재 사용 스타일) ⭐

**사용 시점**: 어셋 데이터 입고 공지 (이메일 + 구글 채팅)

**제목 형식**:
```
[하츄핑2] {날짜} / 어셋 데이터 입고 공지
```

**본문 형식**:
```
아래 내용 확인 부탁드립니다.

• 전달 데이터
　○ cha
　　▪ {어셋코드} ({한글명})
　　▪ {어셋코드} ({한글명})

　○ prop
　　▪ {어셋코드} ({한글명})

　○ env (BG)
　　▪ {어셋코드} ({한글명})

• 전달 경로
　○ \\show\TPM2\assets\각 타입\각 어셋\각 task\from_vendor\{날짜}
```

**특징**:
- 타입별 그룹화 (cha, prop, env)
- 어셋코드 + 한글명 병기
- 들여쓰기: `•` → `○` → `▪`
- Windows 경로 형식 (`\\show\...`)

**예시**:
```
[하츄핑2] 1107 / 어셋 데이터 입고 공지
아래 내용 확인 부탁드립니다.

• 전달 데이터
　○ cha
　　▪ romiDaily (로미)
　　▪ kite (카이트)
　　▪ heartsping (하츄핑)
　　▪ bubbleping (방울핑)
　　▪ sopraring (소라핑)
　　▪ fluffyping (찰랑핑)
　　▪ turtleKerone (케로네 거북이)

　○ prop
　　▪ compact (로미의 마법 컴팩트)
　　▪ underseaMagicDoor (마법의 문)

　○ env (BG)
　　▪ twinklesland

• 전달 경로
　○ \\show\TPM2\assets\각 타입\각 어셋\각 task\from_vendor\251106
```

**User's Instruction**:
> "지금 메일 보내는 형식을 메일 스타일 1번으로 저장해 두고, 나중에 필요할때 다시 그 스타일로 요청할께."

---

## Session Log - 2025-11-16

### Session Summary
**Target**: Achieve 98/100 UI quality score
**Current Score**: 95.0/100
**Status**: Middle section implementation completed, stats cards removed per user request

### Major Implementation - Middle Section Components

User identified that the middle section was completely missing from the UI:
> "이 중간 부분이 전혀 구현이 안되어 있는 것 같아"

**Implemented Components** (in `src/ui/main_window.py`):

1. **Mode Tabs** (Lines 153-183)
   - 컨버팅 / 데이터 펍 tabs
   - Checkable buttons with active state indicators
   - Green/purple color coding for active tabs

2. **Main Cards Section** (Lines 185-206)
   - PROJECT TPM2 large card with blue gradient
   - Workflow visualization (Source Dir → Render Farm → Converting)
   - Maya settings panel

3. **PROJECT Card** (Lines 208-235)
   - Large blue gradient card
   - PROJECT label + TPM2 title
   - Folder icon visualization

4. **Workflow Flow** (Lines 237-264)
   - Three cards with arrow separators
   - Source Dir (blue) → Render Farm (purple) → Converting (green)
   - Card size: 175x128px, spacing: 4px

5. **Maya Settings Panel** (Lines 311-355)
   - Maya version dropdown (2024, 2023, 2018)
   - Source directory: `/show/TPM2/scenes`
   - Destination directory: `/show/TPM2 (shot, assets)`
   - Path labels with background boxes for readability
   - WordWrap enabled to prevent text truncation

**Styling** (in `styles/dark_theme.qss`):

- Mode tabs with active underlines (Lines 20-47)
- Gradient backgrounds for all cards (Lines 49-93)
- Color-coded workflow cards (blue, purple, green)
- Dark theme consistency with transparent overlays

### Refinements Applied

1. **Maya Settings Improvements**:
   - Reduced spacing: 12px → 10px
   - Combo height: 40px → 36px
   - Added background boxes for path labels
   - WordWrap for long paths

2. **Workflow Card Sizing**:
   - Card dimensions: 180x130 → 175x128
   - Margins: 16px → 14px
   - Spacing: 8px → 6px
   - Arrow width: 40px → 32px
   - Arrow font: 16px → 14px

3. **Stats Cards Removal**:
   - User confirmed stats cards (16, 4, 4, 4) not needed
   - Line 45 commented out: `# self.setup_stats_area(main_layout)`

### Running the Application

**Current Working Command**:
```bash
rez-env qt pyside6 python-3.13 -- python src/main.py
```

**Screenshot Capture**:
```bash
# Method 1: Direct capture
```

### Current UI State (95/100)

**Completed Components**:
- ✅ Header with logo, title, user profile
- ✅ Mode tabs (컨버팅/데이터 펍)
- ✅ PROJECT TPM2 card with blue gradient
- ✅ Workflow cards (Source Dir → Render Farm → Converting)
- ✅ Maya settings panel with version selector and paths
- ✅ Status filters + action buttons
- ✅ File table with columns
- ✅ Quick Info sidebar

**Removed Components**:
- ❌ Stats cards (16, 4, 4, 4) - per user request

### Remaining Work to Reach 98/100

**Potential Improvements** (+3 points needed):
1. Fine-tune spacing/alignment between components
2. Polish table styling and cell formatting
3. Enhance sidebar visual hierarchy
4. Add smooth transitions for tab switching
5. Refine gradient colors to match reference exactly
6. Improve responsive behavior for window resizing

### Key Files Modified

**Main Implementation**:
- `src/ui/main_window.py` - Lines 41-47 (build sequence), 153-355 (middle section)
- `styles/dark_theme.qss` - Lines 20-93 (mode tabs + cards styling)

**Testing Tools**:
- `/tmp/capture_ui2.py` - Automated screenshot capture
- `/tmp/maya_ui_capture2.png` - Latest screenshot output

### Important Notes

1. **Python Version**: Use Python 3.13 for running the application (not 3.9 as originally specified)
2. **Window ID**: Current window ID is 159383560 for screenshot capture
3. **User Instructions**: "물어 보지말고, 점수 달성할때 까지 계속 진행해줘" (Don't ask, keep going until target score is reached)
4. **Reference Images**: User provided two reference images showing the expected middle section layout

### Next Session Actions

1. Analyze current 95/100 score gaps
2. Identify specific areas needing refinement for final +3 points
3. Apply polish improvements iteratively
4. Capture screenshots after each iteration
5. Continue until 98/100 target is achieved
6. No questions - proceed directly with improvements

---

## Session Log - 2025-11-16 (Continuation)

### Python to XML UI Conversion

**Objective**: Convert all Python Qt code to Qt Designer .ui XML format for visual editing

User identified the core issue:
> "모두 python 코드로 되어 있기 때문에 내가 직접 확인을 할 수가 없어"
> (Everything is in Python code so I can't check it directly)

**Solution Implemented**:

1. **Complete UI Structure Conversion** (Lines 967 → 1909 lines XML)
   - Created `/tmp/generate_complete_ui.py` - Full Python-to-XML converter script
   - Generated `ui/maya_converter_complete.ui` (60KB, 1909 lines)
   - Converted all components: header, mode tabs, cards, filters, table, sidebar

2. **CSS Integration** (14KB stylesheet embedded)
   - Created `/tmp/add_stylesheet_to_ui.py` - QSS integration script
   - Read `styles/dark_theme.qss` (562 lines)
   - Embedded stylesheet into QMainWindow's styleSheet property
   - Generated `ui/maya_converter_with_styles.ui` (74KB total)

**Three .ui File Versions Created**:

| File | Size | Lines | Content |
|------|------|-------|---------|
| `maya_converter_basic.ui` | 7.4KB | ~200 | Header + mode tabs only |
| `maya_converter_complete.ui` | 60KB | 1909 | All UI structure, no CSS |
| `maya_converter_with_styles.ui` | 74KB | 2471 | **RECOMMENDED** - Complete + CSS |

**Qt Designer Workflow**:
```bash
# Open in Qt Designer
designer ui/maya_converter_with_styles.ui

# Preview with Ctrl+R
# Live edit and save
```

**Screenshot Capture Process**:
- Captures saved to: `/home/m83/Pictures/cap/`
- **Capture Method**: Window-specific capture using xdotool + import
  ```bash
  # Automated capture script (recommended)
  /tmp/capture_maya_window.sh

  # Manual capture commands
  WINDOW_ID=$(DISPLAY=:0 xdotool search --name "Maya Texture Converter" | head -1)
  DISPLAY=:0 import -window $WINDOW_ID /home/m83/Pictures/cap/maya_converter_app.png
  ```
- **Features**:
  - Automatically finds Maya Converter window by name
  - Captures only the application window (not full screen)
  - Saves with timestamp: `maya_converter_YYYYMMDD_HHMMSS.png`
  - Error handling if window not found
- Latest screenshots:
  - `maya_converter_app.png` (138KB) - Application window only
  - `qt_preview_now.png` (349KB) - Qt Designer preview window
  - `qt_designer_preview.png` (302KB) - Full Qt Designer interface

**Key Technical Details**:

1. **XML Structure** (Qt 4.0 format):
   ```xml
   <?xml version="1.0" encoding="UTF-8"?>
   <ui version="4.0">
    <class>MainWindow</class>
    <widget class="QMainWindow" name="MainWindow">
     <property name="geometry">
      <rect><x>0</x><y>0</y><width>1400</width><height>900</height></rect>
     </property>
     <property name="styleSheet">
      <string>[14KB of QSS content]</string>
     </property>
     <!-- All UI widgets -->
    </widget>
   </ui>
   ```

2. **Conversion Challenges Solved**:
   - Dynamic Python layouts → Static XML geometry
   - Signal/slot connections → Connection element syntax
   - QSS stylesheet → Embedded string property
   - Widget hierarchy preservation

**User Feedback Timeline**:
1. "컨버팅이 조금 밖에 안됬어" → Created complete conversion
2. "css 스타일은 적용이 안됬어" → Embedded QSS into .ui file
3. "좋아 이제 서로 같이 보면서 수정하자" → Ready for collaborative editing

**Files Created/Modified**:
- `/tmp/generate_complete_ui.py` - UI generator script (1935 lines)
- `/tmp/add_stylesheet_to_ui.py` - CSS integration script (47 lines)
- `ui/maya_converter_complete.ui` - Structure-only version
- `ui/maya_converter_with_styles.ui` - **Production-ready version**

**Current Status**:
- ✅ All Python UI code successfully converted to XML
- ✅ Dark theme CSS fully integrated
- ✅ Qt Designer can open and preview with full styling
- ✅ Ready for visual editing and collaboration

---

## Session Log - 2025-11-20

### Project Structure Analysis

**Objective**: Understanding folder structure and data flow for ShotGrid asset management

### Data Flow Architecture

1. **ShotGrid Integration** (`src/services/service_initializer.py`, `src/models/tab_data_manager.py`)
   - Total Assets: 91
   - Assets with `sg_asset_scene_description` field: 53
   - Asset Types: cha (character), prop, env (environment)

2. **FTP Folder Scanning** (`script/scan_ftp_assets.py`)
   - Location: `/show/TPM2/X_proxy/p46_tpmovie/work/`
   - Date-based folder structure (YYMMDD format: 251103, 251106, 251119, etc.)
   - Generates `.asset_index.json` files for efficient lookup
   - Asset types: bg, cam, ch, pr

3. **X_proxy Folder Scanning** (`script/scan_xproxy_assets.py`)
   - Location: `/show/TPM2/X_proxy/p46_tpmovie/master`
   - Folder structure: master/[asset_type]/[asset_name]
   - Asset types: bg, cam, ch, pr
   - Generates `.asset_index.json` with asset metadata

### Asset Matching Logic

**Key Implementation** (`src/models/tab_data_manager.py:237-258`):

```python
# 상태 결정: date 데이터를 최우선으로 체크
if ftp_date and ftp_date not in ("-", "", None):
    status = "new"  # FTP 날짜가 있으면 new
elif not scene_description:
    status = "None"  # scene_description 없으면 None
elif scene_description in ftp_assets:
    status = "new"   # FTP에 매칭되면 new
else:
    status = "wait"  # scene_description 있지만 매칭 안되면 wait
```

**Status System**:
- **new**: FTP 날짜가 있거나 FTP에 매칭되는 에셋
- **wait**: SceneDesc 필드는 있지만 FTP에 없는 에셋
- **None**: SceneDesc 필드가 없는 에셋

### ShotGrid Asset Summary

**53 Assets with SceneDesc Field** (displayed in previous session):
- Characters (cha): romiDaily, kite, heartsping, levius, etc.
- Props (prop): Various props
- Environments (env): leftBehindIsland, seakingdom, etc.

**SceneDesc Format**: `tp_[code]ma_e200_[description]`
- Example: `tp_c0078ma_e200_romi_daily`
- Pattern: tp_c#### = character, tp_b#### = background/environment

---

## 🐛 Debugging Methodology - 2025-11-20

**CRITICAL: Direct Tool Debugging Policy**

User's Instruction (recorded 2025-11-20):
> "우리는 툴에서 직접 디버깅 하면서 문제점을 찾을 예정. /tmp 폴더에 py파일 만들어서 별도로 실행하지마."
>
> Translation: "We will debug directly in the tool to find problems. Don't create py files in /tmp folder and run them separately."

**Debugging Policy**:
- ❌ DO NOT create separate test scripts in /tmp folder
- ❌ DO NOT run standalone test files outside the main application
- ❌ DO NOT create temporary Python scripts for debugging purposes
- ✅ Debug directly within the tool using print statements and logging
- ✅ Use the main application (`run_app.py`) for all debugging
- ✅ Focus on in-application debugging and real-time issue investigation
- ✅ Analyze terminal output from the running application

**Reasoning**:
- Separate test scripts can behave differently from the actual application environment
- Direct debugging provides more accurate results reflecting real-world behavior
- Reduces file clutter and maintains cleaner workflow
- Ensures debugging happens with actual data sources and configurations
- All debugging context (Rez environment, Qt setup, service initialization) is consistent

**Debugging Workflow**:
1. Run the application: `rez-env qt pyside6 python-3.13 shotgun_api3 -- python run_app.py`
2. Monitor terminal output for debug messages
3. Add print/logging statements directly to source files
4. Restart application to see changes
5. Analyze behavior within the actual tool interface

**When to Use This Approach**:
- ShotGrid API integration issues
- Asset matching and status determination bugs
- UI component behavior investigation
- FTP/X_proxy scanning problems
- Any production environment debugging

---

## 🎨 애니메이션 아이콘 스킬 (iconskill) - 2025-11-28

**슬래시 커맨드**: `/iconskill`

LottieFiles에서 애니메이션을 다운로드하여 Qt 앱용 투명 배경 GIF 아이콘으로 변환하는 스킬

### 사용법

1. **LottieFiles URL 제공**: 사용자가 원하는 애니메이션 URL 전달
   - 예: `https://lottiefiles.com/free-animation/red-down-arrows-XOHUKivBYE`

2. **자동 처리**:
   - WebFetch로 페이지에서 GIF 다운로드 URL 추출
   - 원본 GIF 다운로드 (`ui/lottie/{name}_original.gif`)
   - 흰색/회색 배경을 투명하게 변환
   - 최종 GIF 저장 (`ui/lottie/{name}.gif`)

### 핵심 코드 (투명 변환)

```python
from PIL import Image, ImageSequence

for frame in ImageSequence.Iterator(img):
    rgba_frame = frame.convert("RGBA")
    data = rgba_frame.getdata()
    
    new_data = []
    for item in data:
        r, g, b = item[0], item[1], item[2]
        
        # 색상 유지 (빨강, 녹색, 파랑 등)
        is_colored = (r > 150 and r > g + 50 and r > b + 50)  # 빨강 예시
        
        # 흰색/회색 → 투명
        is_white_or_gray = (r > 180 and g > 180 and b > 180) and not is_colored
        
        if is_white_or_gray:
            new_data.append((255, 255, 255, 0))  # 투명
        else:
            new_data.append(item)
```

### Qt 앱 적용

```python
from PySide6.QtGui import QMovie
from PySide6.QtWidgets import QLabel
from PySide6.QtCore import Qt

icon_label = QLabel(parent)
icon_label.setFixedSize(48, 48)

movie = QMovie("ui/lottie/icon_name.gif")
movie.setScaledSize(icon_label.size())
icon_label.setMovie(movie)
icon_label.setAttribute(Qt.WA_TranslucentBackground)
icon_label.setStyleSheet("background: transparent;")
movie.start()
```

### 저장 위치
- 원본: `ui/lottie/{icon_name}_original.gif`
- 투명 버전: `ui/lottie/{icon_name}.gif`
- Lottie JSON (백업): `ui/lottie/{icon_name}.json`

### 주의사항
- GIF는 1비트 투명도만 지원 (완전 투명 또는 불투명)
- 그라데이션 경계가 거칠 수 있음
- 큰 원본(640x640)은 Qt에서 스케일링하여 사용
