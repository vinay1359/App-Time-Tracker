using System;
using System.Threading.Tasks;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Input;
using System.Windows.Media;
using System.Windows.Media.Animation;
using System.Windows.Threading;
using TimeTrackerWPF.Services;
using TimeTrackerWPF.Views.Pages;
using MaterialDesignThemes.Wpf;

namespace TimeTrackerWPF.Views
{
    public partial class MainWindow : Window
    {
        private readonly ApiService _apiService;
        private readonly LocalStorageService _localStorage;
        private readonly DispatcherTimer _connectionCheckTimer;
        private readonly DispatcherTimer _activityUpdateTimer;
        private bool _isPaused = false;
        private bool _isConnected = false;
        private bool _isSidebarExpanded = true;
        private Button? _activeNavButton = null;
        private DateTime _selectedDate = DateTime.Today;

        public DateTime SelectedDate
        {
            get => _selectedDate;
            set
            {
                _selectedDate = value;
                UpdateDateDisplay();
                OnSelectedDateChanged();
            }
        }

        public MainWindow()
        {
            InitializeComponent();

            _apiService = App.ApiService ?? new ApiService();
            _localStorage = LocalStorageService.Instance;
            
            // Setup event handlers
            _apiService.ActivityChanged += OnActivityChanged;
            _apiService.TimeUpdated += OnTimeUpdated;
            _apiService.StatusChanged += OnStatusChanged;
            _apiService.WebSocketError += OnWebSocketError;

            // Setup timers
            _connectionCheckTimer = new DispatcherTimer
            {
                Interval = TimeSpan.FromSeconds(3)
            };
            _connectionCheckTimer.Tick += async (s, e) => await CheckConnectionAsync();

            _activityUpdateTimer = new DispatcherTimer
            {
                Interval = TimeSpan.FromSeconds(2)
            };
            _activityUpdateTimer.Tick += async (s, e) => await UpdateCurrentActivityAsync();

            // Start timers
            _connectionCheckTimer.Start();
            _activityUpdateTimer.Start();

            // Set initial active button
            _activeNavButton = BtnDashboard;
            
            // Update date
            _selectedDate = DateTime.Today;
            UpdateDateDisplay();
            TopBarCalendar.SelectedDate = DateTime.Today;
            
            // Initialize - load Dashboard page
            Loaded += async (s, e) =>
            {
                await InitializeAsync();
                await LoadSettingsAsync();
                
                // Force date display update after UI is fully loaded
                Dispatcher.InvokeAsync(() => 
                {
                    UpdateDateDisplay();
                }, System.Windows.Threading.DispatcherPriority.Loaded);
                
                var dashboardPage = new DashboardPage();
                dashboardPage.SetApiService(_apiService);
                dashboardPage.SetSelectedDate(_selectedDate);
                NavigateTo(dashboardPage);
            };
        }

        private void UpdateDateDisplay()
        {
            // Apply the template first to ensure all elements are loaded
            var dateButton = FindName("DateButton") as Button;
            if (dateButton != null)
            {
                dateButton.ApplyTemplate();
                
                // Update the day number in the calendar icon
                if (dateButton.Template?.FindName("DateDay", dateButton) is TextBlock dateDayText)
                {
                    dateDayText.Text = _selectedDate.Day.ToString("00");
                }
                
                // Update the month and year
                if (dateButton.Template?.FindName("DateMonthYear", dateButton) is TextBlock dateMonthYearText)
                {
                    dateMonthYearText.Text = _selectedDate.ToString("MMMM yyyy");
                }
                
                // Update the label (Today/Yesterday/Date)
                if (dateButton.Template?.FindName("DateLabel", dateButton) is TextBlock dateLabelText)
                {
                    if (_selectedDate.Date == DateTime.Today)
                    {
                        dateLabelText.Text = "Today";
                    }
                    else if (_selectedDate.Date == DateTime.Today.AddDays(-1))
                    {
                        dateLabelText.Text = "Yesterday";
                    }
                    else
                    {
                        dateLabelText.Text = _selectedDate.ToString("dddd");
                    }
                }
            }
        }
        
        private void DateButton_Click(object sender, RoutedEventArgs e)
        {
            CalendarPopup.IsOpen = !CalendarPopup.IsOpen;
        }

        private void OnSelectedDateChanged()
        {
            // Update the current page with the new date
            if (MainFrame.Content is DashboardPage dashboardPage)
            {
                dashboardPage.SetSelectedDate(_selectedDate);
            }
        }

        private void TopBarCalendar_SelectedDatesChanged(object sender, SelectionChangedEventArgs e)
        {
            if (TopBarCalendar.SelectedDate.HasValue)
            {
                var newDate = TopBarCalendar.SelectedDate.Value;
                if (newDate > DateTime.Today)
                {
                    MessageBox.Show("Cannot select future dates.", "Invalid Date", MessageBoxButton.OK, MessageBoxImage.Information);
                    TopBarCalendar.SelectedDate = DateTime.Today;
                    return;
                }
                SelectedDate = newDate;
                CalendarPopup.IsOpen = false;
            }
        }

