using ShopGraph.RecommendationApi.Models;

namespace ShopGraph.RecommendationApi.Services;

public class OpportunityService : IOpportunityService
{
    private readonly IDbService _db;

    public OpportunityService(IDbService db) => _db = db;

    public async Task<List<RecommendationOpportunity>> GetOpportunitiesAsync(CancellationToken ct = default)
    {
        var opportunities = await _db.QueryAsync<RecommendationOpportunity>(
            @"SELECT customer_segment AS CustomerSegment, opportunity_category AS OpportunityCategory,
                     opportunity_type AS OpportunityType, priority AS Priority, explanation AS Explanation,
                     estimated_revenue_impact AS EstimatedRevenueImpact, target_product_count AS TargetProductCount
              FROM mart_recommendation_opportunities
              ORDER BY estimated_revenue_impact DESC LIMIT 20", ct: ct);

        return opportunities.ToList();
    }
}
