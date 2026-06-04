namespace ShopGraph.RecommendationApi.Services;

public class MonitoringService : IMonitoringService
{
    private readonly IDbService _db;
    private readonly IRedisCacheService _cache;

    public MonitoringService(IDbService db, IRedisCacheService cache)
    {
        _db = db;
        _cache = cache;
    }

    public async Task<object> GetHealthSummaryAsync(CancellationToken ct = default)
    {
        var interactionCount = await _db.QueryAsync<int>("SELECT COUNT(*) FROM stg_interactions", ct: ct);
        var recommendationCount = await _db.QueryAsync<int>("SELECT COUNT(*) FROM fct_recommendations", ct: ct);

        return new
        {
            status = "healthy",
            platform = "ShopGraph",
            interactions = interactionCount.FirstOrDefault(),
            recommendations = recommendationCount.FirstOrDefault(),
            checkedAt = DateTime.UtcNow
        };
    }
}
