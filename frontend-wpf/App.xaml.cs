using System.Windows;
using MaterialDesignThemes.Wpf;
using TimeTrackerWPF.Services;

namespace TimeTrackerWPF
{
    public partial class App : Application
    {
        public static ApiService? ApiService { get; private set; }
        public static bool IsDarkMode { get; set; } = false;
        private static readonly PaletteHelper _paletteHelper = new PaletteHelper();

        protected override void OnStartup(StartupEventArgs e)
        {
            base.OnStartup(e);

            // Initialize API service
            ApiService = new ApiService("http://127.0.0.1:8000");
        }

        public static void ToggleDarkMode(bool isDark)
        {
            IsDarkMode = isDark;
            ITheme theme = _paletteHelper.GetTheme();
            theme.SetBaseTheme(isDark ? Theme.Dark : Theme.Light);
            _paletteHelper.SetTheme(theme);
        }

        protected override void OnExit(ExitEventArgs e)
        {
            // Cleanup
            ApiService?.Dispose();
            base.OnExit(e);
        }
    }
}
