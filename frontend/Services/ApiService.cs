using System;
using System.Net.Http;
using System.Net.WebSockets;
using System.Text;
using System.Text.Json;
using System.Text.Json.Serialization;
using System.Threading;
using System.Threading.Tasks;
using System.Collections.Generic;
using TimeTrackerWPF.Models;

namespace TimeTrackerWPF.Services
{
    /// <summary>
    /// Service for communicating with Python FastAPI backend
    /// </summary>
    public class ApiService : IDisposable
    {
        private readonly HttpClient _httpClient;
        private ClientWebSocket? _webSocket;
        private CancellationTokenSource? _wsCancellationToken;
        private readonly string _baseUrl;
        private readonly string _wsUrl;

        public event EventHandler<ActivityChangedEventArgs>? ActivityChanged;
        public event EventHandler<TimeUpdatedEventArgs>? TimeUpdated;
        public event EventHandler<StatusChangedEventArgs>? StatusChanged;
        public event EventHandler<string>? WebSocketError;

        public ApiService(string baseUrl = "http://127.0.0.1:8000")
        {
            _baseUrl = baseUrl;
            _wsUrl = baseUrl.Replace("http://", "ws://").Replace("https://", "wss://");
            _httpClient = new HttpClient
            {
                BaseAddress = new Uri(_baseUrl),
                Timeout = TimeSpan.FromSeconds(30)
            };
        }

        #region HTTP API Methods

        public async Task<bool> CheckHealthAsync()
        {
            try
            {
                var response = await _httpClient.GetAsync("/");
                return response.IsSuccessStatusCode;
            }
            catch
            {
                return false;
            }
        }

        public async Task<TrackerStatus?> GetStatusAsync()
        {
            try
            {
                var response = await _httpClient.GetAsync("/api/status");
                response.EnsureSuccessStatusCode();
                var content = await response.Content.ReadAsStringAsync();
                return JsonSerializer.Deserialize<TrackerStatus>(content, new JsonSerializerOptions
                {
                    PropertyNameCaseInsensitive = true
                });
            }
            catch (Exception ex)
            {
                Console.WriteLine($"Error getting status: {ex.Message}");
                return null;
            }
        }

        public async Task<bool> StartTrackingAsync()
        {
            try
            {
                var response = await _httpClient.PostAsync("/api/start", null);
                return response.IsSuccessStatusCode;
            }
            catch (Exception ex)
            {
                Console.WriteLine($"Error starting tracking: {ex.Message}");
                return false;
            }
        }

        public async Task<bool> StopTrackingAsync()
        {
            try
            {
                var response = await _httpClient.PostAsync("/api/stop", null);
                return response.IsSuccessStatusCode;
            }
            catch (Exception ex)
            {
                Console.WriteLine($"Error stopping tracking: {ex.Message}");
                return false;
            }
        }

        public async Task<bool> PauseResumeTrackingAsync()
        {
            try
            {
                var response = await _httpClient.PostAsync("/api/pause", null);
                return response.IsSuccessStatusCode;
            }
            catch (Exception ex)
            {
                Console.WriteLine($"Error pausing/resuming tracking: {ex.Message}");
                return false;
            }
        }

        public async Task<TodayResponse?> GetTodayDataAsync()
        {
            try
            {
                var response = await _httpClient.GetAsync("/api/today");
                response.EnsureSuccessStatusCode();
                var content = await response.Content.ReadAsStringAsync();
                return JsonSerializer.Deserialize<TodayResponse>(content, new JsonSerializerOptions
                {
                    PropertyNameCaseInsensitive = true
                });
            }
            catch (Exception ex)
            {
                Console.WriteLine($"Error getting today's data: {ex.Message}");
                return null;
            }
        }

        public async Task<List<string>?> GetHistoryDatesAsync()
        {
            try
            {
                var response = await _httpClient.GetAsync("/api/history/dates");
                response.EnsureSuccessStatusCode();
                var content = await response.Content.ReadAsStringAsync();
                var result = JsonSerializer.Deserialize<DatesResponse>(content, new JsonSerializerOptions
                {
                    PropertyNameCaseInsensitive = true
                });
                return result?.Dates;
            }
            catch (Exception ex)
            {
                Console.WriteLine($"Error getting history dates: {ex.Message}");
                return null;
            }
        }

        public async Task<HistoricalDataResponse?> GetHistoricalDataAsync(string date)
        {
            try
            {
                var response = await _httpClient.GetAsync($"/api/history/{date}");
                response.EnsureSuccessStatusCode();
                var content = await response.Content.ReadAsStringAsync();
                return JsonSerializer.Deserialize<HistoricalDataResponse>(content, new JsonSerializerOptions
                {
                    PropertyNameCaseInsensitive = true
                });
            }
            catch (Exception ex)
            {
                Console.WriteLine($"Error getting historical data: {ex.Message}");
                return null;
            }
        }

        public async Task<GoalsRequest?> GetGoalsAsync()
        {
            try
            {
                var response = await _httpClient.GetAsync("/api/goals");
                response.EnsureSuccessStatusCode();
                var content = await response.Content.ReadAsStringAsync();
                return JsonSerializer.Deserialize<GoalsRequest>(content, new JsonSerializerOptions
                {
                    PropertyNameCaseInsensitive = true
                });
            }
            catch (Exception ex)
            {
                Console.WriteLine($"Error getting goals: {ex.Message}");
                return null;
            }
        }

