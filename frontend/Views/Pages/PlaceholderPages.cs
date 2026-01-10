using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Linq;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Input;
using System.Windows.Media;
using TimeTrackerWPF.Services;

namespace TimeTrackerWPF.Views.Pages
{
    public partial class ApplicationsPage : Page
    {
        private readonly ApiService _apiService;
        private readonly LocalStorageService _localStorage;
        private List<AppUsageData> _allApps = new();
        private string _currentSort = "Time";

        public ApplicationsPage(ApiService apiService)
        {
            InitializeComponent();
            _apiService = apiService;
            _localStorage = LocalStorageService.Instance;
            Loaded += ApplicationsPage_Loaded;
        }

        private async void ApplicationsPage_Loaded(object sender, RoutedEventArgs e)
        {
            await LoadAppsAsync();
        }

        private async System.Threading.Tasks.Task LoadAppsAsync()
        {
            try
            {
                // Try to load from local storage first
                var todayData = await _localStorage.GetOrCreateTodayDataAsync();
                
                if (todayData != null && todayData.Apps.Count > 0)
                {
                    double totalTime = todayData.Apps.Sum(a => a.TimeSpentSeconds);
                    _allApps = todayData.Apps.Select(app => new AppUsageData
                    {
                        AppName = app.ProcessName,
                        TimeSeconds = app.TimeSpentSeconds,
                        TimeFormatted = FormatTime(app.TimeSpentSeconds),
                        Percentage = totalTime > 0 ? (app.TimeSpentSeconds / totalTime) * 100 : 0,
                        PercentageFormatted = totalTime > 0 ? $"{(app.TimeSpentSeconds / totalTime) * 100:F1}%" : "0%",
                        AppIcon = GetAppIcon(app.ProcessName),
                        Category = app.Category
                    }).ToList();
                }
                else
                {
                    // Fall back to API
                    var apiData = await _apiService.GetTodayDataAsync();
                    if (apiData != null && apiData.Apps != null)
                    {
                        _allApps = apiData.Apps.Select(app => new AppUsageData
                        {
                            AppName = app.AppName,
                            TimeSeconds = app.TimeSeconds,
                            TimeFormatted = FormatTime(app.TimeSeconds),
                            Percentage = app.Percentage,
                            PercentageFormatted = $"{app.Percentage:F1}%",
                            AppIcon = GetAppIcon(app.AppName)
                        }).ToList();
                    }
                }

                if (FindName("TotalAppsText") is TextBlock totalText)
                    totalText.Text = $"{_allApps.Count} Applications Tracked";
                
                ApplySortAndFilter();
            }
            catch (Exception ex)
            {
                Debug.WriteLine($"Error loading apps: {ex.Message}");
            }
        }

        private void ApplySortAndFilter()
        {
            var filtered = _allApps.AsEnumerable();

            // Apply search filter
            var searchBox = FindName("SearchBox") as TextBox;
            if (searchBox != null && !string.IsNullOrWhiteSpace(searchBox.Text))
            {
                var searchText = searchBox.Text.ToLower();
                filtered = filtered.Where(a => a.AppName.ToLower().Contains(searchText));
            }

            // Apply sort
            filtered = _currentSort switch
            {
                "Name" => filtered.OrderBy(a => a.AppName),
                "Category" => filtered.OrderBy(a => a.Category).ThenByDescending(a => a.TimeSeconds),
                _ => filtered.OrderByDescending(a => a.TimeSeconds)
            };

            if (FindName("AppsItemsControl") is ItemsControl appsControl)
                appsControl.ItemsSource = filtered.ToList();
        }

        private void SearchBox_TextChanged(object sender, TextChangedEventArgs e)
        {
            ApplySortAndFilter();
        }

        private void Sort_Changed(object sender, RoutedEventArgs e)
        {
            if (sender is RadioButton rb)
            {
                _currentSort = rb.Content?.ToString() ?? "Time";
                ApplySortAndFilter();
            }
        }

        private void AppCard_MouseEnter(object sender, MouseEventArgs e)
        {
            if (sender is Border border)
            {
                border.Background = new SolidColorBrush(
                    (Color)ColorConverter.ConvertFromString("#F8F9FA"));
            }
        }

        private void AppCard_MouseLeave(object sender, MouseEventArgs e)
        {
            if (sender is Border border)
            {
                border.Background = Brushes.White;
            }
        }

        private string FormatTime(double seconds)
        {
            var ts = TimeSpan.FromSeconds(seconds);
            if (ts.TotalHours >= 1)
                return $"{(int)ts.TotalHours}h {ts.Minutes}m";
            return $"{ts.Minutes}m {ts.Seconds}s";
        }

        private string GetAppIcon(string appName)
        {
            var name = appName.ToLower();
            if (name.Contains("chrome")) return "🌐";
            if (name.Contains("code") || name.Contains("visual studio")) return "💻";
            if (name.Contains("spotify")) return "🎵";
            if (name.Contains("discord")) return "💬";
            if (name.Contains("slack")) return "💼";
            if (name.Contains("notion")) return "📝";
            if (name.Contains("explorer")) return "📁";
            if (name.Contains("outlook") || name.Contains("mail")) return "📧";
            return "📱";
        }

        public async void RefreshData()
        {
            await LoadAppsAsync();
        }
    }

