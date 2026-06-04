using ShopGraph.RecommendationApi.Models;

namespace ShopGraph.RecommendationApi.Services;

public class RecommendationService : IRecommendationService
{
    private readonly IRedisCacheService _cache;
    private readonly IDbService _db;
    private readonly ILogger<RecommendationService> _logger;

    public RecommendationService(IRedisCacheService cache, IDbService db, ILogger<RecommendationService> logger)
    {
        _cache = cache;
        _db = db;
        _logger = logger;
    }

    public async Task<RecommendationsResponse> GetRecommendationsAsync(int customerId, CancellationToken ct = default)
    {
        var cacheKey = $"recs:user:{customerId}";
        var cached = await _cache.GetAsync<List<RecommendationItem>>(cacheKey, ct);

        if (cached is { Count: > 0 })
        {
            _logger.LogInformation("Cache hit for customer {CustomerId}", customerId);
            return new RecommendationsResponse(customerId, cached, "redis");
        }

        var dbRecs = await _db.QueryAsync<RecommendationItem>(
            @"SELECT dp.product_id AS ProductId, fr.recommendation_score AS Score,
                     fr.recommendation_rank AS Rank, fr.model_type AS ModelType,
                     NULL AS WhyRecommended, NULL AS ExplanationFactors
              FROM fct_recommendations fr
              JOIN dim_customer dc ON fr.customer_key = dc.customer_key
              JOIN dim_product dp ON fr.product_key = dp.product_key
              WHERE dc.customer_id = @CustomerId
              ORDER BY fr.recommendation_rank LIMIT 10",
            new { CustomerId = customerId }, ct);

        var recs = dbRecs.ToList();
        var source = recs.Count > 0 ? "postgresql" : "empty";
        if (recs.Count > 0 && recs.All(r => r.WhyRecommended is null))
        {
            source = "postgresql_no_explanations";
        }
        return new RecommendationsResponse(customerId, recs, source);
    }

    public async Task<SimilarProductsResponse> GetSimilarProductsAsync(int productId, CancellationToken ct = default)
    {
        var cacheKey = $"recs:similar:{productId}";
        var cached = await _cache.GetAsync<List<SimilarProductItem>>(cacheKey, ct);

        if (cached is { Count: > 0 })
            return new SimilarProductsResponse(productId, cached, "redis");

        var affinity = await _db.QueryAsync<SimilarProductItem>(
            @"SELECT dp2.product_id AS ProductId, mpa.affinity_score AS Score
              FROM mart_product_affinity mpa
              JOIN dim_product dp1 ON mpa.product_key_a = dp1.product_key
              JOIN dim_product dp2 ON mpa.product_key_b = dp2.product_key
              WHERE dp1.product_id = @ProductId
              ORDER BY mpa.affinity_score DESC LIMIT 5",
            new { ProductId = productId }, ct);

        var similar = affinity.ToList();
        return new SimilarProductsResponse(productId, similar, similar.Count > 0 ? "postgresql" : "empty");
    }
}
