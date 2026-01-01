using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text.Json;
using System.Text.Json.Serialization;
using System.Threading.Tasks;
using System.Globalization;

namespace TimeTrackerWPF.Services
{
    /// <summary>
    /// Local storage service for persisting time tracking data on user's device.
    /// All data is stored in JSON files in the user's AppData/Local folder.
    /// This ensures complete privacy - no data leaves the user's computer.
    /// </summary>
    public class LocalStorageService
    {
        private readonly string _dataDirectory;
        private readonly string _dailyDataDirectory;
        private readonly string _settingsFile;
        private readonly JsonSerializerOptions _jsonOptions;

        private static LocalStorageService? _instance;
        public static LocalStorageService Instance => _instance ??= new LocalStorageService();

        public LocalStorageService()
        {
            // Store data in user's local app data folder
            _dataDirectory = Path.Combine(
                Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
                "TimeTracker"
            );
            
            _dailyDataDirectory = Path.Combine(_dataDirectory, "daily");
            _settingsFile = Path.Combine(_dataDirectory, "settings.json");

            // Ensure directories exist
            Directory.CreateDirectory(_dataDirectory);
            Directory.CreateDirectory(_dailyDataDirectory);

            _jsonOptions = new JsonSerializerOptions
            {
                WriteIndented = true,
                PropertyNameCaseInsensitive = true
            };
        }

        #region Daily Data Operations

        /// <summary>
        /// Save tracking data for a specific date
        /// </summary>
        public async Task SaveDailyDataAsync(DateTime date, DailyTrackingData data)
        {
            var fileName = GetDailyFileName(date);
            var filePath = Path.Combine(_dailyDataDirectory, fileName);
            
            var json = JsonSerializer.Serialize(data, _jsonOptions);
            await File.WriteAllTextAsync(filePath, json);
        }

        /// <summary>
        /// Load tracking data for a specific date
        /// </summary>
        public async Task<DailyTrackingData?> LoadDailyDataAsync(DateTime date)
        {
            var fileName = GetDailyFileName(date);
            var filePath = Path.Combine(_dailyDataDirectory, fileName);

            if (!File.Exists(filePath))
                return null;

            try
            {
                var json = await File.ReadAllTextAsync(filePath);
                return JsonSerializer.Deserialize<DailyTrackingData>(json, _jsonOptions);
            }
            catch (Exception ex)
            {
                Console.WriteLine($"Error loading daily data: {ex.Message}");
                return null;
            }
        }

        /// <summary>
        /// Get today's tracking data, creating new if doesn't exist
        /// </summary>
        public async Task<DailyTrackingData> GetOrCreateTodayDataAsync()
        {
            var today = DateTime.Today;
            var data = await LoadDailyDataAsync(today);
            
            if (data == null)
            {
                data = new DailyTrackingData
                {
                    Date = today,
                    TotalTimeTracked = 0,
                    LastUpdated = DateTime.Now,
                    Apps = new List<AppTrackingEntry>(),
                    Timeline = new List<TimelineEntry>()
                };
                await SaveDailyDataAsync(today, data);
            }
            
            return data;
        }

        /// <summary>
        /// Update app usage time for today
        /// </summary>
        public async Task UpdateAppTimeAsync(string appName, string windowTitle, double secondsToAdd)
        {
            var data = await GetOrCreateTodayDataAsync();
            
            var existingApp = data.Apps.FirstOrDefault(a => 
                a.ProcessName.Equals(appName, StringComparison.OrdinalIgnoreCase));

            if (existingApp != null)
            {
                existingApp.TimeSpentSeconds += secondsToAdd;
                existingApp.LastActiveTime = DateTime.Now;
            }
            else
            {
                data.Apps.Add(new AppTrackingEntry
                {
                    ProcessName = appName,
                    TimeSpentSeconds = secondsToAdd,
                    FirstSeen = DateTime.Now,
                    LastActiveTime = DateTime.Now,
                    Category = CategorizeApp(appName)
                });
            }

            // Add timeline entry
            data.Timeline.Add(new TimelineEntry
            {
                StartTime = DateTime.Now.AddSeconds(-secondsToAdd),
                EndTime = DateTime.Now,
                ProcessName = appName,
                WindowTitle = windowTitle,
                Category = CategorizeApp(appName)
            });

            // Recalculate percentages
            var totalTime = data.Apps.Sum(a => a.TimeSpentSeconds);
            foreach (var app in data.Apps)
            {
                app.Percentage = totalTime > 0 ? (app.TimeSpentSeconds / totalTime) * 100 : 0;
            }

            data.TotalTimeTracked = totalTime;
            data.LastUpdated = DateTime.Now;

            await SaveDailyDataAsync(DateTime.Today, data);
        }

