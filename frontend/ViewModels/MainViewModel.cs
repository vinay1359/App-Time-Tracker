using System;
using System.Threading.Tasks;
using System.Windows.Input;
using TimeTrackerWPF.Services;
using TimeTrackerWPF.Models;

namespace TimeTrackerWPF.ViewModels
{
    public class MainViewModel : ViewModelBase
    {
        private ViewModelBase? _currentView;
        private string _statusMessage = "Ready";
        private bool _isConnected;
        private bool _isTracking;
        private bool _isPaused;

        public MainViewModel()
        {
            // Initialize commands
            NavigateDashboardCommand = new RelayCommand(_ => NavigateTo("Dashboard"));
            NavigateHistoryCommand = new RelayCommand(_ => NavigateTo("History"));
            NavigateGoalsCommand = new RelayCommand(_ => NavigateTo("Goals"));
            NavigateReportsCommand = new RelayCommand(_ => NavigateTo("Reports"));
            NavigateSettingsCommand = new RelayCommand(_ => NavigateTo("Settings"));
            
            ToggleTrackingCommand = new RelayCommand(async _ => await ToggleTrackingAsync());
            TogglePauseCommand = new RelayCommand(async _ => await TogglePauseAsync());
            
            // Initial navigation
            NavigateTo("Dashboard");

            // Setup API events
            if (App.ApiService != null)
            {
                App.ApiService.StatusChanged += OnStatusChanged;
                App.ApiService.WebSocketError += OnWebSocketError;
                _ = Task.Run(async () => await CheckConnectionAsync());
            }
        }

        public ViewModelBase? CurrentView
        {
            get => _currentView;
            set => SetProperty(ref _currentView, value);
        }

        public string StatusMessage
        {
            get => _statusMessage;
            set => SetProperty(ref _statusMessage, value);
        }

        public bool IsConnected
        {
            get => _isConnected;
            set => SetProperty(ref _isConnected, value);
        }

        public bool IsTracking
        {
            get => _isTracking;
            set => SetProperty(ref _isTracking, value);
        }

        public bool IsPaused
        {
            get => _isPaused;
            set => SetProperty(ref _isPaused, value);
        }

        public ICommand NavigateDashboardCommand { get; }
        public ICommand NavigateHistoryCommand { get; }
        public ICommand NavigateGoalsCommand { get; }
        public ICommand NavigateReportsCommand { get; }
        public ICommand NavigateSettingsCommand { get; }
        public ICommand ToggleTrackingCommand { get; }
        public ICommand TogglePauseCommand { get; }

        private void NavigateTo(string destination)
        {
            switch (destination)
            {
                case "Dashboard":
                    CurrentView = new DashboardViewModel();
                    break;
                case "History":
                    CurrentView = new HistoryViewModel();
                    break;
                case "Goals":
                    CurrentView = new GoalsViewModel();
                    break;
                case "Reports":
                    CurrentView = new ReportsViewModel();
                    break;
                case "Settings":
                    CurrentView = new SettingsViewModel();
                    break;
            }
        }

        private async Task CheckConnectionAsync()
        {
            if (App.ApiService == null) return;
            
            IsConnected = await App.ApiService.CheckHealthAsync();
            if (IsConnected)
            {
                await App.ApiService.ConnectWebSocketAsync();
                var status = await App.ApiService.GetStatusAsync();
                if (status != null)
                {
                    UpdateStatus(status);
                }
            }
            else
            {
                StatusMessage = "Backend Disconnected";
            }
        }

        private async Task ToggleTrackingAsync()
        {
            if (App.ApiService == null) return;

            if (IsTracking)
                await App.ApiService.StopTrackingAsync();
            else
                await App.ApiService.StartTrackingAsync();
            
            // Refresh status
            var status = await App.ApiService.GetStatusAsync();
            if (status != null) UpdateStatus(status);
        }

        private async Task TogglePauseAsync()
        {
            if (App.ApiService == null) return;
            
            await App.ApiService.PauseResumeTrackingAsync();
            
            // Refresh status
            var status = await App.ApiService.GetStatusAsync();
            if (status != null) UpdateStatus(status);
        }

        private void OnStatusChanged(object? sender, StatusChangedEventArgs e)
        {
            // Update UI based on status
            StatusMessage = $"Status: {e.Status}";
            // Ideally re-fetch full status to sync state
            System.Windows.Application.Current.Dispatcher.Invoke(async () => 
            {
                var status = await App.ApiService!.GetStatusAsync();
                if (status != null) UpdateStatus(status);
            });
        }

        private void OnWebSocketError(object? sender, string error)
        {
            StatusMessage = "Connection Error";
            IsConnected = false;
        }

        private void UpdateStatus(TrackerStatus status)
        {
            IsTracking = status.IsRunning;
            IsPaused = status.IsPaused;
            StatusMessage = IsPaused ? "Paused" : (IsTracking ? "Tracking Active" : "Stopped");
            IsConnected = true;
        }
    }
}
