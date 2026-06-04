using ShopGraph.RecommendationApi.Models;

namespace ShopGraph.RecommendationApi.Services;

public class PreferenceService : IPreferenceService
{
    private readonly IRedisCacheService _cache;
    private readonly IDbService _db;

    public PreferenceService(IRedisCacheService cache, IDbService db)
    {
        _cache = cache;
        _db = db;
    }

    public async Task<CustomerPreferenceProfile?> GetCustomerPreferencesAsync(int customerId, CancellationToken ct = default)
    {
        var cacheKey = $"recs:prefs:{customerId}";
        var cached = await _cache.GetAsync<CustomerPreferenceProfile>(cacheKey, ct);
        if (cached is not null) return cached;

        var prefs = await _db.QueryAsync<CustomerPreferenceProfile>(
            @"SELECT dc.customer_id AS CustomerId, mcp.preferred_category AS PreferredCategory,
                     mcp.preferred_brand AS PreferredBrand, mcp.purchase_frequency AS PurchaseFrequency,
                     mcp.engagement_score AS EngagementScore, mcp.recency_days AS RecencyDays,
                     mcp.top_product_affinity AS TopProductAffinity
              FROM mart_customer_preferences mcp
              JOIN dim_customer dc ON mcp.customer_key = dc.customer_key
              WHERE dc.customer_id = @CustomerId LIMIT 1",
            new { CustomerId = customerId }, ct);

        return prefs.FirstOrDefault();
    }
}