    public partial class TimelinePage : Page
    {
        private readonly ApiService _apiService;
        private readonly LocalStorageService _localStorage;

        public TimelinePage(ApiService apiService)
        {
            InitializeComponent();
            _apiService = apiService;
            _localStorage = LocalStorageService.Instance;
            Loaded += TimelinePage_Loaded;
        }

        private async void TimelinePage_Loaded(object sender, RoutedEventArgs e)
        {
            await LoadTimelineAsync();
        }

        private async System.Threading.Tasks.Task LoadTimelineAsync()
        {
            try
            {
                var todayData = await _localStorage.GetOrCreateTodayDataAsync();
                var timelineItems = new List<TimelineItem>();

                if (todayData != null && todayData.Timeline.Count > 0)
                {
                    // Group timeline entries by hour for a cleaner view
                    var groupedByHour = todayData.Timeline
                        .OrderByDescending(t => t.StartTime)
                        .GroupBy(t => new DateTime(t.StartTime.Year, t.StartTime.Month, t.StartTime.Day, t.StartTime.Hour, 0, 0))
                        .Take(50);

                    foreach (var hourGroup in groupedByHour)
                    {
                        foreach (var entry in hourGroup.OrderByDescending(e => e.StartTime))
                        {
                            var duration = entry.EndTime - entry.StartTime;
                            timelineItems.Add(new TimelineItem
                            {
                                TimeLabel = entry.StartTime.ToString("HH:mm"),
                                AppName = entry.ProcessName,
                                WindowTitle = entry.WindowTitle,
                                Color = GetCategoryColor(entry.Category),
                                Duration = FormatDuration(duration),
                                Category = entry.Category
                            });
                        }
                    }

                    // Update stats
                    var firstEntry = todayData.Timeline.OrderBy(t => t.StartTime).FirstOrDefault();
                    var totalSeconds = todayData.Apps.Sum(a => a.TimeSpentSeconds);
                    var appsCount = todayData.Apps.Count;
                    var currentApp = todayData.Timeline.OrderByDescending(t => t.EndTime).FirstOrDefault()?.ProcessName ?? "--";

                    if (FindName("ActiveSinceText") is TextBlock activeSince)
                        activeSince.Text = firstEntry != null ? firstEntry.StartTime.ToString("HH:mm") : "--:--";
                    
                    if (FindName("TotalActiveText") is TextBlock totalActive)
                        totalActive.Text = FormatTime(totalSeconds);
                    
                    if (FindName("AppsUsedText") is TextBlock appsUsed)
                        appsUsed.Text = appsCount.ToString();
                    
                    if (FindName("CurrentAppText") is TextBlock currApp)
                        currApp.Text = currentApp;
                }
                else
                {
                    // Fall back to API or show demo data
                    await LoadFromApiAsync(timelineItems);
                }

                if (FindName("TimelineItems") is ItemsControl timelineList)
                    timelineList.ItemsSource = timelineItems;

                if (FindName("EmptyState") is FrameworkElement emptyState)
                    emptyState.Visibility = timelineItems.Count == 0 ? Visibility.Visible : Visibility.Collapsed;

                if (FindName("DateText") is TextBlock dateText)
                    dateText.Text = $"Activity Timeline - {DateTime.Now:dddd, MMMM d, yyyy}";
            }
            catch (Exception ex)
            {
                Debug.WriteLine($"Error loading timeline: {ex.Message}");
            }
        }

        private async System.Threading.Tasks.Task LoadFromApiAsync(List<TimelineItem> timelineItems)
        {
            var apiData = await _apiService.GetTodayDataAsync();
            if (apiData != null && apiData.Apps != null && apiData.Apps.Count > 0)
            {
                var now = DateTime.Now;
                var apps = apiData.Apps.OrderByDescending(a => a.TimeSeconds).ToList();
                
                // Generate timeline from app data
                var currentTime = now.AddHours(-Math.Min(now.Hour, apps.Count));
                foreach (var app in apps.Take(10))
                {
                    var duration = TimeSpan.FromSeconds(app.TimeSeconds);
                    timelineItems.Add(new TimelineItem
                    {
                        TimeLabel = currentTime.ToString("HH:mm"),
                        AppName = app.AppName,
                        WindowTitle = "",
                        Color = GetCategoryColorFromName(app.AppName),
                        Duration = FormatDuration(duration),
                        Category = GetCategoryFromName(app.AppName)
                    });
                    currentTime = currentTime.AddMinutes(30);
                }

                if (FindName("TotalActiveText") is TextBlock totalActive)
                    totalActive.Text = FormatTime(apiData.TotalTime);
                
                if (FindName("AppsUsedText") is TextBlock appsUsed)
                    appsUsed.Text = apiData.Apps.Count.ToString();
            }
        }

        private string GetCategoryColor(string category)
        {
            return category switch
            {
                "Development" => "#2563EB",
                "Productivity" => "#10B981",
                "Browser" => "#F59E0B",
                "Communication" => "#8B5CF6",
                "Entertainment" => "#EC4899",
                "Gaming" => "#EF4444",
                _ => "#6B7280"
            };
        }

