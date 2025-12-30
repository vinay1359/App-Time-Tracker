using System;
using System.Collections.ObjectModel;
using System.Linq;
using System.Threading.Tasks;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Media;
using TimeTrackerWPF.Services;
using LiveCharts;
using LiveCharts.Wpf;

namespace TimeTrackerWPF.Views.Pages
{
    public partial class DashboardPage : Page
    {
        private ApiService? _apiService;
        private ObservableCollection<AppTimeViewModel> _applications;
        private DateTime _lastUpdate = DateTime.Now;

        public DashboardPage()
        {
            InitializeComponent();
            _applications = new ObservableCollection<AppTimeViewModel>();
            ApplicationsDataGrid.ItemsSource = _applications;
            
            LoadDashboardData();
        }

        public void SetApiService(ApiService apiService)
        {
            _apiService = apiService;
            
            // Subscribe to WebSocket events
            _apiService.ActivityChanged += OnActivityChanged;
            _apiService.TimeUpdated += OnTimeUpdated;
            
            LoadDashboardData();
        }

        private void Calendar_SelectedDatesChanged(object? sender, SelectionChangedEventArgs e)
        {
            if (DashboardCalendar.SelectedDate.HasValue)
            {
                var selectedDate = DashboardCalendar.SelectedDate.Value;
                var daysAgo = (DateTime.Today - selectedDate.Date).Days;
                
                if (daysAgo == 0)
                {
                    SelectedDateText.Text = "Today";
                    LoadDashboardData(); // Reload today's data
                }
                else if (daysAgo == 1)
                {
                    SelectedDateText.Text = "Yesterday";
                    LoadHistoricalData(selectedDate);
                }
                else if (daysAgo > 0)
                {
                    SelectedDateText.Text = selectedDate.ToString("MMM d, yyyy");
                    LoadHistoricalData(selectedDate);
                }
                else
                {
                    // Future date selected
                    SelectedDateText.Text = "Future date";
                    MessageBox.Show("Cannot view future dates", "Information", MessageBoxButton.OK, MessageBoxImage.Information);
                    DashboardCalendar.SelectedDate = DateTime.Today;
                }
            }
        }

        private async void LoadHistoricalData(DateTime date)
        {
            try
            {
                if (_apiService == null) return;
                
                var data = await _apiService.GetHistoricalDataAsync(date.ToString("yyyy-MM-dd"));
                if (data != null)
                {
                    // Convert to TodayResponse format
                    var response = new TodayResponse
                    {
                        Apps = data.Apps,
                        TotalTime = data.TotalTime,
                        Date = data.Date
                    };
                    UpdateDashboard(response);
                }
                else
                {
                    ShowEmptyState();
                }
            }
            catch (Exception ex)
            {
                Console.WriteLine($"Error loading historical data: {ex.Message}");
                ShowEmptyState();
            }
        }

        private async void LoadDashboardData()
        {
            try
            {
                if (_apiService == null) return;

                var data = await _apiService.GetTodayDataAsync();
                if (data != null)
                {
                    UpdateDashboard(data);
                }
                else
                {
                    ShowEmptyState();
                }
            }
            catch (Exception ex)
            {
                Console.WriteLine($"Error loading dashboard: {ex.Message}");
                ShowEmptyState();
            }
        }