        private async Task LoadSettingsAsync()
        {
            try
            {
                var settings = await _localStorage.LoadSettingsAsync();
                // Apply settings (e.g., minimize to tray behavior is handled by App.xaml.cs)
            }
            catch (Exception ex)
            {
                Console.WriteLine($"Error loading settings: {ex.Message}");
            }
        }

        private async Task InitializeAsync()
        {
            await CheckConnectionAsync();
            
            if (_isConnected)
            {
                await _apiService.ConnectWebSocketAsync();
            }
        }

        #region Sidebar Toggle

        private void BtnToggleSidebar_Click(object sender, RoutedEventArgs e)
        {
            ToggleSidebar();
        }

        private void AppIconButton_Click(object sender, RoutedEventArgs e)
        {
            ToggleSidebar();
        }

        private void ToggleSidebar()
        {
            _isSidebarExpanded = !_isSidebarExpanded;
            
            var storyboard = _isSidebarExpanded 
                ? (Storyboard)FindResource("ExpandSidebar") 
                : (Storyboard)FindResource("CollapseSidebar");
            
            storyboard.Begin(this);
            
            // Toggle visibility of text elements
            UpdateSidebarVisibility(_isSidebarExpanded);
        }

        private void UpdateSidebarVisibility(bool expanded)
        {
            var visibility = expanded ? Visibility.Visible : Visibility.Collapsed;
            
            LogoText.Visibility = visibility;
            NavLabel1.Visibility = visibility;
            NavLabel2.Visibility = visibility;
            NavDashboard.Visibility = visibility;
            NavApplications.Visibility = visibility;
            NavTimeline.Visibility = visibility;
            NavStatistics.Visibility = visibility;
            NavProductivity.Visibility = visibility;
            NavHistory.Visibility = visibility;
            NavSettings.Visibility = visibility;
            ConnectionInfo.Visibility = visibility;
            PauseResumeText.Visibility = visibility;
            
            // Toggle button visibility
            BtnToggleSidebar.Visibility = visibility;
            
            // Update icon in app button
            var appIconText = FindVisualChild<TextBlock>(AppIconButton, "AppIconText");
            var appIconMenu = FindVisualChild<PackIcon>(AppIconButton, "AppIconMenu");
            
            if (appIconText != null && appIconMenu != null)
            {
                appIconText.Visibility = expanded ? Visibility.Visible : Visibility.Collapsed;
                appIconMenu.Visibility = expanded ? Visibility.Collapsed : Visibility.Visible;
            }
            
            // Update tooltip
            AppIconButton.ToolTip = expanded ? "Click to collapse sidebar" : "Click to expand sidebar";
        }
        
        private T? FindVisualChild<T>(DependencyObject parent, string name) where T : FrameworkElement
        {
            for (int i = 0; i < VisualTreeHelper.GetChildrenCount(parent); i++)
            {
                var child = VisualTreeHelper.GetChild(parent, i);
                if (child is T element && element.Name == name)
                    return element;
                    
                var result = FindVisualChild<T>(child, name);
                if (result != null)
                    return result;
            }
            return null;
        }

        #endregion

        #region Navigation

        private void NavigationButton_Click(object sender, RoutedEventArgs e)
        {
            if (sender is not Button button) return;

            // Update active button
            if (_activeNavButton != null)
            {
                _activeNavButton.Tag = null;
            }
            button.Tag = "Active";
            _activeNavButton = button;

            // Navigate to appropriate page
            if (button == BtnDashboard)
            {
                PageTitle.Text = "Dashboard";
                PageSubtitle.Text = "Overview of your time tracking activity";
                var dashboardPage = new DashboardPage();
                dashboardPage.SetApiService(_apiService);
                NavigateTo(dashboardPage);
            }
            else if (button == BtnApplications)
            {
                PageTitle.Text = "Applications";
                PageSubtitle.Text = "All tracked applications and usage details";
                NavigateTo(new ApplicationsPage(_apiService));
            }
            else if (button == BtnTimeline)
            {
                PageTitle.Text = "Timeline";
                PageSubtitle.Text = "Visual timeline of your daily activity";
                NavigateTo(new TimelinePage(_apiService));
            }
            else if (button == BtnStatistics)
            {
                PageTitle.Text = "Statistics";
                PageSubtitle.Text = "Charts and analytics of your usage patterns";
                NavigateTo(new StatisticsPage(_apiService));
            }
            else if (button == BtnProductivity)
            {
                PageTitle.Text = "Productivity";
                PageSubtitle.Text = "Track and improve your productivity";
                NavigateTo(new ProductivityPage(_apiService));
            }
            else if (button == BtnHistory)
            {
                PageTitle.Text = "History";
                PageSubtitle.Text = "Browse your historical tracking data";
                NavigateTo(new HistoryPage(_apiService));
            }
            else if (button == BtnSettings)
            {
                PageTitle.Text = "Settings";
                PageSubtitle.Text = "Configure application preferences";
                NavigateTo(new SettingsPage(_apiService));
            }
        }

