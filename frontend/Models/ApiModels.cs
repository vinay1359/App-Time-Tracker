using System.Collections.Generic;
using System.Text.Json.Serialization;

namespace TimeTrackerWPF.Models
{
    public class TrackerStatus
    {
        [JsonPropertyName("is_running")]
        public bool IsRunning { get; set; }
        [JsonPropertyName("is_paused")]
        public bool IsPaused { get; set; }
        [JsonPropertyName("current_app")]
        public string? CurrentApp { get; set; }
        [JsonPropertyName("current_window")]
        public string? CurrentWindow { get; set; }
    }

    public class AppTimeData
    {
        [JsonPropertyName("app_name")]
        public string AppName { get; set; } = "";
        
        [JsonPropertyName("time_seconds")]
        public double TimeSeconds { get; set; }
        
        [JsonPropertyName("percentage")]
        public double Percentage { get; set; }
    }

    public class TodayResponse
    {
        [JsonPropertyName("date")]
        public string Date { get; set; } = "";
        
        [JsonPropertyName("apps")]
        public List<AppTimeData> Apps { get; set; } = new();
        
        [JsonPropertyName("total_time")]
        public double TotalTime { get; set; }
        
        [JsonPropertyName("is_paused")]
        public bool IsPaused { get; set; }
        
        [JsonPropertyName("current_app")]
        public string? CurrentApp { get; set; }
        
        [JsonPropertyName("current_window")]
        public string? CurrentWindow { get; set; }
    }

    public class HistoricalDataResponse
    {
        [JsonPropertyName("date")]
        public string Date { get; set; } = "";
        [JsonPropertyName("apps")]
        public List<AppTimeData> Apps { get; set; } = new();
        [JsonPropertyName("total_time")]
        public double TotalTime { get; set; }
    }

    public class DatesResponse
    {
        [JsonPropertyName("dates")]
        public List<string> Dates { get; set; } = new();
    }

    public class GoalItem
    {
        [JsonPropertyName("target_type")]
        public string TargetType { get; set; } = "app"; // "app", "category", "total"
        [JsonPropertyName("target_name")]
        public string TargetName { get; set; } = "";
        [JsonPropertyName("limit_seconds")]
        public double LimitSeconds { get; set; }
        [JsonPropertyName("is_limit")]
        public bool IsLimit { get; set; } // True = Limit (max), False = Goal (min)
        [JsonPropertyName("enabled")]
        public bool Enabled { get; set; } = true;
    }

    public class GoalsRequest
    {
        [JsonPropertyName("daily_goals")]
        public List<GoalItem> DailyGoals { get; set; } = new();
        [JsonPropertyName("app_limits")]
        public List<GoalItem> AppLimits { get; set; } = new();
    }
}