        private string GetCategoryColorFromName(string appName)
        {
            var lower = appName.ToLower();
            if (lower.Contains("code") || lower.Contains("visual studio") || lower.Contains("terminal") || lower.Contains("git"))
                return "#2563EB";
            if (lower.Contains("chrome") || lower.Contains("edge") || lower.Contains("firefox"))
                return "#F59E0B";
            if (lower.Contains("discord") || lower.Contains("slack") || lower.Contains("teams") || lower.Contains("outlook"))
                return "#8B5CF6";
            if (lower.Contains("spotify") || lower.Contains("youtube") || lower.Contains("netflix"))
                return "#EC4899";
            if (lower.Contains("word") || lower.Contains("excel") || lower.Contains("notion"))
                return "#10B981";
            return "#6B7280";
        }

        private string GetCategoryFromName(string appName)
        {
            var lower = appName.ToLower();
            if (lower.Contains("code") || lower.Contains("visual studio") || lower.Contains("terminal") || lower.Contains("git"))
                return "Development";
            if (lower.Contains("chrome") || lower.Contains("edge") || lower.Contains("firefox"))
                return "Browser";
            if (lower.Contains("discord") || lower.Contains("slack") || lower.Contains("teams") || lower.Contains("outlook"))
                return "Communication";
            if (lower.Contains("spotify") || lower.Contains("youtube") || lower.Contains("netflix"))
                return "Entertainment";
            if (lower.Contains("word") || lower.Contains("excel") || lower.Contains("notion"))
                return "Productivity";
            return "Other";
        }

        private string FormatDuration(TimeSpan duration)
        {
            if (duration.TotalHours >= 1)
                return $"{(int)duration.TotalHours}h {duration.Minutes}m";
            if (duration.TotalMinutes >= 1)
                return $"{(int)duration.TotalMinutes}m {duration.Seconds}s";
            return $"{(int)duration.TotalSeconds}s";
        }

        private string FormatTime(double seconds)
        {
            var ts = TimeSpan.FromSeconds(seconds);
            if (ts.TotalHours >= 1)
                return $"{(int)ts.TotalHours}h {ts.Minutes}m";
            return $"{ts.Minutes}m {ts.Seconds}s";
        }

        public async void RefreshData()
        {
            await LoadTimelineAsync();
        }
    }

    public partial class StatisticsPage : Page
    {
        private readonly ApiService _apiService;

        public StatisticsPage(ApiService apiService)
        {
            InitializeComponent();
            _apiService = apiService;
            Loaded += StatisticsPage_Loaded;
        }

        private async void StatisticsPage_Loaded(object sender, RoutedEventArgs e)
        {
            await LoadStatisticsAsync();
        }

        private async System.Threading.Tasks.Task LoadStatisticsAsync()
        {
            try
            {
                var todayData = await _apiService.GetTodayDataAsync();
                if (todayData != null)
                {
                    double totalSeconds = todayData.TotalTime;

                    // Update stat cards
                    var avgDaily = TimeSpan.FromSeconds(totalSeconds);
                    
                    if (FindName("AvgDailyTime") is TextBlock avgDailyText)
                        avgDailyText.Text = $"{(int)avgDaily.TotalHours}h {avgDaily.Minutes}m";
                    
                    if (FindName("WeeklyTotal") is TextBlock weeklyText)
                        weeklyText.Text = FormatTime(totalSeconds * 7); // Estimate weekly
                    
                    if (FindName("MostActiveDay") is TextBlock activeDay)
                        activeDay.Text = DateTime.Now.DayOfWeek.ToString().Substring(0, 3);

                    // Load weekly chart
                    LoadWeeklyChart(totalSeconds);

                    // Load top apps
                    if (todayData.Apps != null && FindName("TopAppsList") is ItemsControl topApps)
                    {
                        double total = todayData.Apps.Sum(a => a.TimeSeconds);
                        var topAppsList = todayData.Apps.OrderByDescending(a => a.TimeSeconds)
                            .Take(5)
                            .Select(app => new StatAppItem
                            {
                                AppName = app.AppName,
                                TimeFormatted = FormatTime(app.TimeSeconds),
                                AppIcon = GetAppIcon(app.AppName),
                                Percentage = total > 0 ? (app.TimeSeconds / total) * 100 : 0
                            }).ToList();

                        topApps.ItemsSource = topAppsList;
                    }
                }
            }
            catch (Exception ex)
            {
                Debug.WriteLine($"Error loading statistics: {ex.Message}");
            }
        }

        private void LoadWeeklyChart(double todayTime)
        {
            try
            {
                if (FindName("WeeklyChart") is LiveCharts.Wpf.CartesianChart chart && 
                    FindName("WeekDaysAxis") is LiveCharts.Wpf.Axis xAxis)
                {
                    var random = new Random();
                    var values = new LiveCharts.ChartValues<double>();
                    var labels = new List<string>();

                    // Generate last 7 days data
                    for (int i = 6; i >= 0; i--)
                    {
                        var date = DateTime.Now.AddDays(-i);
                        labels.Add(date.ToString("ddd"));
                        if (i == 0)
                            values.Add(todayTime / 3600.0); // Convert to hours
                        else
                            values.Add(random.Next(2, 8) + random.NextDouble()); // Random hours for demo
                    }

                    xAxis.Labels = labels;
                    chart.Series = new LiveCharts.SeriesCollection
                    {
                        new LiveCharts.Wpf.ColumnSeries
                        {
                            Title = "Hours",
                            Values = values,
                            Fill = new System.Windows.Media.SolidColorBrush(System.Windows.Media.Color.FromRgb(37, 99, 235))
                        }
                    };
                }
            }
            catch (Exception ex)
            {
                Debug.WriteLine($"Error loading chart: {ex.Message}");
            }
        }