        private void NavigateTo(Page page)
        {
            MainFrame.Navigate(page);
        }

        #endregion

        #region Connection Management

        private async Task CheckConnectionAsync()
        {
            try
            {
                var isHealthy = await _apiService.CheckHealthAsync();
                
                if (isHealthy != _isConnected)
                {
                    _isConnected = isHealthy;
                    UpdateConnectionStatus(isHealthy);

                    if (isHealthy)
                    {
                        await _apiService.ConnectWebSocketAsync();
                    }
                }
            }
            catch
            {
                if (_isConnected)
                {
                    _isConnected = false;
                    UpdateConnectionStatus(false);
                }
            }
        }

        private void UpdateConnectionStatus(bool connected)
        {
            Dispatcher.Invoke(() =>
            {
                if (connected)
                {
                    ConnectionDot.Fill = new SolidColorBrush((Color)ColorConverter.ConvertFromString("#10B981"));
                    ConnectionText.Text = "Connected";
                }
                else
                {
                    ConnectionDot.Fill = new SolidColorBrush((Color)ColorConverter.ConvertFromString("#EF4444"));
                    ConnectionText.Text = "Disconnected";
                }
            });
        }

        private async Task UpdateCurrentActivityAsync()
        {
            if (!_isConnected) return;

            try
            {
                var status = await _apiService.GetStatusAsync();
                if (status != null && !string.IsNullOrEmpty(status.CurrentApp))
                {
                    Dispatcher.Invoke(() =>
                    {
                        CurrentAppName.Text = status.CurrentApp;
                    });
                }
            }
            catch
            {
                // Ignore errors in background updates
            }
        }

        #endregion

        #region WebSocket Event Handlers

        private void OnActivityChanged(object? sender, ActivityChangedEventArgs e)
        {
            Dispatcher.Invoke(() =>
            {
                CurrentAppName.Text = e.AppName;
            });
        }

        private void OnTimeUpdated(object? sender, TimeUpdatedEventArgs e)
        {
            // This will be handled by individual pages
        }

        private void OnStatusChanged(object? sender, StatusChangedEventArgs e)
        {
            Dispatcher.Invoke(() =>
            {
                switch (e.Status.ToLower())
                {
                    case "paused":
                        _isPaused = true;
                        UpdatePauseButton();
                        break;
                    case "resumed":
                        _isPaused = false;
                        UpdatePauseButton();
                        break;
                }
            });
        }

        private void OnWebSocketError(object? sender, string error)
        {
            Console.WriteLine($"WebSocket error: {error}");
        }

        #endregion

        #region Control Buttons

        private async void BtnPauseResume_Click(object sender, RoutedEventArgs e)
        {
            if (!_isConnected) return;

            try
            {
                await _apiService.PauseResumeTrackingAsync();
                _isPaused = !_isPaused;
                UpdatePauseButton();
            }
            catch (Exception ex)
            {
                MessageBox.Show($"Error: {ex.Message}", "Error", MessageBoxButton.OK, MessageBoxImage.Error);
            }
        }

        private void UpdatePauseButton()
        {
            if (_isPaused)
            {
                PauseResumeText.Text = "Resume Tracking";
                PauseResumeIcon.Kind = PackIconKind.Play;
            }
            else
            {
                PauseResumeText.Text = "Pause Tracking";
                PauseResumeIcon.Kind = PackIconKind.Pause;
            }
        }
        
        private void RefreshButton_Click(object sender, RoutedEventArgs e)
        {
            // Refresh current page
            if (MainFrame.Content is DashboardPage dashboardPage)
            {
                dashboardPage.RefreshData();
            }
        }

        #endregion

        #region Window Controls

        private void TitleBar_MouseLeftButtonDown(object sender, MouseButtonEventArgs e)
        {
            if (e.ClickCount == 2)
            {
                MaximizeButton_Click(sender, e);
            }
            else
            {
                DragMove();
            }
        }

        private void MinimizeButton_Click(object sender, RoutedEventArgs e)
        {
            WindowState = WindowState.Minimized;
        }
        
        private void MaximizeButton_Click(object sender, RoutedEventArgs e)
        {
            if (WindowState == WindowState.Maximized)
            {
                WindowState = WindowState.Normal;
                MaximizeIcon.Kind = PackIconKind.WindowMaximize;
            }
            else
            {
                WindowState = WindowState.Maximized;
                MaximizeIcon.Kind = PackIconKind.WindowRestore;
            }
        }

        private void CloseButton_Click(object sender, RoutedEventArgs e)
        {
            Close();
        }

        protected override void OnClosing(System.ComponentModel.CancelEventArgs e)
        {
            _connectionCheckTimer.Stop();
            _activityUpdateTimer.Stop();
            _apiService.DisconnectWebSocketAsync().Wait();
            base.OnClosing(e);
        }

        #endregion
    }
}