        /// <summary>
        /// Get list of dates that have tracking data
        /// </summary>
        public List<DateTime> GetAvailableDates()
        {
            var dates = new List<DateTime>();
            
            if (!Directory.Exists(_dailyDataDirectory))
                return dates;

            var files = Directory.GetFiles(_dailyDataDirectory, "*.json");
            foreach (var file in files)
            {
                var fileName = Path.GetFileNameWithoutExtension(file);
                if (DateTime.TryParseExact(fileName, "yyyy-MM-dd", null, 
                    System.Globalization.DateTimeStyles.None, out var date))
                {
                    dates.Add(date);
                }
            }

            return dates.OrderByDescending(d => d).ToList();
        }

        /// <summary>
        /// Get weekly summary data
        /// </summary>
        public async Task<WeeklySummary> GetWeeklySummaryAsync()
        {
            var summary = new WeeklySummary
            {
                DailyTotals = new Dictionary<DayOfWeek, double>(),
                TopApps = new List<AppSummary>()
            };

            var appTotals = new Dictionary<string, double>();
            var startOfWeek = DateTime.Today.AddDays(-(int)DateTime.Today.DayOfWeek);

            for (int i = 0; i < 7; i++)
            {
                var date = startOfWeek.AddDays(i);
                var dayData = await LoadDailyDataAsync(date);
                
                if (dayData != null)
                {
                    summary.DailyTotals[date.DayOfWeek] = dayData.TotalTimeTracked;
                    summary.TotalTimeSeconds += dayData.TotalTimeTracked;

                    foreach (var app in dayData.Apps)
                    {
                        if (appTotals.ContainsKey(app.ProcessName))
                            appTotals[app.ProcessName] += app.TimeSpentSeconds;
                        else
                            appTotals[app.ProcessName] = app.TimeSpentSeconds;
                    }
                }
                else
                {
                    summary.DailyTotals[date.DayOfWeek] = 0;
                }
            }

            // Get top apps
            summary.TopApps = appTotals
                .OrderByDescending(kvp => kvp.Value)
                .Take(10)
                .Select(kvp => new AppSummary
                {
                    AppName = kvp.Key,
                    TotalSeconds = kvp.Value,
                    Percentage = summary.TotalTimeSeconds > 0 
                        ? (kvp.Value / summary.TotalTimeSeconds) * 100 : 0
                })
                .ToList();

            // Find most active day
            if (summary.DailyTotals.Any(d => d.Value > 0))
            {
                summary.MostActiveDay = summary.DailyTotals
                    .OrderByDescending(d => d.Value)
                    .First().Key;
            }

            summary.AverageDailySeconds = summary.TotalTimeSeconds / 7;

            return summary;
        }

        #endregion

        #region Settings Operations

        public async Task SaveSettingsAsync(AppSettings settings)
        {
            var json = JsonSerializer.Serialize(settings, _jsonOptions);
            await File.WriteAllTextAsync(_settingsFile, json);
        }

        public async Task<AppSettings> LoadSettingsAsync()
        {
            if (!File.Exists(_settingsFile))
                return new AppSettings();

            try
            {
                var json = await File.ReadAllTextAsync(_settingsFile);
                return JsonSerializer.Deserialize<AppSettings>(json, _jsonOptions) ?? new AppSettings();
            }
            catch
            {
                return new AppSettings();
            }
        }

        #endregion

        #region Helpers

        private string GetDailyFileName(DateTime date)
        {
            return $"{date:yyyy-MM-dd}.json";
        }

