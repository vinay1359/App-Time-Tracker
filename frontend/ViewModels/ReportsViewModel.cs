using System;
using System.Threading.Tasks;
using System.Windows.Input;
using System.Collections.Generic;

namespace TimeTrackerWPF.ViewModels
{
    public class ReportsViewModel : ViewModelBase
    {
        private DateTime _startDate = DateTime.Now.AddDays(-7);
        private DateTime _endDate = DateTime.Now;
        private string _reportText = "Select a date range and click Generate.";

        public ReportsViewModel()
        {
            GenerateCommand = new RelayCommand(async _ => await GenerateReportAsync());
        }

        public DateTime StartDate
        {
            get => _startDate;
            set => SetProperty(ref _startDate, value);
        }

        public DateTime EndDate
        {
            get => _endDate;
            set => SetProperty(ref _endDate, value);
        }

        public string ReportText
        {
            get => _reportText;
            set => SetProperty(ref _reportText, value);
        }

        public ICommand GenerateCommand { get; }

        private async Task GenerateReportAsync()
        {
            ReportText = "Loading...";
            var data = await App.ApiService!.GetHistoryRangeAsync(StartDate.ToString("yyyy-MM-dd"), EndDate.ToString("yyyy-MM-dd"));
            
            if (data == null || data.Count == 0)
            {
                ReportText = "No data found for this range.";
                return;
            }

            // Simple text report generation
            System.Text.StringBuilder sb = new System.Text.StringBuilder();
            sb.AppendLine($"Report from {StartDate:yyyy-MM-dd} to {EndDate:yyyy-MM-dd}");
            sb.AppendLine("--------------------------------------------------");
            
            double totalRangeSeconds = 0;
            Dictionary<string, double> appTotals = new Dictionary<string, double>();

            foreach (var kvp in data)
            {
                // dynamic handling is tricky in strict C#, assuming JsonElement
                // Better to parse manually if possible, or just iterate keys
                // For now, let's assume we can traverse
                // This is a placeholder for real reporting logic
                sb.AppendLine($"Date: {kvp.Key}");
            }

            ReportText = sb.ToString();
        }
    }
}
