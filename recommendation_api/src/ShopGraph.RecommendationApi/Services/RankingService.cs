using ShopGraph.RecommendationApi.Models;

namespace ShopGraph.RecommendationApi.Services;

public class RankingService : IRankingService
{
    private readonly IRedisCacheService _cache;
    private readonly IDbService _db;

    public RankingService(IRedisCacheService cache, IDbService db)
    {
        _cache = cache;
        _db = db;
    }

    public async Task<RankingsResponse> GetRankingsAsync(string category, CancellationToken ct = default)
    {
        var cacheKey = $"recs:rankings:{category.ToLower()}";
        var cached = await _cache.GetAsync<List<RankingItem>>(cacheKey, ct);

        if (cached is { Count: > 0 })
            return new RankingsResponse(category, cached, "redis");

        var rankings = await _db.QueryAsync<RankingItem>(
            @"SELECT dp.product_id AS ProductId, fr.ranking_position AS RankingPosition,
                     fr.ranking_score AS RankingScore, fr.popularity_score AS PopularityScore,
                     fr.affinity_score AS AffinityScore
              FROM fct_rankings fr
              JOIN dim_product dp ON fr.product_key = dp.product_key
              JOIN dim_category dc ON fr.category_key = dc.category_key
              WHERE LOWER(dc.category_name) = LOWER(@Category)
              ORDER BY fr.ranking_position LIMIT 20",
            new { Category = category }, ct);

        var items = rankings.ToList();
        return new RankingsResponse(category, items, items.Count > 0 ? "postgresql" : "empty");
    }
}