        private string CategorizeApp(string appName)
        {
            var name = appName.ToLower();
            
            // Productive apps
            if (name.Contains("code") || name.Contains("visual studio") || 
                name.Contains("intellij") || name.Contains("pycharm") ||
                name.Contains("eclipse") || name.Contains("sublime"))
                return "Development";
            
            if (name.Contains("word") || name.Contains("excel") || 
                name.Contains("powerpoint") || name.Contains("outlook") ||
                name.Contains("teams") || name.Contains("notion") ||
                name.Contains("onenote"))
                return "Productivity";

            if (name.Contains("chrome") || name.Contains("firefox") || 
                name.Contains("edge") || name.Contains("safari"))
                return "Browser";

            // Communication
            if (name.Contains("slack") || name.Contains("discord") || 
                name.Contains("zoom") || name.Contains("skype") ||
                name.Contains("telegram") || name.Contains("whatsapp"))
                return "Communication";

            // Entertainment
            if (name.Contains("spotify") || name.Contains("netflix") || 
                name.Contains("youtube") || name.Contains("twitch") ||
                name.Contains("vlc") || name.Contains("music"))
                return "Entertainment";

            // Gaming
            if (name.Contains("steam") || name.Contains("game") || 
                name.Contains("epic") || name.Contains("origin"))
                return "Gaming";

            return "Other";
        }

        /// <summary>
        /// Export all data as a JSON string for backup
        /// </summary>
        public async Task<string> ExportAllDataAsync()
        {
            var allData = new ExportData
            {
                ExportDate = DateTime.Now,
                Settings = await LoadSettingsAsync(),
                DailyData = new List<DailyTrackingData>()
            };

            foreach (var date in GetAvailableDates())
            {
                var dayData = await LoadDailyDataAsync(date);
                if (dayData != null)
                    allData.DailyData.Add(dayData);
            }

            return JsonSerializer.Serialize(allData, _jsonOptions);
        }

        /// <summary>
        /// Export all data to a specific file path
        /// </summary>
        public async Task<string> ExportAllDataToFileAsync(string exportPath)
        {
            var json = await ExportAllDataAsync();
            var fileName = $"TimeTracker_Export_{DateTime.Now:yyyy-MM-dd_HHmmss}.json";
            var fullPath = Path.Combine(exportPath, fileName);
            await File.WriteAllTextAsync(fullPath, json);
            
            return fullPath;
        }

        /// <summary>
        /// Clear all tracking data
        /// </summary>
        public void ClearAllData()
        {
            if (Directory.Exists(_dailyDataDirectory))
            {
                foreach (var file in Directory.GetFiles(_dailyDataDirectory, "*.json"))
                {
                    File.Delete(file);
                }
            }
        }

        public string GetDataDirectory() => _dataDirectory;

        #endregion
    }

    #region Data Models

    public class DailyTrackingData
    {
        [JsonPropertyName("Date")]
        [JsonConverter(typeof(DateOnlyJsonConverter))]
        public DateTime Date { get; set; }
        
        [JsonPropertyName("TotalTimeTracked")]
        public double TotalTimeTracked { get; set; }
        
        // Alias for compatibility
        public double TotalTimeSeconds 
        { 
            get => TotalTimeTracked; 
            set => TotalTimeTracked = value; 
        }
        
        [JsonPropertyName("LastUpdated")]
        public DateTime LastUpdated { get; set; }
        
        [JsonPropertyName("Apps")]
        public List<AppTrackingEntry> Apps { get; set; } = new();
        
        [JsonPropertyName("Timeline")]
        public List<TimelineEntry> Timeline { get; set; } = new();
        
        // Alias for compatibility
        public List<TimelineEntry> TimelineEntries 
        { 
            get => Timeline; 
            set => Timeline = value; 
        }
    }

    public class AppTrackingEntry
    {
        [JsonPropertyName("ProcessName")]
        public string ProcessName { get; set; } = "";
        
        // Alias for AppName
        public string AppName 
        { 
            get => ProcessName; 
            set => ProcessName = value; 
        }
        
        [JsonPropertyName("TimeSpentSeconds")]
        public double TimeSpentSeconds { get; set; }
        
