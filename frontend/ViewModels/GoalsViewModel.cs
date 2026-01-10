using System.Collections.ObjectModel;
using System.Threading.Tasks;
using System.Windows.Input;
using TimeTrackerWPF.Models;

namespace TimeTrackerWPF.ViewModels
{
    public class GoalsViewModel : ViewModelBase
    {
        private ObservableCollection<GoalItem> _dailyGoals;
        private ObservableCollection<GoalItem> _appLimits;

        public GoalsViewModel()
        {
            DailyGoals = new ObservableCollection<GoalItem>();
            AppLimits = new ObservableCollection<GoalItem>();
            SaveCommand = new RelayCommand(async _ => await SaveAsync());
            AddGoalCommand = new RelayCommand(_ => AddGoal());
            AddLimitCommand = new RelayCommand(_ => AddLimit());

            _ = LoadGoalsAsync();
        }

        public ObservableCollection<GoalItem> DailyGoals
        {
            get => _dailyGoals;
            set => SetProperty(ref _dailyGoals, value);
        }

        public ObservableCollection<GoalItem> AppLimits
        {
            get => _appLimits;
            set => SetProperty(ref _appLimits, value);
        }

        public ICommand SaveCommand { get; }
        public ICommand AddGoalCommand { get; }
        public ICommand AddLimitCommand { get; }

        private void AddGoal()
        {
            DailyGoals.Add(new GoalItem { TargetType = "category", TargetName = "Productivity", LimitSeconds = 3600, IsLimit = false });
        }

        private void AddLimit()
        {
            AppLimits.Add(new GoalItem { TargetType = "app", TargetName = "chrome.exe", LimitSeconds = 7200, IsLimit = true });
        }

        private async Task LoadGoalsAsync()
        {
            var goals = await App.ApiService!.GetGoalsAsync();
            if (goals != null)
            {
                DailyGoals.Clear();
                foreach (var g in goals.DailyGoals) DailyGoals.Add(g);

                AppLimits.Clear();
                foreach (var l in goals.AppLimits) AppLimits.Add(l);
            }
        }

        private async Task SaveAsync()
        {
            var request = new GoalsRequest
            {
                DailyGoals = new System.Collections.Generic.List<GoalItem>(DailyGoals),
                AppLimits = new System.Collections.Generic.List<GoalItem>(AppLimits)
            };
            await App.ApiService!.SaveGoalsAsync(request);
        }
    }
}