        private void UpdateDashboard(TodayResponse response)
        {
            try
            {
                _lastUpdate = DateTime.Now;
                LastUpdated.Text = "Just now";

                // Debug output
                Console.WriteLine($"=== Dashboard Update ===");
                Console.WriteLine($"Total time: {response.TotalTime} seconds");
                Console.WriteLine($"Apps count: {response.Apps?.Count ?? 0}");
                
                if (response.Apps != null)
                {
                    foreach (var app in response.Apps)
                    {
                        Console.WriteLine($"  App: '{app.AppName}' - {app.TimeSeconds}s - {app.Percentage}%");
                    }
                }

                // Update total time
                TimeSpan totalTime = TimeSpan.FromSeconds(response.TotalTime);
                TotalTimeText.Text = $"{(int)totalTime.TotalHours}h {totalTime.Minutes}m";
                TotalTimeSeconds.Text = $"{response.TotalTime:F0} seconds tracked";

                // Update session duration
                SessionDuration.Text = $"{(int)totalTime.TotalHours}h {totalTime.Minutes}m";

                // Update applications collection
                _applications.Clear();
                
                if (response.Apps != null && response.Apps.Count > 0)
                {
                    // Sort by time spent (descending)
                    var sortedApps = response.Apps.OrderByDescending(a => a.TimeSeconds).ToList();

                    foreach (var app in sortedApps)
                    {
                        var viewModel = new AppTimeViewModel
                        {
                            AppName = app.AppName,
                            TimeSeconds = app.TimeSeconds,
                            Percentage = app.Percentage,
                            AppIcon = GetAppIcon(app.AppName),
                            AppCategory = GetAppCategory(app.AppName)
                        };
                        
                        Console.WriteLine($"Adding to grid: {viewModel.AppName} - {viewModel.TimeFormatted}");
                        _applications.Add(viewModel);
                    }

                    // Update app count
                    AppCountText.Text = _applications.Count.ToString();
                    AppCountSubtext.Text = $"{_applications.Count} applications tracked";
                    AppsToday.Text = _applications.Count.ToString();

                    // Update most used app
                    var topApp = sortedApps.First();
                    MostUsedAppText.Text = topApp.AppName;
                    TimeSpan topTime = TimeSpan.FromSeconds(topApp.TimeSeconds);
                    MostUsedAppTime.Text = $"{(int)topTime.TotalHours}h {topTime.Minutes}m ({topApp.Percentage:F1}%)";

                    // Update chart
                    UpdateChart(sortedApps.Take(6).ToList());

                    // Hide empty states
                    TableEmptyState.Visibility = Visibility.Collapsed;
                    ChartEmptyState.Visibility = Visibility.Collapsed;
                    ApplicationsDataGrid.Visibility = Visibility.Visible;
                    TimeDistributionChart.Visibility = Visibility.Visible;

                    // Update table subtext
                    TableSubtext.Text = $"{_applications.Count} applications tracked today";
                }
                else
                {
                    ShowEmptyState();
                }

                // Update current activity if available
                if (!string.IsNullOrEmpty(response.CurrentApp))
                {
                    CurrentActiveApp.Text = response.CurrentApp;
                    CurrentActiveWindow.Text = response.CurrentWindow ?? "No window title";
                }
            }
            catch (Exception ex)
            {
                Console.WriteLine($"Error updating dashboard: {ex.Message}");
                Console.WriteLine($"Stack trace: {ex.StackTrace}");
            }
        }

        private void UpdateChart(System.Collections.Generic.List<AppTimeData> topApps)
        {
            try
            {
                var seriesCollection = new SeriesCollection();
                
                // Define color palette
                var colors = new[]
                {
                    Color.FromRgb(99, 102, 241),   // Indigo
                    Color.FromRgb(139, 92, 246),   // Purple
                    Color.FromRgb(236, 72, 153),   // Pink
                    Color.FromRgb(245, 158, 11),   // Amber
                    Color.FromRgb(16, 185, 129),   // Green
                    Color.FromRgb(6, 182, 212)     // Cyan
                };

                int colorIndex = 0;
                foreach (var app in topApps)
                {
                    var series = new PieSeries
                    {
                        Title = app.AppName,
                        Values = new ChartValues<double> { app.Percentage },
                        DataLabels = true,
                        LabelPoint = point => $"{app.AppName}\n{point.Y:F1}%",
                        Fill = new SolidColorBrush(colors[colorIndex % colors.Length])
                    };
                    
                    seriesCollection.Add(series);
                    colorIndex++;
                }

                TimeDistributionChart.Series = seriesCollection;
                ChartSubtext.Text = $"Top {topApps.Count} applications by usage time";
            }
            catch (Exception ex)
            {
                Console.WriteLine($"Error updating chart: {ex.Message}");
            }
        }

        private void ShowEmptyState()
        {
            AppCountText.Text = "0";
            AppCountSubtext.Text = "No applications yet";
            AppsToday.Text = "0";
            MostUsedAppText.Text = "N/A";
            MostUsedAppTime.Text = "Waiting for data...";
            TotalTimeText.Text = "0h 0m";
            TotalTimeSeconds.Text = "0 seconds tracked";
            SessionDuration.Text = "0h 0m";
            CurrentActiveApp.Text = "No app detected";
            CurrentActiveWindow.Text = "Waiting...";
            
            TableEmptyState.Visibility = Visibility.Visible;
            ChartEmptyState.Visibility = Visibility.Visible;
            ApplicationsDataGrid.Visibility = Visibility.Collapsed;
            TimeDistributionChart.Visibility = Visibility.Collapsed;
            
            TableSubtext.Text = "Waiting for tracking data...";
        }

        private void OnActivityChanged(object? sender, ActivityChangedEventArgs e)
        {
            Dispatcher.Invoke(() =>
            {
                CurrentActiveApp.Text = e.AppName;
                CurrentActiveWindow.Text = e.WindowTitle;
                _lastUpdate = DateTime.Now;
            });
        }

        private void OnTimeUpdated(object? sender, TimeUpdatedEventArgs e)
        {
            Dispatcher.Invoke(() =>
            {
                var response = new TodayResponse
                {
                    Apps = e.Apps,
                    TotalTime = e.Apps.Sum(a => a.TimeSeconds)
                };
                UpdateDashboard(response);
            });
        }

