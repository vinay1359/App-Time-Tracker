# ⚡ Quick Start Guide - Time Tracker Pro

## 🚀 Getting Started in 3 Steps

### Step 1: One-Time Setup
Run the setup script to install all dependencies:
```powershell
.\setup.bat
```

This will:
- Create Python virtual environment
- Install Python dependencies
- Build the C# WPF frontend
- Verify all requirements are met

### Step 2: Start the Backend
Open a **new PowerShell/Command Prompt window** and run:
```powershell
.\start-backend.bat
```

**Wait until you see:**
```
INFO:     Uvicorn running on http://127.0.0.1:8000
Time tracking started...
```

### Step 3: Start the Frontend
Open **another PowerShell/Command Prompt window** and run:
```powershell
.\start-frontend.bat
```

The beautiful WPF interface will launch and automatically connect to the backend!

---

## 🎯 Quick Tips

### First Time Running?
1. **Backend first, frontend second** - Always start backend before frontend
2. **Green indicator** - Connection indicator in bottom-left should turn green
3. **Check API** - Visit http://127.0.0.1:8000/docs to see API documentation

### Daily Usage
- **Start Tracking**: Backend auto-starts tracking when launched
- **Pause/Resume**: Click "PAUSE" button or press `Ctrl+P`
- **View History**: Switch to "HISTORY" tab and select date
- **Minimize**: Click minimize button to send to system tray

### Keyboard Shortcuts
- `Ctrl + P` - Pause/Resume tracking
- `Ctrl + R` - Resume tracking
- `Ctrl + Shift + Q` - Stop and exit

### Common Issues

**"Cannot connect to backend"**
- Ensure backend is running (start-backend.bat)
- Check http://127.0.0.1:8000 in browser
- Verify no firewall blocking port 8000

**"Python/dotnet not found"**
- Install Python 3.8+: https://www.python.org/downloads/
- Install .NET 8.0 SDK: https://dotnet.microsoft.com/download/dotnet/8.0

**"Module not found" errors**
- Run `.\setup.bat` again to reinstall dependencies
- Or manually: `pip install -r requirements.txt`

---

## 📁 Where is My Data?

All tracking data is stored locally at:
```
%USERPROFILE%\TimeTracker\tracking_data.json
```

Example: `C:\Users\YourName\TimeTracker\tracking_data.json`

### Backup Your Data
```powershell
# Create backup
Copy-Item "$env:USERPROFILE\TimeTracker\tracking_data.json" .\my-backup.json

# Restore from backup
Copy-Item .\my-backup.json "$env:USERPROFILE\TimeTracker\tracking_data.json"
```

---

## 🎨 What You'll See

### Main Interface
1. **Top Bar** - Title and window controls (minimize, maximize, close)
2. **Statistics Cards** - Total time, app count, most used app, status
3. **Current Activity** - Shows what app you're currently using
4. **Tabs**:
   - **TODAY** - Real-time tracking with data table and pie chart
   - **HISTORY** - View past days' data
   - **SETTINGS** - Configure API URL and preferences
5. **Control Bar** - Connection status, Pause/Resume, Refresh buttons

### Color Indicators
- 🟢 **Green** - Connected and tracking
- 🔴 **Red** - Disconnected from backend
- 🟡 **Yellow** - Paused
- 🔵 **Blue** - Private browsing detected (auto-paused)

---

## 🔄 Stopping the Application

### Graceful Shutdown
1. Close the frontend window (or click X button)
2. In backend terminal, press `Ctrl+C` to stop the server
3. Data is automatically saved before exit

### Emergency Stop
Press `Ctrl + Shift + Q` while frontend is active

---

## 📊 Understanding Your Data

### Today View
- **Application Column**: Name of the application (e.g., chrome.exe, Code.exe)
- **Time Column**: Hours, minutes, seconds spent
- **% Column**: Percentage of total time today
- **Pie Chart**: Visual representation of top 8 apps

### Time Format
- Format: `Xh Ym Zs` (hours, minutes, seconds)
- Example: `2h 34m 15s` = 2 hours, 34 minutes, 15 seconds

---

## 🛠️ Advanced Usage

### Running on Different Port
Edit `backend/api_server.py`, line at bottom:
```python
run_server(host="127.0.0.1", port=8080)  # Change port here
```

Then update frontend Settings tab with new URL: `http://127.0.0.1:8080`

### Development Mode
**Backend with auto-reload:**
```powershell
cd backend
uvicorn api_server:app --reload
```

**Frontend with hot reload:**
```powershell
cd frontend-wpf
dotnet watch run
```

### Build Standalone Executable
```powershell
cd frontend-wpf
dotnet publish -c Release -r win-x64 --self-contained -p:PublishSingleFile=true
```

Executable will be in: `frontend-wpf\bin\Release\net8.0-windows\win-x64\publish\`

---

## 📞 Need Help?

- 📖 **Full Documentation**: See [README.md](README.md)
- 🐛 **Report Issues**: [GitHub Issues](https://github.com/yourusername/App-Time-Tracker/issues)
- 💬 **Discussions**: [GitHub Discussions](https://github.com/yourusername/App-Time-Tracker/discussions)

---

## ✅ Checklist for Success

- [ ] Ran `setup.bat` successfully
- [ ] Backend starts without errors
- [ ] Frontend connects (green indicator)
- [ ] Can see current activity updating
- [ ] Data appears in Today tab
- [ ] Can pause/resume tracking
- [ ] Historical data loads

**All checked? You're all set! Happy tracking! 🎉**

---

<div align="center">

**Time Tracker Pro v2.0**  
*Track your time, boost your productivity*

</div>