        private string GetAppIcon(string appName)
        {
            var name = appName.ToLower();
            if (name.Contains("chrome") || name.Contains("edge") || name.Contains("firefox")) return "🌐";
            if (name.Contains("code") || name.Contains("visual studio")) return "💻";
            if (name.Contains("spotify")) return "🎵";
            if (name.Contains("discord")) return "💬";
            if (name.Contains("slack") || name.Contains("teams")) return "💼";
            if (name.Contains("notion") || name.Contains("word")) return "📝";
            if (name.Contains("explorer")) return "📁";
            if (name.Contains("outlook") || name.Contains("mail")) return "📧";
            return "📱";
        }

        private string FormatTime(double seconds)
        {
            var ts = TimeSpan.FromSeconds(seconds);
            if (ts.TotalHours >= 1)
                return $"{(int)ts.TotalHours}h {ts.Minutes}m";
            return $"{ts.Minutes}m";
        }

        public async void RefreshData()
        {
            await LoadStatisticsAsync();
        }
    }

    public partial class ProductivityPage : Page
    {
        private readonly ApiService _apiService;

        public ProductivityPage(ApiService apiService)
        {
            InitializeComponent();
            _apiService = apiService;
            Loaded += ProductivityPage_Loaded;
        }

        private async void ProductivityPage_Loaded(object sender, RoutedEventArgs e)
        {
            await LoadProductivityAsync();
        }

        private async System.Threading.Tasks.Task LoadProductivityAsync()
        {
            try
            {
                var todayData = await _apiService.GetTodayDataAsync();
                if (todayData != null && todayData.Apps != null)
                {
                    // Categorize apps
                    var productiveApps = new List<string> { "code", "visual studio", "excel", "word", "notion", "terminal" };
                    var distractingApps = new List<string> { "youtube", "twitter", "facebook", "instagram", "reddit", "tiktok" };

                    double productiveTime = 0;
                    double distractingTime = 0;
                    double totalTime = 0;

                    var productiveList = new List<ProductivityAppItem>();
                    var distractingList = new List<ProductivityAppItem>();

                    foreach (var app in todayData.Apps)
                    {
                        var time = app.TimeSeconds;
                        totalTime += time;
                        var appLower = app.AppName.ToLower();

                        if (productiveApps.Any(p => appLower.Contains(p)))
                        {
                            productiveTime += time;
                            productiveList.Add(new ProductivityAppItem { AppName = app.AppName, TimeFormatted = FormatTime(time), AppIcon = "✓" });
                        }
                        else if (distractingApps.Any(d => appLower.Contains(d)))
                        {
                            distractingTime += time;
                            distractingList.Add(new ProductivityAppItem { AppName = app.AppName, TimeFormatted = FormatTime(time), AppIcon = "✗" });
                        }
                    }

                    // Calculate score (0-100)
                    var score = totalTime > 0 ? (int)((productiveTime / totalTime) * 100) : 50;
                    
                    if (FindName("ScoreText") is TextBlock scoreText)
                        scoreText.Text = $"{score}%";
                    
                    if (FindName("ProductivityMessage") is TextBlock msg)
                        msg.Text = score >= 70 ? "Great job! You're being very productive today." : 
                                   score >= 50 ? "Good progress! Keep focusing on productive tasks." : 
                                   "Try to focus more on productive applications.";
                    
                    if (FindName("ProductiveTimeText") is TextBlock prodTime)
                        prodTime.Text = $"{FormatTime(productiveTime)} productive";
                    
                    if (FindName("DistractedTimeText") is TextBlock distTime)
                        distTime.Text = $"{FormatTime(distractingTime)} distracted";
                    
                    if (FindName("ProductiveAppsCount") is TextBlock prodCount)
                        prodCount.Text = $"{productiveList.Count} apps";
                    
                    if (FindName("DistractingAppsCount") is TextBlock distCount)
                        distCount.Text = $"{distractingList.Count} apps";

                    // Update lists
                    if (FindName("ProductiveAppsList") is ItemsControl prodApps)
                        prodApps.ItemsSource = productiveList.Take(5);
                    
                    if (FindName("DistractingAppsList") is ItemsControl distApps)
                        distApps.ItemsSource = distractingList.Take(5);
                    
                    if (FindName("ProductivityTip") is TextBlock tip)
                    {
                        var tips = new[] {
                            "Consider using the Pomodoro technique: 25 minutes of focused work followed by a 5-minute break.",
                            "Try blocking distracting websites during your most productive hours.",
                            "Set specific goals for each work session to stay motivated.",
                            "Take regular breaks to maintain high productivity levels."
                        };
                        tip.Text = tips[new Random().Next(tips.Length)];
                    }
                }
            }
            catch (Exception ex)
            {
                Debug.WriteLine($"Error loading productivity: {ex.Message}");
            }
        }

        private string FormatTime(double seconds)
        {
            var ts = TimeSpan.FromSeconds(seconds);
            if (ts.TotalHours >= 1)
                return $"{(int)ts.TotalHours}h {ts.Minutes}m";
            return $"{ts.Minutes}m";
        }

        public async void RefreshData()
        {
            await LoadProductivityAsync();
        }
    }