        // Alias for TimeSeconds
        public double TimeSeconds 
        { 
            get => TimeSpentSeconds; 
            set => TimeSpentSeconds = value; 
        }
        
        [JsonPropertyName("Category")]
        public string Category { get; set; } = "Other";
        
        [JsonPropertyName("LastActiveTime")]
        public DateTime LastActiveTime { get; set; }
        
        // Aliases for compatibility
        public DateTime FirstSeen { get; set; }
        public DateTime LastActive 
        { 
            get => LastActiveTime; 
            set => LastActiveTime = value; 
        }
        
        public double Percentage { get; set; }
    }

    public class TimelineEntry
    {
        [JsonPropertyName("StartTime")]
        public DateTime StartTime { get; set; }
        
        [JsonPropertyName("EndTime")]
        public DateTime EndTime { get; set; }
        
        [JsonPropertyName("ProcessName")]
        public string ProcessName { get; set; } = "";
        
        // Alias for AppName
        public string AppName 
        { 
            get => ProcessName; 
            set => ProcessName = value; 
        }
        
        [JsonPropertyName("WindowTitle")]
        public string WindowTitle { get; set; } = "";
        
        [JsonPropertyName("Category")]
        public string Category { get; set; } = "Other";
        
        // Legacy support
        public DateTime Timestamp 
        { 
            get => StartTime; 
            set => StartTime = value; 
        }
        
        public double DurationSeconds 
        { 
            get => (EndTime - StartTime).TotalSeconds; 
            set => EndTime = StartTime.AddSeconds(value); 
        }
    }

    public class WeeklySummary
    {
        public double TotalTimeSeconds { get; set; }
        
        // Alias for TotalTime
        public double TotalTime 
        { 
            get => TotalTimeSeconds; 
            set => TotalTimeSeconds = value; 
        }
        
        public double AverageDailySeconds { get; set; }
        public DayOfWeek MostActiveDay { get; set; }
        public Dictionary<DayOfWeek, double> DailyTotals { get; set; } = new();
        public List<AppSummary> TopApps { get; set; } = new();
    }

    public class AppSummary
    {
        public string AppName { get; set; } = "";
        public double TotalSeconds { get; set; }
        public double Percentage { get; set; }
    }

    public class AppSettings
    {
        public bool StartWithWindows { get; set; } = false;
        public bool MinimizeToTray { get; set; } = true;
        public bool DarkMode { get; set; } = false;
        public bool TrackIdleTime { get; set; } = true;
        public int IdleTimeoutMinutes { get; set; } = 5;
        public int UpdateIntervalSeconds { get; set; } = 1;
        public List<string> IgnoredApps { get; set; } = new();
        public Dictionary<string, string> AppCategories { get; set; } = new();
    }

    public class ExportData
    {
        public DateTime ExportDate { get; set; }
        public AppSettings Settings { get; set; } = new();
        public List<DailyTrackingData> DailyData { get; set; } = new();
    }

    #endregion

    #region Custom JSON Converters

    /// <summary>
    /// Custom JSON converter to serialize DateTime as ISO date string (YYYY-MM-DD)
    /// </summary>
    public class DateOnlyJsonConverter : JsonConverter<DateTime>
    {
        private const string DateFormat = "yyyy-MM-dd";

        public override DateTime Read(ref Utf8JsonReader reader, Type typeToConvert, JsonSerializerOptions options)
        {
            var dateString = reader.GetString();
            if (string.IsNullOrEmpty(dateString))
                return DateTime.MinValue;

            // Try parsing ISO date format first
            if (DateTime.TryParseExact(dateString, DateFormat, CultureInfo.InvariantCulture, 
                DateTimeStyles.None, out var date))
            {
                return date.Date;
            }

            // Fallback to standard parsing (handles datetime with time)
            if (DateTime.TryParse(dateString, out var fallbackDate))
            {
                return fallbackDate.Date;
            }

            return DateTime.MinValue;
        }

        public override void Write(Utf8JsonWriter writer, DateTime value, JsonSerializerOptions options)
        {
            // Write date only in ISO format (YYYY-MM-DD)
            writer.WriteStringValue(value.ToString(DateFormat, CultureInfo.InvariantCulture));
        }
    }

    #endregion
}
