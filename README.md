# 🚀 Time Tracker Pro - Advanced Application Time Tracking

<div align="center">

![Time Tracker Pro](https://img.shields.io/badge/Version-2.0.0-blue.svg)
![License](https://img.shields.io/badge/License-GPL%20v3.0-green.svg)
![Platform](https://img.shields.io/badge/Platform-Windows-lightgrey.svg)
![.NET](https://img.shields.io/badge/.NET-8.0-purple.svg)
![Python](https://img.shields.io/badge/Python-3.8+-yellow.svg)

**A modern, professional-grade Windows application for tracking time spent across different applications with a beautiful WPF interface.**

[Features](#-features) • [Architecture](#-architecture) • [Installation](#-installation) • [Usage](#-usage) • [Development](#-development-setup) • [License](#-license)

</div>

---

## 📋 Overview

Time Tracker Pro is a sophisticated desktop application that monitors and tracks time spent on various Windows applications in real-time. Built with a modern **C# WPF** frontend and **Python FastAPI** backend, it offers enterprise-grade performance with consumer-friendly design.

### ✨ Key Highlights

- **🎨 Modern Material Design UI** - Stunning glassmorphism interface with gradient themes
- **⚡ Real-Time Tracking** - Instant updates via WebSocket connection
- **📊 Interactive Visualizations** - Beautiful charts and statistics
- **🔒 Privacy-Focused** - Auto-pause on private browsing detection
- **📅 Historical Data** - View and analyze past tracking data
- **🎯 System Tray Integration** - Unobtrusive background operation
- **⌨️ Global Hotkeys** - Quick control without switching windows

---

## 🏗️ Architecture

Time Tracker Pro follows a **modern client-server architecture** with clear separation of concerns:

```
┌─────────────────────────────────────────────────────────────────┐
│                     TIME TRACKER PRO v2.0                        │
└─────────────────────────────────────────────────────────────────┘

┌──────────────────────────┐          ┌──────────────────────────┐
│   C# WPF FRONTEND        │          │   PYTHON BACKEND         │
│   (Windows .NET 8.0)     │          │   (FastAPI REST API)     │
├──────────────────────────┤          ├──────────────────────────┤
│                          │          │                          │
│  ┌────────────────────┐  │          │  ┌────────────────────┐  │
│  │  MainWindow.xaml   │  │          │  │   api_server.py    │  │
│  │  Material Design   │  │          │  │   FastAPI Server   │  │
│  │  WPF Controls      │  │          │  │   REST Endpoints   │  │
│  └────────────────────┘  │          │  └────────────────────┘  │
│                          │          │                          │
│  ┌────────────────────┐  │          │  ┌────────────────────┐  │
│  │   ApiService.cs    │◄─┼─HTTP────►│  │   tracker.py       │  │
│  │   REST Client      │  │          │  │   Core Tracking    │  │
│  │   WebSocket Client │◄─┼─WS──────►│  │   Windows API      │  │
│  └────────────────────┘  │          │  │   Process Monitor  │  │
│                          │          │  └────────────────────┘  │
│  ┌────────────────────┐  │          │                          │
│  │  LiveCharts        │  │          │  ┌────────────────────┐  │
│  │  Data Visualization│  │          │  │  DataManager       │  │
│  └────────────────────┘  │          │  │  JSON Storage      │  │
│                          │          │  └────────────────────┘  │
└──────────────────────────┘          └──────────────────────────┘
         │                                        │
         │                                        │
         └────────── Port 8000 (HTTP/WS) ────────┘

┌─────────────────────────────────────────────────────────────────┐
│                        DATA STORAGE                              │
├─────────────────────────────────────────────────────────────────┤
│  📁 %USERPROFILE%\TimeTracker\tracking_data.json                │
│     {                                                            │
│       "2025-12-30": {                                            │
│         "chrome.exe": 3600.5,                                    │
│         "Code.exe": 7200.3,                                      │
│         ...                                                      │
│       }                                                          │
│     }                                                            │
└─────────────────────────────────────────────────────────────────┘
```

### Communication Protocol

**HTTP REST API** (Port 8000):
- `GET /` - Health check
- `GET /api/status` - Get tracker status
- `POST /api/start` - Start tracking
- `POST /api/stop` - Stop tracking
- `POST /api/pause` - Toggle pause/resume
- `GET /api/today` - Get today's data
- `GET /api/history/dates` - Get available dates
- `GET /api/history/{date}` - Get historical data

**WebSocket** (Port 8000):
- `/ws/updates` - Real-time activity and time updates

---

## 🎯 Features

### Core Functionality

#### 📊 Real-Time Activity Tracking
- Monitors active window every second
- Tracks time spent per application (by process name)
- Accumulates time data throughout the day
- Auto-saves data every 30 seconds

#### 🎨 Modern User Interface
- **Material Design** themed WPF application
- **Glassmorphism** effects with gradient backgrounds
- **Interactive charts** showing time distribution
- **Responsive layout** that adapts to window size
- **Dark theme** optimized for extended use

#### 📈 Data Visualization
- **Today View**: Live table of all applications with time and percentage
- **Pie Chart**: Visual representation of time distribution
- **Statistics Cards**: Total time, app count, most used app, current status
- **Historical Data**: View past days' tracking with date selector

#### 🔒 Privacy Features
- **Private Browsing Detection**: Auto-pause when InPrivate/Incognito detected
  - Microsoft Edge (InPrivate)
  - Google Chrome (Incognito)
  - Mozilla Firefox (Private Browsing)
  - Safari (Private Window)
- **Local Storage Only**: All data stored on your machine
- **No Cloud Sync**: Complete privacy and control

#### ⌨️ Keyboard Shortcuts
- `Ctrl + P` - Pause/Resume tracking
- `Ctrl + R` - Resume tracking (alternative)
- `Ctrl + Shift + Q` - Stop tracking and exit

#### 🖥️ System Integration
- **System Tray**: Minimize to tray for unobtrusive operation
- **Auto-Start**: Option to start minimized
- **Background Mode**: Runs silently in the background

---

## 💻 Installation

### Prerequisites

#### For Running the Application:

**Python Backend:**
- Python 3.8 or higher
- pip (Python package manager)

**.NET Frontend:**
- .NET 8.0 SDK or Runtime
- Windows 10/11 (64-bit)

### Quick Start

#### 1️⃣ Clone the Repository
```powershell
git clone https://github.com/yourusername/App-Time-Tracker.git
cd App-Time-Tracker
```

#### 2️⃣ Setup Python Backend

```powershell
# Create virtual environment (recommended)
python -m venv venv
.\venv\Scripts\Activate.ps1

# Install dependencies
pip install -r requirements.txt
```

#### 3️⃣ Build C# Frontend

```powershell
cd frontend-wpf
dotnet restore
dotnet build
```

---

## 🚀 Usage

### Starting the Application

#### Option 1: Manual Start (Recommended for First Time)

**Terminal 1 - Start Python Backend:**
```powershell
# Activate virtual environment
.\venv\Scripts\Activate.ps1

# Start FastAPI server
python backend\api_server.py
```

You should see:
```
INFO:     Started server process
INFO:     Uvicorn running on http://127.0.0.1:8000
INFO:     Application startup complete.
```

**Terminal 2 - Start C# Frontend:**
```powershell
cd frontend-wpf
dotnet run
```

Or run the compiled executable:
```powershell
.\frontend-wpf\bin\Debug\net8.0-windows\TimeTracker.exe
```

#### Option 2: Create Startup Scripts

**Create `start-backend.bat`:**
```batch
@echo off
cd /d "%~dp0"
call venv\Scripts\activate.bat
python backend\api_server.py
pause
```

**Create `start-frontend.bat`:**
```batch
@echo off
cd /d "%~dp0frontend-wpf"
dotnet run
```

### Using the Application

1. **First Launch**: 
   - Start the backend first (it will begin tracking automatically)
   - Start the frontend - it will connect to the backend automatically
   - The connection indicator turns **green** when connected

2. **Today View**:
   - See real-time list of all applications being tracked
   - View time spent and percentage for each app
   - Interactive pie chart shows time distribution

3. **History View**:
   - Select any previous date from dropdown
   - View historical tracking data
   - Analyze past usage patterns

4. **Controls**:
   - **Pause/Resume**: Stop tracking temporarily
   - **Refresh**: Manually update data from backend
   - **Minimize**: Send to system tray

5. **System Tray**:
   - Application can run in background
   - Double-click tray icon to show/hide window
   - Right-click for context menu

### Keyboard Shortcuts

While application is running (global hotkeys):
- `Ctrl + P` → Pause/Resume tracking
- `Ctrl + R` → Resume tracking
- `Ctrl + Shift + Q` → Stop tracking

---

## 🛠️ Development Setup

### Project Structure

```
App-Time-Tracker/
│
├── backend/                    # Python FastAPI Backend
│   ├── api_server.py          # FastAPI REST API server
│   ├── tracker.py             # Core tracking logic
│   └── __pycache__/           # Python cache
│
├── frontend-wpf/              # C# WPF Frontend
│   ├── Services/              
│   │   └── ApiService.cs      # Backend API communication
│   ├── Views/
│   │   ├── MainWindow.xaml    # Main UI layout
│   │   └── MainWindow.xaml.cs # UI logic
│   ├── Styles/
│   │   └── CustomStyles.xaml  # Custom XAML styles
│   ├── App.xaml               # Application resources
│   ├── App.xaml.cs            # Application entry
│   └── TimeTrackerWPF.csproj  # Project file
│
├── requirements.txt           # Python dependencies
├── README.md                  # This file
├── LICENSE                    # GNU GPL v3.0
└── run.bat                    # Legacy run script (deprecated)
```

### Technology Stack

#### Backend (Python)
| Technology | Purpose | Version |
|------------|---------|---------|
| **FastAPI** | REST API framework | ≥0.104.0 |
| **Uvicorn** | ASGI server | ≥0.24.0 |
| **Pydantic** | Data validation | ≥2.5.0 |
| **psutil** | Process management | ≥5.9.0 |
| **pywin32** | Windows API access | ≥305 |
| **keyboard** | Global hotkey detection | ≥0.13.5 |
| **pygetwindow** | Window title retrieval | ≥0.0.9 |

#### Frontend (C#)
| Technology | Purpose | Version |
|------------|---------|---------|
| **.NET** | Application framework | 8.0 |
| **WPF** | UI framework | Built-in |
| **Material Design** | UI components | 4.9.0 |
| **LiveCharts** | Data visualization | 0.9.7 |
| **Newtonsoft.Json** | JSON serialization | 13.0.3 |

### Development Workflow

#### Backend Development

1. **Setup Development Environment:**
```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

2. **Run Backend in Development Mode:**
```powershell
# With auto-reload for development
uvicorn backend.api_server:app --reload --host 127.0.0.1 --port 8000
```

3. **API Documentation:**
Visit http://127.0.0.1:8000/docs for interactive Swagger UI documentation

#### Frontend Development

1. **Setup Development Environment:**
```powershell
# Install .NET 8.0 SDK from microsoft.com/dotnet
cd frontend-wpf
dotnet restore
```

2. **Run Frontend in Development Mode:**
```powershell
dotnet run
```

3. **Hot Reload:**
```powershell
dotnet watch run
```

4. **Build Release Version:**
```powershell
dotnet publish -c Release -r win-x64 --self-contained
```

### Adding New Features

#### Adding New Backend Endpoint

1. Edit `backend/api_server.py`
2. Add new endpoint function:
```python
@app.get("/api/new-feature")
async def new_feature():
    # Implementation
    return {"data": "value"}
```

#### Adding New Frontend Feature

1. Edit `frontend-wpf/Services/ApiService.cs` to add API call
2. Update `frontend-wpf/Views/MainWindow.xaml` for UI
3. Add logic in `frontend-wpf/Views/MainWindow.xaml.cs`

### Testing

#### Backend Testing
```powershell
# Test API health
Invoke-RestMethod -Uri http://127.0.0.1:8000/ -Method GET

# Test today's data
Invoke-RestMethod -Uri http://127.0.0.1:8000/api/today -Method GET

# Test pause/resume
Invoke-RestMethod -Uri http://127.0.0.1:8000/api/pause -Method POST
```

#### Frontend Testing
1. Run backend
2. Run frontend with debugger in Visual Studio or VS Code
3. Set breakpoints in code-behind files
4. Test WebSocket connection by monitoring network traffic

---

## 🔧 Configuration

### Backend Configuration

Edit `backend/api_server.py`:
```python
# Change server host/port
run_server(host="0.0.0.0", port=8080)

# Change data storage location
# Edit DataManager class in tracker.py
self.data_dir = Path.home() / "CustomFolder"
```

### Frontend Configuration

Edit in Settings tab or modify `frontend-wpf/App.xaml.cs`:
```csharp
// Change API URL
ApiService = new ApiService("http://127.0.0.1:8080");
```

### System Requirements

**Minimum:**
- Windows 10 (64-bit)
- 4 GB RAM
- 100 MB disk space
- .NET 8.0 Runtime
- Python 3.8+

**Recommended:**
- Windows 11 (64-bit)
- 8 GB RAM
- 200 MB disk space
- .NET 8.0 SDK
- Python 3.10+

---

## 📊 Data Storage

### Storage Location
```
%USERPROFILE%\TimeTracker\tracking_data.json
```

Example: `C:\Users\YourName\TimeTracker\tracking_data.json`

### Data Format
```json
{
  "2025-12-30": {
    "chrome.exe": 3600.5,
    "Code.exe": 7200.3,
    "spotify.exe": 1800.2
  },
  "2025-12-29": {
    "chrome.exe": 5400.1,
    "Code.exe": 9000.5
  }
}
```

### Backup and Export

**Manual Backup:**
```powershell
# Backup current data
Copy-Item "$env:USERPROFILE\TimeTracker\tracking_data.json" .\backup\

# Restore from backup
Copy-Item .\backup\tracking_data.json "$env:USERPROFILE\TimeTracker\"
```

---

## 🐛 Troubleshooting

### Common Issues

#### Backend Won't Start

**Problem:** `ModuleNotFoundError: No module named 'fastapi'`
```powershell
# Solution: Install dependencies
pip install -r requirements.txt
```

**Problem:** `Address already in use`
```powershell
# Solution: Kill process on port 8000
netstat -ano | findstr :8000
taskkill /PID <PID> /F
```

#### Frontend Won't Connect

**Problem:** Connection indicator stays red

1. Verify backend is running:
```powershell
Invoke-RestMethod http://127.0.0.1:8000/
```

2. Check firewall isn't blocking port 8000
3. Verify correct API URL in Settings tab

#### Data Not Saving

**Problem:** Data resets on restart

- Check write permissions to `%USERPROFILE%\TimeTracker\`
- Verify backend didn't crash (check console output)
- Look for error messages in backend terminal

### Getting Help

- **Issues**: [GitHub Issues](https://github.com/yourusername/App-Time-Tracker/issues)
- **Discussions**: [GitHub Discussions](https://github.com/yourusername/App-Time-Tracker/discussions)

---

## 🚧 Future Enhancements

- [ ] Export data to CSV/Excel
- [ ] Application categorization (Productivity, Entertainment, etc.)
- [ ] Weekly/Monthly reports with trends
- [ ] Goal setting and productivity alerts
- [ ] Multi-monitor support
- [ ] Cloud sync (optional)
- [ ] Mobile companion app
- [ ] Browser extension for detailed website tracking

---

## 📄 License

This project is licensed under the **GNU General Public License v3.0**.

```
Time Tracker Pro - Application Time Tracking Software
Copyright (C) 2025  Your Name

This program is free software: you can redistribute it and/or modify
it under the terms of the GNU General Public License as published by
the Free Software Foundation, either version 3 of the License, or
(at your option) any later version.

This program is distributed in the hope that it will be useful,
but WITHOUT ANY WARRANTY; without even the implied warranty of
MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
GNU General Public License for more details.

You should have received a copy of the GNU General Public License
along with this program.  If not, see <https://www.gnu.org/licenses/>.
```

See [LICENSE](LICENSE) file for full text.

---

## 🤝 Contributing

Contributions are welcome! Please follow these guidelines:

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/AmazingFeature`)
3. Commit your changes (`git commit -m 'Add some AmazingFeature'`)
4. Push to the branch (`git push origin feature/AmazingFeature`)
5. Open a Pull Request

### Contribution Areas

- 🐛 Bug fixes
- ✨ New features
- 📝 Documentation improvements
- 🎨 UI/UX enhancements
- ⚡ Performance optimizations
- 🧪 Test coverage

---

## 👨‍💻 Author

**Your Name**  
GitHub: [@yourusername](https://github.com/yourusername)

---

## 🙏 Acknowledgments

- **Material Design In XAML** - Beautiful UI components
- **LiveCharts** - Excellent charting library
- **FastAPI** - Amazing Python web framework
- **PyQt6** - Original inspiration for the project

---

## 📊 Project Stats

![GitHub stars](https://img.shields.io/github/stars/yourusername/App-Time-Tracker?style=social)
![GitHub forks](https://img.shields.io/github/forks/yourusername/App-Time-Tracker?style=social)
![GitHub watchers](https://img.shields.io/github/watchers/yourusername/App-Time-Tracker?style=social)

---

<div align="center">

**Made with ❤️ and ☕ for productivity enthusiasts**

[⬆ Back to Top](#-time-tracker-pro---advanced-application-time-tracking)

</div>