    public partial class HistoryPage : UserControl
    {
        private readonly ApiService _apiService;
        private readonly LocalStorageService _localStorage;
        private List<HistoryDateItem> _dateItems = new();

        public HistoryPage(ApiService apiService)
        {
            InitializeComponent();
            _apiService = apiService;
            _localStorage = LocalStorageService.Instance;
            Loaded += HistoryPage_Loaded;
        }

        private async void HistoryPage_Loaded(object sender, RoutedEventArgs e)
        {
            await LoadHistoryAsync();
        }

        private async System.Threading.Tasks.Task LoadHistoryAsync()
        {
            try
            {
                // Get available dates from local storage
                var availableDates = _localStorage.GetAvailableDates().OrderByDescending(d => d).ToList();
                _dateItems = new List<HistoryDateItem>();
                
                // Always add today and recent days
                for (int i = 0; i < 7; i++)
                {
                    var date = DateTime.Now.Date.AddDays(-i);
                    var existsLocally = availableDates.Contains(date);
                    
                    string totalTime = "No data";
                    if (i == 0)
                    {
                        // For today, try to get from API
                        try
                        {
                            var todayData = await _apiService.GetTodayDataAsync();
                            if (todayData != null && todayData.Apps != null && todayData.Apps.Count > 0)
                            {
                                totalTime = FormatTime(todayData.TotalTime);
                            }
                            else
                            {
                                totalTime = "In progress";
                            }
                        }
                        catch
                        {
                            totalTime = "In progress";
                        }
                    }
                    else if (existsLocally)
                    {
                        var data = await _localStorage.LoadDailyDataAsync(date);
                        totalTime = data != null ? FormatTime(data.TotalTimeTracked) : "No data";
                    }
                    
                    _dateItems.Add(new HistoryDateItem
                    {
                        Date = date,
                        DayNumber = date.Day.ToString(),
                        MonthShort = date.ToString("MMM"),
                        DayName = i == 0 ? "Today" : i == 1 ? "Yesterday" : date.ToString("dddd"),
                        TotalTime = totalTime,
                        HasData = existsLocally || i == 0
                    });
                }

                // Add more historical dates if available
                foreach (var date in availableDates.Where(d => d < DateTime.Now.Date.AddDays(-6)).Take(23))
                {
                    var data = await _localStorage.LoadDailyDataAsync(date);
                    var totalSeconds = data?.TotalTimeTracked ?? 0;
                    
                    _dateItems.Add(new HistoryDateItem
                    {
                        Date = date,
                        DayNumber = date.Day.ToString(),
                        MonthShort = date.ToString("MMM"),
                        DayName = date.ToString("dddd"),
                        TotalTime = FormatTime(totalSeconds),
                        HasData = data != null && data.Apps.Count > 0
                    });
                }

                if (FindName("DatesList") is ItemsControl datesList)
                    datesList.ItemsSource = _dateItems;
                
                if (FindName("NoHistoryState") is FrameworkElement noHistory)
                    noHistory.Visibility = _dateItems.Count == 0 ? Visibility.Visible : Visibility.Collapsed;
            }
            catch (Exception ex)
            {
                Debug.WriteLine($"Error loading history: {ex.Message}");
            }
        }

        private async void DateItem_Click(object sender, MouseButtonEventArgs e)
        {
            if (sender is FrameworkElement element && element.DataContext is HistoryDateItem dateItem)
            {
                if (FindName("SelectDateMessage") is FrameworkElement msg)
                    msg.Visibility = Visibility.Collapsed;
                
                if (FindName("SelectedDateTitle") is TextBlock title)
                    title.Text = dateItem.DayName;
                
                if (FindName("SelectedDateSubtitle") is TextBlock subtitle)
                    subtitle.Text = dateItem.Date.ToString("MMMM d, yyyy");

                // Load data for selected date from local storage
                try
                {
                    var dateData = await _localStorage.LoadDailyDataAsync(dateItem.Date);
                    
                    if (dateData != null && dateData.Apps.Count > 0)
                    {
                        double totalTime = dateData.Apps.Sum(a => a.TimeSpentSeconds);
                        
                        if (FindName("HistoryTotalTime") is TextBlock totalTimeText)
                            totalTimeText.Text = FormatTime(totalTime);
                        
                        if (FindName("HistoryAppCount") is TextBlock appCount)
                            appCount.Text = dateData.Apps.Count.ToString();
                        
                        if (FindName("HistoryTopApp") is TextBlock topApp)
                            topApp.Text = dateData.Apps.OrderByDescending(x => x.TimeSpentSeconds).FirstOrDefault()?.ProcessName ?? "N/A";

                        var appsList = dateData.Apps.OrderByDescending(app => app.TimeSpentSeconds)
                            .Select(app => new AppUsageData
                            {
                                AppName = app.ProcessName,
                                TimeSeconds = app.TimeSpentSeconds,
                                TimeFormatted = FormatTime(app.TimeSpentSeconds),
                                Percentage = totalTime > 0 ? (app.TimeSpentSeconds / totalTime) * 100 : 0,
                                PercentageFormatted = totalTime > 0 ? $"{(app.TimeSpentSeconds / totalTime) * 100:F1}%" : "0%",
                                AppIcon = GetAppIcon(app.ProcessName),
                                Category = app.Category
                            }).ToList();

                        if (FindName("HistoryAppsList") is ItemsControl historyApps)
                            historyApps.ItemsSource = appsList;
                    }
                    else
                    {
                        // No local data, try API fallback
                        var apiData = await _apiService.GetTodayDataAsync();
                        if (apiData != null && apiData.Apps != null)
                        {
                            double totalTime = apiData.Apps.Sum(a => a.TimeSeconds);
                            
                            if (FindName("HistoryTotalTime") is TextBlock totalTimeText)
                                totalTimeText.Text = FormatTime(totalTime);
                            
                            if (FindName("HistoryAppCount") is TextBlock appCount)
                                appCount.Text = apiData.Apps.Count.ToString();
                            
                            if (FindName("HistoryTopApp") is TextBlock topApp)
                                topApp.Text = apiData.Apps.OrderByDescending(x => x.TimeSeconds).FirstOrDefault()?.AppName ?? "N/A";

                            var appsList = apiData.Apps.OrderByDescending(app => app.TimeSeconds)
                                .Select(app => new AppUsageData
                                {
                                    AppName = app.AppName,
                                    TimeSeconds = app.TimeSeconds,
                                    TimeFormatted = FormatTime(app.TimeSeconds),
                                    Percentage = app.Percentage,
                                    PercentageFormatted = $"{app.Percentage:F1}%",
                                    AppIcon = GetAppIcon(app.AppName)
                                }).ToList();

                            if (FindName("HistoryAppsList") is ItemsControl historyApps)
                                historyApps.ItemsSource = appsList;
                        }
                        else
                        {
                            // No data available
                            if (FindName("HistoryTotalTime") is TextBlock totalTimeText)
                                totalTimeText.Text = "0m";
                            
                            if (FindName("HistoryAppCount") is TextBlock appCount)
                                appCount.Text = "0";
                            
                            if (FindName("HistoryTopApp") is TextBlock topApp)
                                topApp.Text = "N/A";
                            
                            if (FindName("HistoryAppsList") is ItemsControl historyApps)
                                historyApps.ItemsSource = new List<AppUsageData>();
                        }
                    }
                }
                catch (Exception ex)
                {
                    Debug.WriteLine($"Error loading date details: {ex.Message}");
                }
            }
        }

