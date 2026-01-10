using System;
using System.Collections.ObjectModel;
using System.Linq;
using System.Threading.Tasks;
using LiveCharts;
using LiveCharts.Wpf;
using TimeTrackerWPF.Models;

namespace TimeTrackerWPF.ViewModels
{
    public class HistoryViewModel : ViewModelBase
    {
        private ObservableCollection<string> _dates;
        private string? _selectedDate;
        private string _totalTimeString = "00:00:00";
        private SeriesCollection _historyChartSeries;
        private ObservableCollection<AppTimeData> _historyList;

        public HistoryViewModel()
        {
            Dates = new ObservableCollection<string>();
            HistoryList = new ObservableCollection<AppTimeData>();
            HistoryChartSeries = new SeriesCollection();

            _ = LoadDatesAsync();
        }

        public ObservableCollection<string> Dates
        {
            get => _dates;
            set => SetProperty(ref _dates, value);
        }

        public string? SelectedDate
        {
            get => _selectedDate;
            set
            {
                if (SetProperty(ref _selectedDate, value) && value != null)
                {
                    _ = LoadHistoryDataAsync(value);
                }
            }
        }

        public string TotalTimeString
        {
            get => _totalTimeString;
            set => SetProperty(ref _totalTimeString, value);
        }

        public ObservableCollection<AppTimeData> HistoryList
        {
            get => _historyList;
            set => SetProperty(ref _historyList, value);
        }

        public SeriesCollection HistoryChartSeries
        {
            get => _historyChartSeries;
            set => SetProperty(ref _historyChartSeries, value);
        }

        private async Task LoadDatesAsync()
        {
            var dates = await App.ApiService!.GetHistoryDatesAsync();
            if (dates != null)
            {
                Dates.Clear();
                foreach (var d in dates) Dates.Add(d);
                if (Dates.Any()) SelectedDate = Dates.First();
            }
        }

        private async Task LoadHistoryDataAsync(string date)
        {
            var data = await App.ApiService!.GetHistoricalDataAsync(date);
            if (data != null)
            {
                // Update List
                HistoryList.Clear();
                foreach (var app in data.Apps) HistoryList.Add(app);

                // Update Total Time
                TimeSpan t = TimeSpan.FromSeconds(data.TotalTime);
                TotalTimeString = t.ToString(@"hh\:mm\:ss");

                // Update Chart
                HistoryChartSeries.Clear();
                foreach (var app in data.Apps.Take(5))
                {
                    HistoryChartSeries.Add(new PieSeries
                    {
                        Title = app.AppName,
                        Values = new ChartValues<double> { app.TimeSeconds },
                        DataLabels = true
                    });
                }
            }
        }
    }
}
