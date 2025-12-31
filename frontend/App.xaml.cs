using System.Windows;
using System.Windows.Media;
using MaterialDesignThemes.Wpf;
using TimeTrackerWPF.Services;

namespace TimeTrackerWPF
{
    public partial class App : Application
    {
        public static ApiService? ApiService { get; private set; }
        public static LocalStorageService LocalStorage { get; private set; } = LocalStorageService.Instance;
        public static AppSettings CurrentSettings { get; private set; } = new();
        public static bool IsDarkMode { get; set; } = false;
        private static readonly PaletteHelper _paletteHelper = new PaletteHelper();

        protected override async void OnStartup(StartupEventArgs e)
        {
            base.OnStartup(e);

            // Initialize API service
            ApiService = new ApiService("http://127.0.0.1:8000");

            // Load settings and apply dark mode
            try
            {
                CurrentSettings = await LocalStorage.LoadSettingsAsync();
                if (CurrentSettings.DarkMode)
                {
                    // Delay dark mode application until window is loaded
                    Dispatcher.BeginInvoke(new System.Action(() => ToggleDarkMode(true)), 
                        System.Windows.Threading.DispatcherPriority.Loaded);
                }
            }
            catch
            {
                // Use default settings if loading fails
            }
        }

        public static void ToggleDarkMode(bool isDark)
        {
            IsDarkMode = isDark;
            
            try
            {
                var paletteHelper = new PaletteHelper();
                var theme = paletteHelper.GetTheme();
                
                // Set base theme using Material Design
                if (isDark)
                {
                    theme.SetBaseTheme(Theme.Dark);
                }
                else
                {
                    theme.SetBaseTheme(Theme.Light);
                }
                
                paletteHelper.SetTheme(theme);
                
                // Update our custom colors
                UpdateCustomColors(isDark);
            }
            catch (System.Exception ex)
            {
                System.Diagnostics.Debug.WriteLine($"Error toggling dark mode: {ex.Message}");
            }
        }

        private static void UpdateCustomColors(bool isDark)
        {
            // Get the application resources
            var appResources = Application.Current.Resources;
            
            // Find CustomStyles.xaml in merged dictionaries and update it
            ResourceDictionary? customStyles = null;
            foreach (var dict in appResources.MergedDictionaries)
            {
                if (dict.Source?.ToString().Contains("CustomStyles") == true)
                {
                    customStyles = dict;
                    break;
                }
                // Also check nested merged dictionaries
                foreach (var nestedDict in dict.MergedDictionaries)
                {
                    if (nestedDict.Source?.ToString().Contains("CustomStyles") == true)
                    {
                        customStyles = nestedDict;
                        break;
                    }
                }
            }

            // Create new brushes based on theme
            var brushes = isDark ? GetDarkBrushes() : GetLightBrushes();
            
            // Update resources - must update in the right dictionary
            var targetDict = customStyles ?? appResources;
            
            foreach (var kvp in brushes)
            {
                targetDict[kvp.Key] = kvp.Value;
            }
            
            // Also update at app level to ensure propagation
            foreach (var kvp in brushes)
            {
                appResources[kvp.Key] = kvp.Value;
            }
        }

        private static System.Collections.Generic.Dictionary<string, SolidColorBrush> GetDarkBrushes()
        {
            return new System.Collections.Generic.Dictionary<string, SolidColorBrush>
            {
                ["BackgroundPrimary"] = new SolidColorBrush(Color.FromRgb(30, 30, 30)),
                ["BackgroundSecondary"] = new SolidColorBrush(Color.FromRgb(40, 40, 40)),
                ["BackgroundTertiary"] = new SolidColorBrush(Color.FromRgb(55, 55, 55)),
                ["TextPrimary"] = new SolidColorBrush(Color.FromRgb(255, 255, 255)),
                ["TextSecondary"] = new SolidColorBrush(Color.FromRgb(180, 180, 180)),
                ["TextTertiary"] = new SolidColorBrush(Color.FromRgb(140, 140, 140)),
                ["BorderLight"] = new SolidColorBrush(Color.FromRgb(70, 70, 70)),
                ["BorderMedium"] = new SolidColorBrush(Color.FromRgb(90, 90, 90)),
                ["AccentLight"] = new SolidColorBrush(Color.FromRgb(30, 58, 95)),
            };
        }

        private static System.Collections.Generic.Dictionary<string, SolidColorBrush> GetLightBrushes()
        {
            return new System.Collections.Generic.Dictionary<string, SolidColorBrush>
            {
                ["BackgroundPrimary"] = new SolidColorBrush(Color.FromRgb(255, 255, 255)),
                ["BackgroundSecondary"] = new SolidColorBrush(Color.FromRgb(248, 249, 250)),
                ["BackgroundTertiary"] = new SolidColorBrush(Color.FromRgb(241, 243, 244)),
                ["TextPrimary"] = new SolidColorBrush(Color.FromRgb(26, 26, 26)),
                ["TextSecondary"] = new SolidColorBrush(Color.FromRgb(95, 99, 104)),
                ["TextTertiary"] = new SolidColorBrush(Color.FromRgb(154, 160, 166)),
                ["BorderLight"] = new SolidColorBrush(Color.FromRgb(229, 231, 235)),
                ["BorderMedium"] = new SolidColorBrush(Color.FromRgb(209, 213, 219)),
                ["AccentLight"] = new SolidColorBrush(Color.FromRgb(239, 246, 255)),
            };
        }

        protected override void OnExit(ExitEventArgs e)
        {
            // Cleanup
            ApiService?.Dispose();
            base.OnExit(e);
        }
    }
}