        private string GetAppIcon(string appName)
        {
            var name = appName.ToLower();
            if (name.Contains("chrome") || name.Contains("edge") || name.Contains("firefox")) return "🌐";
            if (name.Contains("code") || name.Contains("visual studio")) return "💻";
            if (name.Contains("spotify")) return "🎵";
            if (name.Contains("discord")) return "💬";
            if (name.Contains("slack") || name.Contains("teams")) return "💼";
            if (name.Contains("notion") || name.Contains("word")) return "📝";
            if (name.Contains("explorer")) return "📁";
            if (name.Contains("outlook") || name.Contains("mail")) return "📧";
            return "📱";
        }

        private string FormatTime(double seconds)
        {
            var ts = TimeSpan.FromSeconds(seconds);
            if (ts.TotalHours >= 1)
                return $"{(int)ts.TotalHours}h {ts.Minutes}m";
            return $"{ts.Minutes}m";
        }

        public async void RefreshData()
        {
            await LoadHistoryAsync();
        }
    }

    public partial class SettingsPage : UserControl
    {
        private readonly ApiService _apiService;
        private readonly LocalStorageService _localStorage;
        private AppSettings _currentSettings = new();

        public SettingsPage(ApiService apiService)
        {
            InitializeComponent();
            _apiService = apiService;
            _localStorage = LocalStorageService.Instance;
            Loaded += SettingsPage_Loaded;
        }

        private async void SettingsPage_Loaded(object sender, RoutedEventArgs e)
        {
            await LoadSettingsAsync();
            SetupEventHandlers();
        }

        private void SetupEventHandlers()
        {
            // Start with Windows toggle
            if (FindName("StartWithWindowsToggle") is System.Windows.Controls.Primitives.ToggleButton startToggle)
            {
                startToggle.Checked += async (s, e) => { _currentSettings.StartWithWindows = true; await SaveSettingsAsync(); SetStartupWithWindows(true); };
                startToggle.Unchecked += async (s, e) => { _currentSettings.StartWithWindows = false; await SaveSettingsAsync(); SetStartupWithWindows(false); };
            }

            // Minimize to Tray toggle
            if (FindName("MinimizeToTrayToggle") is System.Windows.Controls.Primitives.ToggleButton trayToggle)
            {
                trayToggle.Checked += async (s, e) => { _currentSettings.MinimizeToTray = true; await SaveSettingsAsync(); };
                trayToggle.Unchecked += async (s, e) => { _currentSettings.MinimizeToTray = false; await SaveSettingsAsync(); };
            }

            // Dark Mode toggle
            if (FindName("DarkModeToggle") is System.Windows.Controls.Primitives.ToggleButton darkToggle)
            {
                darkToggle.IsChecked = App.IsDarkMode;
                darkToggle.Checked += async (s, e) => { App.ToggleDarkMode(true); _currentSettings.DarkMode = true; await SaveSettingsAsync(); };
                darkToggle.Unchecked += async (s, e) => { App.ToggleDarkMode(false); _currentSettings.DarkMode = false; await SaveSettingsAsync(); };
            }

            // Track Idle toggle
            if (FindName("TrackIdleToggle") is System.Windows.Controls.Primitives.ToggleButton idleToggle)
            {
                idleToggle.Checked += async (s, e) => { _currentSettings.TrackIdleTime = true; await SaveSettingsAsync(); };
                idleToggle.Unchecked += async (s, e) => { _currentSettings.TrackIdleTime = false; await SaveSettingsAsync(); };
            }

            // Idle Timeout ComboBox
            if (FindName("IdleTimeoutCombo") is ComboBox idleCombo)
            {
                idleCombo.SelectionChanged += async (s, e) =>
                {
                    if (idleCombo.SelectedIndex >= 0)
                    {
                        var timeouts = new[] { 1, 5, 10, 15 };
                        _currentSettings.IdleTimeoutMinutes = timeouts[idleCombo.SelectedIndex];
                        await SaveSettingsAsync();
                    }
                };
            }

            // Update Interval ComboBox
            if (FindName("UpdateIntervalCombo") is ComboBox intervalCombo)
            {
                intervalCombo.SelectionChanged += async (s, e) =>
                {
                    if (intervalCombo.SelectedIndex >= 0)
                    {
                        var intervals = new[] { 1, 2, 5 };
                        _currentSettings.UpdateIntervalSeconds = intervals[intervalCombo.SelectedIndex];
                        await SaveSettingsAsync();
                    }
                };
            }
        }