        private string GetAppIcon(string appName)
        {
            // Map common applications to emoji icons
            var iconMap = new System.Collections.Generic.Dictionary<string, string>(StringComparer.OrdinalIgnoreCase)
            {
                { "chrome", "🌐" },
                { "firefox", "🦊" },
                { "edge", "🔷" },
                { "brave", "🦁" },
                { "code", "💻" },
                { "visual studio", "🎨" },
                { "notepad", "📝" },
                { "word", "📄" },
                { "excel", "📊" },
                { "powerpoint", "📽️" },
                { "outlook", "📧" },
                { "teams", "👥" },
                { "slack", "💬" },
                { "discord", "🎮" },
                { "spotify", "🎵" },
                { "steam", "🎮" },
                { "explorer", "📁" },
                { "terminal", "⌨️" },
                { "powershell", "⚡" },
                { "cmd", "⌨️" },
                { "python", "🐍" },
                { "git", "🔧" },
                { "docker", "🐳" },
                { "rider", "🎯" },
                { "pycharm", "🐍" },
                { "intellij", "💡" },
                { "postman", "📮" },
                { "figma", "🎨" },
                { "photoshop", "🖼️" },
                { "illustrator", "✏️" },
                { "gimp", "🖌️" },
                { "blender", "🎭" },
                { "unity", "🎮" },
                { "unreal", "🎬" },
                { "obs", "📹" },
                { "zoom", "📹" },
                { "skype", "📞" },
                { "telegram", "✈️" },
                { "whatsapp", "💚" },
                { "notion", "📓" },
                { "onenote", "📒" },
                { "evernote", "🐘" },
                { "obsidian", "💎" }
            };

            foreach (var kvp in iconMap)
            {
                if (appName.Contains(kvp.Key, StringComparison.OrdinalIgnoreCase))
                {
                    return kvp.Value;
                }
            }

            // Default icon based on first letter
            if (!string.IsNullOrEmpty(appName))
            {
                return appName.Substring(0, 1).ToUpper();
            }

            return "📱";
        }

        private string GetAppCategory(string appName)
        {
            // Categorize applications
            var categoryMap = new System.Collections.Generic.Dictionary<string, string>(StringComparer.OrdinalIgnoreCase)
            {
                { "chrome", "Browser" },
                { "firefox", "Browser" },
                { "edge", "Browser" },
                { "brave", "Browser" },
                { "safari", "Browser" },
                { "code", "Development" },
                { "visual studio", "Development" },
                { "rider", "Development" },
                { "pycharm", "Development" },
                { "intellij", "Development" },
                { "notepad", "Text Editor" },
                { "word", "Productivity" },
                { "excel", "Productivity" },
                { "powerpoint", "Productivity" },
                { "outlook", "Communication" },
                { "teams", "Communication" },
                { "slack", "Communication" },
                { "discord", "Communication" },
                { "zoom", "Communication" },
                { "spotify", "Entertainment" },
                { "steam", "Gaming" },
                { "explorer", "System" },
                { "terminal", "System" },
                { "powershell", "System" },
                { "cmd", "System" },
                { "git", "Development" },
                { "docker", "Development" },
                { "postman", "Development" },
                { "figma", "Design" },
                { "photoshop", "Design" },
                { "illustrator", "Design" },
                { "gimp", "Design" },
                { "blender", "3D/Design" },
                { "unity", "Game Development" },
                { "unreal", "Game Development" },
                { "obs", "Streaming" },
                { "notion", "Productivity" },
                { "onenote", "Productivity" },
                { "evernote", "Productivity" },
                { "obsidian", "Productivity" }
            };

            foreach (var kvp in categoryMap)
            {
                if (appName.Contains(kvp.Key, StringComparison.OrdinalIgnoreCase))
                {
                    return kvp.Value;
                }
            }

            return "Application";
        }

        private void RefreshButton_Click(object sender, RoutedEventArgs e)
        {
            LoadDashboardData();
        }
        
        public void RefreshData()
        {
            LoadDashboardData();
        }
    }

    public class AppTimeViewModel
    {
        public string AppName { get; set; } = "";
        public double TimeSeconds { get; set; }
        public double Percentage { get; set; }
        public string AppIcon { get; set; } = "";
        public string AppCategory { get; set; } = "";

        public string TimeFormatted
        {
            get
            {
                TimeSpan time = TimeSpan.FromSeconds(TimeSeconds);
                if (time.TotalHours >= 1)
                {
                    return $"{(int)time.TotalHours}h {time.Minutes}m {time.Seconds}s";
                }
                else if (time.TotalMinutes >= 1)
                {
                    return $"{time.Minutes}m {time.Seconds}s";
                }
                else
                {
                    return $"{time.Seconds}s";
                }
            }
        }

        public string PercentageFormatted => $"{Percentage:F1}%";
    }
}
