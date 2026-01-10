using System;
using System.Collections.ObjectModel;
using System.Linq;
using System.Windows.Threading;
using LiveCharts;
using LiveCharts.Wpf;
using TimeTrackerWPF.Models;
using TimeTrackerWPF.Services;

namespace TimeTrackerWPF.ViewModels
{
    public class DashboardViewModel : ViewModelBase
    {
        private double _totalTime;
        private string _totalTimeString = "00:00:00";
        private SeriesCollection _chartSeries;
        private ObservableCollection<AppTimeData> _appUsageList;

        public DashboardViewModel()
        {
            AppUsageList = new ObservableCollection<AppTimeData>();
            ChartSeries = new SeriesCollection();

            if (App.ApiService != null)
            {
                App.ApiService.TimeUpdated += OnTimeUpdated;
                // Add initial fetch
                _ = LoadInitialData();
            }
        }

        public string TotalTimeString
        {
            get => _totalTimeString;
            set => SetProperty(ref _totalTimeString, value);
        }

        public ObservableCollection<AppTimeData> AppUsageList
        {
            get => _appUsageList;
            set => SetProperty(ref _appUsageList, value);
        }

        public SeriesCollection ChartSeries
        {
            get => _chartSeries;
            set => SetProperty(ref _chartSeries, value);
        }

        private async System.Threading.Tasks.Task LoadInitialData()
        {
            var data = await App.ApiService!.GetTodayDataAsync();
            if (data != null)
            {
                UpdateData(data.Apps, data.TotalTime);
            }
        }

        private void OnTimeUpdated(object? sender, TimeUpdatedEventArgs e)
        {
            System.Windows.Application.Current.Dispatcher.Invoke(() =>
            {
                UpdateData(e.Apps, e.TotalTime);
            });
        }

        private void UpdateData(System.Collections.Generic.List<AppTimeData> apps, double totalTime)
        {
            _totalTime = totalTime;
            TimeSpan t = TimeSpan.FromSeconds(_totalTime);
            TotalTimeString = t.ToString(@"hh\:mm\:ss");

            // Update List
            AppUsageList.Clear();
            foreach (var app in apps)
            {
                AppUsageList.Add(app);
            }

            // Update Chart
            // Optimize: Update values instead of clearing if possible, but clearing is safer for now
            ChartSeries.Clear();
            foreach (var app in apps.Take(5)) // Top 5
            {
                ChartSeries.Add(new PieSeries
                {
                    Title = app.AppName,
                    Values = new ChartValues<double> { app.TimeSeconds },
                    DataLabels = true
                });
            }
        }
    }
}