        private async System.Threading.Tasks.Task LoadSettingsAsync()
        {
            try
            {
                // Load settings from local storage
                _currentSettings = await _localStorage.LoadSettingsAsync();

                // Update UI with current settings
                if (FindName("StartWithWindowsToggle") is System.Windows.Controls.Primitives.ToggleButton startToggle)
                    startToggle.IsChecked = _currentSettings.StartWithWindows;

                if (FindName("MinimizeToTrayToggle") is System.Windows.Controls.Primitives.ToggleButton trayToggle)
                    trayToggle.IsChecked = _currentSettings.MinimizeToTray;

                if (FindName("DarkModeToggle") is System.Windows.Controls.Primitives.ToggleButton darkToggle)
                    darkToggle.IsChecked = _currentSettings.DarkMode;

                if (FindName("TrackIdleToggle") is System.Windows.Controls.Primitives.ToggleButton idleToggle)
                    idleToggle.IsChecked = _currentSettings.TrackIdleTime;

                if (FindName("IdleTimeoutCombo") is ComboBox idleCombo)
                {
                    idleCombo.SelectedIndex = _currentSettings.IdleTimeoutMinutes switch
                    {
                        1 => 0,
                        5 => 1,
                        10 => 2,
                        15 => 3,
                        _ => 1
                    };
                }

                if (FindName("UpdateIntervalCombo") is ComboBox intervalCombo)
                {
                    intervalCombo.SelectedIndex = _currentSettings.UpdateIntervalSeconds switch
                    {
                        1 => 0,
                        2 => 1,
                        5 => 2,
                        _ => 0
                    };
                }

                // Set data location text
                var dataFolder = _localStorage.GetDataDirectory();
                if (FindName("DataLocationText") is TextBlock dataText)
                    dataText.Text = dataFolder;

                // Load statistics
                await LoadStatisticsAsync();
            }
            catch (Exception ex)
            {
                Console.WriteLine($"Error loading settings: {ex.Message}");
            }
        }

        private async System.Threading.Tasks.Task LoadStatisticsAsync()
        {
            try
            {
                var availableDates = _localStorage.GetAvailableDates();
                var summary = await _localStorage.GetWeeklySummaryAsync();

                if (FindName("TotalDaysTracked") is TextBlock daysText)
                    daysText.Text = $"{availableDates.Count} days tracked";

                if (FindName("TotalTimeTracked") is TextBlock timeText && summary != null)
                    timeText.Text = FormatTime(summary.TotalTime);
            }
            catch (Exception ex)
            {
                Console.WriteLine($"Error loading statistics: {ex.Message}");
            }
        }

        private async System.Threading.Tasks.Task SaveSettingsAsync()
        {
            try
            {
                await _localStorage.SaveSettingsAsync(_currentSettings);
            }
            catch (Exception ex)
            {
                Console.WriteLine($"Error saving settings: {ex.Message}");
            }
        }

        private void SetStartupWithWindows(bool enable)
        {
            try
            {
                using var key = Microsoft.Win32.Registry.CurrentUser.OpenSubKey(
                    @"SOFTWARE\Microsoft\Windows\CurrentVersion\Run", true);

                if (key == null) return;

                var appName = "TimeTracker";
                var appPath = System.Reflection.Assembly.GetExecutingAssembly().Location;
                
                // For .NET Core apps, we need to use the exe path
                if (appPath.EndsWith(".dll"))
                {
                    appPath = appPath.Replace(".dll", ".exe");
                }

                if (enable)
                {
                    key.SetValue(appName, $"\"{appPath}\"");
                }
                else
                {
                    key.DeleteValue(appName, false);
                }
            }
            catch (Exception ex)
            {
                MessageBox.Show($"Could not modify startup settings: {ex.Message}", "Error", MessageBoxButton.OK, MessageBoxImage.Error);
            }
        }

        private string FormatTime(double seconds)
        {
            var ts = TimeSpan.FromSeconds(seconds);
            if (ts.TotalHours >= 1)
                return $"{(int)ts.TotalHours}h {ts.Minutes}m";
            return $"{ts.Minutes}m";
        }

