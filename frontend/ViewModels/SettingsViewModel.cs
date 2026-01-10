using System.Windows.Input;

namespace TimeTrackerWPF.ViewModels
{
    public class SettingsViewModel : ViewModelBase
    {
        private bool _isDarkMode;

        public SettingsViewModel()
        {
            _isDarkMode = App.IsDarkMode;
            ToggleThemeCommand = new RelayCommand(_ => ToggleTheme());
        }

        public bool IsDarkMode
        {
            get => _isDarkMode;
            set
            {
                if (SetProperty(ref _isDarkMode, value))
                {
                    App.ToggleDarkMode(value);
                }
            }
        }

        public ICommand ToggleThemeCommand { get; }

        private void ToggleTheme()
        {
            IsDarkMode = !IsDarkMode;
        }
    }
}
