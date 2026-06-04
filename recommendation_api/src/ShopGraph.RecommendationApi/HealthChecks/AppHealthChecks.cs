using System.Text.Json;
using Microsoft.Extensions.Diagnostics.HealthChecks;
using ShopGraph.RecommendationApi.Options;
using Microsoft.Extensions.Options;

namespace ShopGraph.RecommendationApi.HealthChecks;

public class PostgresHealthCheck : IHealthCheck
{
    private readonly DatabaseOptions _options;

    public PostgresHealthCheck(IOptions<DatabaseOptions> options) => _options = options.Value;

    public async Task<HealthCheckResult> CheckHealthAsync(HealthCheckContext context, CancellationToken ct = default)
    {
        try
        {
            await using var conn = new Npgsql.NpgsqlConnection(_options.Postgres);
            await conn.OpenAsync(ct);
            return HealthCheckResult.Healthy("PostgreSQL connected");
        }
        catch (Exception ex)
        {
            return HealthCheckResult.Unhealthy("PostgreSQL unavailable", ex);
        }
    }
}

public class RedisHealthCheck : IHealthCheck
{
    private readonly RedisOptions _options;

    public RedisHealthCheck(IOptions<RedisOptions> options) => _options = options.Value;

    public async Task<HealthCheckResult> CheckHealthAsync(HealthCheckContext context, CancellationToken ct = default)
    {
        try
        {
            var redis = await StackExchange.Redis.ConnectionMultiplexer.ConnectAsync($"{_options.Host}:{_options.Port}");
            var db = redis.GetDatabase();
            await db.PingAsync();
            return HealthCheckResult.Healthy("Redis connected");
        }
        catch (Exception ex)
        {
            return HealthCheckResult.Unhealthy("Redis unavailable", ex);
        }
    }
}

public class MLflowHealthCheck : IHealthCheck
{
    private readonly IHttpClientFactory _httpClientFactory;
    private readonly MLflowOptions _options;

    public MLflowHealthCheck(IHttpClientFactory httpClientFactory, IOptions<MLflowOptions> options)
    {
        _httpClientFactory = httpClientFactory;
        _options = options.Value;
    }

    public async Task<HealthCheckResult> CheckHealthAsync(HealthCheckContext context, CancellationToken ct = default)
    {
        try
        {
            var client = _httpClientFactory.CreateClient("mlflow-health");
            var response = await client.GetAsync("/health", ct);
            return response.IsSuccessStatusCode
                ? HealthCheckResult.Healthy("MLflow connected")
                : HealthCheckResult.Degraded("MLflow returned non-success status");
        }
        catch (Exception ex)
        {
            return HealthCheckResult.Degraded("MLflow unavailable", ex);
        }
    }
}