        private void OpenDataFolder_Click(object sender, RoutedEventArgs e)
        {
            try
            {
                var dataFolder = _localStorage.GetDataDirectory();
                if (!System.IO.Directory.Exists(dataFolder))
                {
                    System.IO.Directory.CreateDirectory(dataFolder);
                }
                Process.Start("explorer.exe", dataFolder);
            }
            catch (Exception ex)
            {
                MessageBox.Show($"Could not open folder: {ex.Message}", "Error", MessageBoxButton.OK, MessageBoxImage.Error);
            }
        }

        private async void ExportData_Click(object sender, RoutedEventArgs e)
        {
            try
            {
                var dialog = new Microsoft.Win32.SaveFileDialog
                {
                    FileName = $"TimeTracker_Export_{DateTime.Now:yyyy-MM-dd}",
                    DefaultExt = ".json",
                    Filter = "JSON Files (*.json)|*.json|CSV Files (*.csv)|*.csv|All Files (*.*)|*.*"
                };

                if (dialog.ShowDialog() == true)
                {
                    if (dialog.FilterIndex == 2) // CSV selected
                    {
                        await ExportToCsvAsync(dialog.FileName);
                    }
                    else
                    {
                        var exportData = await _localStorage.ExportAllDataAsync();
                        await System.IO.File.WriteAllTextAsync(dialog.FileName, exportData);
                    }
                    MessageBox.Show($"Data exported successfully to:\n{dialog.FileName}", "Export Complete", MessageBoxButton.OK, MessageBoxImage.Information);
                }
            }
            catch (Exception ex)
            {
                MessageBox.Show($"Error exporting data: {ex.Message}", "Export Error", MessageBoxButton.OK, MessageBoxImage.Error);
            }
        }

        private async System.Threading.Tasks.Task ExportToCsvAsync(string filePath)
        {
            var sb = new System.Text.StringBuilder();
            sb.AppendLine("Date,Application,Time (seconds),Time (formatted),Category,Percentage");

            foreach (var date in _localStorage.GetAvailableDates())
            {
                var data = await _localStorage.LoadDailyDataAsync(date);
                if (data?.Apps != null)
                {
                    foreach (var app in data.Apps)
                    {
                        var timeFormatted = FormatTime(app.TimeSpentSeconds);
                        sb.AppendLine($"{date:yyyy-MM-dd},{EscapeCsv(app.ProcessName)},{app.TimeSpentSeconds},{timeFormatted},{app.Category},{app.Percentage:F2}%");
                    }
                }
            }

            await System.IO.File.WriteAllTextAsync(filePath, sb.ToString());
        }

        private string EscapeCsv(string value)
        {
            if (value.Contains(",") || value.Contains("\"") || value.Contains("\n"))
            {
                return $"\"{value.Replace("\"", "\"\"")}\"";
            }
            return value;
        }

        private void ClearData_Click(object sender, RoutedEventArgs e)
        {
            var result = MessageBox.Show(
                "Are you sure you want to clear all tracking data? This action cannot be undone.\n\nThis will delete all your historical usage data stored locally.",
                "Clear All Data",
                MessageBoxButton.YesNo,
                MessageBoxImage.Warning
            );

            if (result == MessageBoxResult.Yes)
            {
                try
                {
                    _localStorage.ClearAllData();
                    MessageBox.Show("All tracking data has been cleared successfully!", "Data Cleared", MessageBoxButton.OK, MessageBoxImage.Information);
                    _ = LoadStatisticsAsync(); // Refresh statistics
                }
                catch (Exception ex)
                {
                    MessageBox.Show($"Error clearing data: {ex.Message}", "Error", MessageBoxButton.OK, MessageBoxImage.Error);
                }
            }
        }

        public void RefreshData()
        {
            _ = LoadSettingsAsync();
        }
    }

    // Data classes
    public class AppUsageData
    {
        public string AppName { get; set; } = "";
        public double TimeSeconds { get; set; }
        public string TimeFormatted { get; set; } = "";
        public double Percentage { get; set; }
        public string PercentageFormatted { get; set; } = "";
        public string AppIcon { get; set; } = "📱";
        public string Category { get; set; } = "Other";
    }

    public class TimelineItem
    {
        public string TimeLabel { get; set; } = "";
        public string AppName { get; set; } = "";
        public string WindowTitle { get; set; } = "";
        public string Color { get; set; } = "#2563EB";
        public string Duration { get; set; } = "";
        public string Category { get; set; } = "";
    }

    public class TopAppItem
    {
        public string AppName { get; set; } = "";
        public string TimeFormatted { get; set; } = "";
    }

    public class StatAppItem
    {
        public string AppName { get; set; } = "";
        public string TimeFormatted { get; set; } = "";
        public string AppIcon { get; set; } = "📱";
        public double Percentage { get; set; }
    }

    public class ProductivityAppItem
    {
        public string AppName { get; set; } = "";
        public string TimeFormatted { get; set; } = "";
        public string AppIcon { get; set; } = "";
    }

    public class HistoryDateItem
    {
        public DateTime Date { get; set; }
        public string DayNumber { get; set; } = "";
        public string MonthShort { get; set; } = "";
        public string DayName { get; set; } = "";
        public string TotalTime { get; set; } = "";
        public bool HasData { get; set; }
    }
}
