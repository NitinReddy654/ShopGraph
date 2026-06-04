using Microsoft.AspNetCore.Mvc;
using ShopGraph.RecommendationApi.Services;

namespace ShopGraph.RecommendationApi.Controllers;

[ApiController]
[Route("recommendations")]
public class RecommendationsController : ControllerBase
{
    private readonly IRecommendationService _recommendations;

    public RecommendationsController(IRecommendationService recommendations) => _recommendations = recommendations;

    /// <summary>Get personalized product recommendations for a customer</summary>
    [HttpGet("{customerId:int}")]
    public async Task<IActionResult> GetRecommendations(int customerId, CancellationToken ct)
    {
        var result = await _recommendations.GetRecommendationsAsync(customerId, ct);
        return Ok(result);
    }
}

[ApiController]
[Route("products")]
public class ProductsController : ControllerBase
{
    private readonly IRecommendationService _recommendations;

    public ProductsController(IRecommendationService recommendations) => _recommendations = recommendations;

    /// <summary>Get similar products for a given product</summary>
    [HttpGet("{productId:int}/similar")]
    public async Task<IActionResult> GetSimilarProducts(int productId, CancellationToken ct)
    {
        var result = await _recommendations.GetSimilarProductsAsync(productId, ct);
        return Ok(result);
    }
}

[ApiController]
[Route("rankings")]
public class RankingsController : ControllerBase
{
    private readonly IRankingService _rankings;

    public RankingsController(IRankingService rankings) => _rankings = rankings;

    /// <summary>Get ranked product list for a category</summary>
    [HttpGet("{category}")]
    public async Task<IActionResult> GetRankings(string category, CancellationToken ct)
    {
        var result = await _rankings.GetRankingsAsync(category, ct);
        return Ok(result);
    }
}

[ApiController]
[Route("customer-preferences")]
public class CustomerPreferencesController : ControllerBase
{
    private readonly IPreferenceService _preferences;

    public CustomerPreferencesController(IPreferenceService preferences) => _preferences = preferences;

    /// <summary>Get customer preference scorecard</summary>
    [HttpGet("{customerId:int}")]
    public async Task<IActionResult> GetPreferences(int customerId, CancellationToken ct)
    {
        var result = await _preferences.GetCustomerPreferencesAsync(customerId, ct);
        if (result is null) return NotFound(new { message = $"No preferences found for customer {customerId}" });
        return Ok(result);
    }
}

[ApiController]
[Route("recommendation-opportunities")]
public class OpportunitiesController : ControllerBase
{
    private readonly IOpportunityService _opportunities;

    public OpportunitiesController(IOpportunityService opportunities) => _opportunities = opportunities;

    /// <summary>Get prescriptive recommendation opportunities</summary>
    [HttpGet]
    public async Task<IActionResult> GetOpportunities(CancellationToken ct)
    {
        var result = await _opportunities.GetOpportunitiesAsync(ct);
        return Ok(new { opportunities = result, count = result.Count });
    }
}

[ApiController]
[Route("api/monitor")]
public class MonitoringController : ControllerBase
{
    private readonly IMonitoringService _monitoring;

    public MonitoringController(IMonitoringService monitoring) => _monitoring = monitoring;

    /// <summary>Get platform health summary</summary>
    [HttpGet("health")]
    public async Task<IActionResult> GetHealth(CancellationToken ct)
    {
        var summary = await _monitoring.GetHealthSummaryAsync(ct);
        return Ok(summary);
    }
}
