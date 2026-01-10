using System;
using System.Globalization;
using System.Windows.Data;

namespace TimeTrackerWPF.Converters
{
    public class BooleanToTextConverter : IValueConverter
    {
        public object Convert(object value, Type targetType, object parameter, CultureInfo culture)
        {
            if (value is bool isTracking && isTracking)
                return "Stop Tracking";
            return "Start Tracking";
        }

        public object ConvertBack(object value, Type targetType, object parameter, CultureInfo culture) => throw new NotImplementedException();
    }
}