        public async Task<bool> SaveGoalsAsync(GoalsRequest goals)
        {
            try
            {
                var json = JsonSerializer.Serialize(goals);
                var content = new StringContent(json, Encoding.UTF8, "application/json");
                var response = await _httpClient.PostAsync("/api/goals", content);
                return response.IsSuccessStatusCode;
            }
            catch (Exception ex)
            {
                Console.WriteLine($"Error saving goals: {ex.Message}");
                return false;
            }
        }

        public async Task<Dictionary<string, dynamic>?> GetHistoryRangeAsync(string start, string end)
        {
            try
            {
                var response = await _httpClient.GetAsync($"/api/history/range?start_date={start}&end_date={end}");
                response.EnsureSuccessStatusCode();
                var content = await response.Content.ReadAsStringAsync();
                // Return dynamic dictionary for now as structure is complex
                return JsonSerializer.Deserialize<Dictionary<string, dynamic>>(content);
            }
            catch (Exception ex)
            {
                Console.WriteLine($"Error getting history range: {ex.Message}");
                return null;
            }
        }

        #endregion

        #region WebSocket Methods

        public async Task ConnectWebSocketAsync()
        {
            try
            {
                if (_webSocket != null && _webSocket.State == WebSocketState.Open)
                {
                    return; // Already connected
                }

                _webSocket = new ClientWebSocket();
                _wsCancellationToken = new CancellationTokenSource();

                await _webSocket.ConnectAsync(new Uri($"{_wsUrl}/ws/updates"), _wsCancellationToken.Token);

                // Start receiving messages
                _ = Task.Run(async () => await ReceiveWebSocketMessagesAsync());
            }
            catch (Exception ex)
            {
                WebSocketError?.Invoke(this, $"WebSocket connection error: {ex.Message}");
            }
        }

        private async Task ReceiveWebSocketMessagesAsync()
        {
            var buffer = new byte[1024 * 4];

            try
            {
                while (_webSocket != null && _webSocket.State == WebSocketState.Open)
                {
                    var result = await _webSocket.ReceiveAsync(
                        new ArraySegment<byte>(buffer),
                        _wsCancellationToken?.Token ?? CancellationToken.None);

                    if (result.MessageType == WebSocketMessageType.Close)
                    {
                        await _webSocket.CloseAsync(WebSocketCloseStatus.NormalClosure, "", CancellationToken.None);
                        break;
                    }

                    var message = Encoding.UTF8.GetString(buffer, 0, result.Count);
                    HandleWebSocketMessage(message);
                }
            }
            catch (Exception ex)
            {
                WebSocketError?.Invoke(this, $"WebSocket receive error: {ex.Message}");
            }
        }

        private void HandleWebSocketMessage(string message)
        {
            try
            {
                var doc = JsonDocument.Parse(message);
                var root = doc.RootElement;

                if (!root.TryGetProperty("type", out var typeElement))
                {
                    return;
                }

                var messageType = typeElement.GetString();

                switch (messageType)
                {
                    case "activity_changed":
                        if (root.TryGetProperty("app_name", out var appName) &&
                            root.TryGetProperty("window_title", out var windowTitle))
                        {
                            ActivityChanged?.Invoke(this, new ActivityChangedEventArgs
                            {
                                AppName = appName.GetString() ?? "",
                                WindowTitle = windowTitle.GetString() ?? ""
                            });
                        }
                        break;

                    case "time_updated":
                        if (root.TryGetProperty("apps", out var apps) &&
                            root.TryGetProperty("total_time", out var totalTime))
                        {
                            var appsList = JsonSerializer.Deserialize<List<AppTimeData>>(apps.GetRawText(), new JsonSerializerOptions
                            {
                                PropertyNameCaseInsensitive = true
                            });

                            TimeUpdated?.Invoke(this, new TimeUpdatedEventArgs
                            {
                                Apps = appsList ?? new List<AppTimeData>(),
                                TotalTime = totalTime.GetDouble()
                            });
                        }
                        break;

                    case "status_changed":
                        if (root.TryGetProperty("status", out var status))
                        {
                            StatusChanged?.Invoke(this, new StatusChangedEventArgs
                            {
                                Status = status.GetString() ?? ""
                            });
                        }
                        break;
                }
            }
            catch (Exception ex)
            {
                Console.WriteLine($"Error handling WebSocket message: {ex.Message}");
            }
        }

        public async Task DisconnectWebSocketAsync()
        {
            if (_webSocket != null && _webSocket.State == WebSocketState.Open)
            {
                _wsCancellationToken?.Cancel();
                await _webSocket.CloseAsync(WebSocketCloseStatus.NormalClosure, "Closing", CancellationToken.None);
                _webSocket.Dispose();
                _webSocket = null;
            }
        }

        #endregion

        public void Dispose()
        {
            _httpClient?.Dispose();
            _wsCancellationToken?.Cancel();
            _webSocket?.Dispose();
        }
    }

    #region Event Args

    public class ActivityChangedEventArgs : EventArgs
    {
        public string AppName { get; set; } = "";
        public string WindowTitle { get; set; } = "";
    }

    public class TimeUpdatedEventArgs : EventArgs
    {
        public List<AppTimeData> Apps { get; set; } = new();
        public double TotalTime { get; set; }
    }

    public class StatusChangedEventArgs : EventArgs
    {
        public string Status { get; set; } = "";
    }

    #endregion
}
