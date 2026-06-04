using ShopGraph.RecommendationApi.Models;

namespace ShopGraph.RecommendationApi.Services;

public interface IRecommendationService
{
    Task<RecommendationsResponse> GetRecommendationsAsync(int customerId, CancellationToken ct = default);
    Task<SimilarProductsResponse> GetSimilarProductsAsync(int productId, CancellationToken ct = default);
}

public interface IRankingService
{
    Task<RankingsResponse> GetRankingsAsync(string category, CancellationToken ct = default);
}

public interface IPreferenceService
{
    Task<CustomerPreferenceProfile?> GetCustomerPreferencesAsync(int customerId, CancellationToken ct = default);
}

public interface IOpportunityService
{
    Task<List<RecommendationOpportunity>> GetOpportunitiesAsync(CancellationToken ct = default);
}

public interface IDbService
{
    Task<IEnumerable<T>> QueryAsync<T>(string sql, object? parameters = null, CancellationToken ct = default);
    Task<int> ExecuteAsync(string sql, object? parameters = null, CancellationToken ct = default);
}

public interface IRedisCacheService
{
    Task<T?> GetAsync<T>(string key, CancellationToken ct = default);
    Task SetAsync<T>(string key, T value, TimeSpan? expiry = null, CancellationToken ct = default);
}

public interface IMonitoringService
{
    Task<object> GetHealthSummaryAsync(CancellationToken ct = default);
}
