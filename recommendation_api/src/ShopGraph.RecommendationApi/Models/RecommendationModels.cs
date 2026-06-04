namespace ShopGraph.RecommendationApi.Models;

public record ExplanationFactor(string Signal, double Weight, string Reason);

public record RecommendationItem(
    int ProductId,
    double Score,
    int Rank,
    string? ModelType = "collaborative_filtering",
    string? WhyRecommended = null,
    List<ExplanationFactor>? ExplanationFactors = null);

public record SimilarProductItem(int ProductId, double Score);

public record RankingItem(int ProductId, int RankingPosition, double RankingScore, double PopularityScore, double AffinityScore);

public record CustomerPreferenceProfile(
    int CustomerId,
    string? PreferredCategory,
    string? PreferredBrand,
    double PurchaseFrequency,
    double EngagementScore,
    int RecencyDays,
    double TopProductAffinity);

public record RecommendationOpportunity(
    string CustomerSegment,
    string OpportunityCategory,
    string OpportunityType,
    string Priority,
    string Explanation,
    decimal EstimatedRevenueImpact,
    int TargetProductCount);

public record RecommendationsResponse(int CustomerId, List<RecommendationItem> Recommendations, string Source);

public record SimilarProductsResponse(int ProductId, List<SimilarProductItem> SimilarProducts, string Source);

public record RankingsResponse(string Category, List<RankingItem> Rankings, string Source);
