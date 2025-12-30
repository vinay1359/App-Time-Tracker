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
        private readonly DispatcherTimer _connectionCheckTimer;
        private readonly DispatcherTimer _activityUpdateTimer;
        private bool _isPaused = false;
        private bool _isConnected = false;
        private bool _isSidebarExpanded = true;
        private Button? _activeNavButton = null;

        public MainWindow()
        {
            InitializeComponent();

            _apiService = App.ApiService ?? new ApiService();
            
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
            TodayDate.Text = DateTime.Now.ToString("MMMM dd, yyyy");
            
            // Initialize - load Dashboard page
            Loaded += async (s, e) =>
            {
                await InitializeAsync();
                var dashboardPage = new DashboardPage();
                dashboardPage.SetApiService(_apiService);
                NavigateTo(dashboardPage);
            };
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
            _isSidebarExpanded = !_isSidebarExpanded;
            
            var storyboard = _isSidebarExpanded 
                ? (Storyboard)FindResource("ExpandSidebar") 
                : (Storyboard)FindResource("CollapseSidebar");
            
            storyboard.Begin(this);
            
            // Toggle visibility of text elements
            UpdateSidebarVisibility(_isSidebarExpanded);
            
            // Update toggle icon
            ToggleIcon.Kind = _isSidebarExpanded ? PackIconKind.MenuOpen : PackIconKind.Menu;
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
            
            // Toggle between icon-only and full header
            BtnToggleSidebar.Visibility = visibility;
            AppIconBorder.Visibility = visibility;
            BtnToggleSidebarIcon.Visibility = expanded ? Visibility.Collapsed : Visibility.Visible;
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
