using System.Text.Json;
using Microsoft.AspNetCore.Diagnostics.HealthChecks;
using Microsoft.Extensions.Diagnostics.HealthChecks;
using Microsoft.OpenApi.Models;
using Polly;
using Polly.Extensions.Http;
using Serilog;
using ShopGraph.RecommendationApi.HealthChecks;
using ShopGraph.RecommendationApi.Options;
using ShopGraph.RecommendationApi.Services;
using StackExchange.Redis;

Log.Logger = new LoggerConfiguration().WriteTo.Console().CreateBootstrapLogger();

try
{
    var builder = WebApplication.CreateBuilder(args);

    builder.Host.UseSerilog((ctx, lc) => lc.ReadFrom.Configuration(ctx.Configuration));

    builder.Services.AddOptions<DatabaseOptions>().Bind(builder.Configuration.GetSection("ConnectionStrings")).ValidateDataAnnotations().ValidateOnStart();
    builder.Services.AddOptions<RedisOptions>().Bind(builder.Configuration.GetSection("Redis")).ValidateDataAnnotations().ValidateOnStart();
    builder.Services.AddOptions<KafkaOptions>().Bind(builder.Configuration.GetSection("Kafka")).ValidateDataAnnotations().ValidateOnStart();
    builder.Services.AddOptions<MLflowOptions>().Bind(builder.Configuration.GetSection("MLflow")).ValidateDataAnnotations().ValidateOnStart();
    builder.Services.AddOptions<ElasticsearchOptions>().Bind(builder.Configuration.GetSection("Elasticsearch")).ValidateDataAnnotations().ValidateOnStart();

    var retryPolicy = HttpPolicyExtensions.HandleTransientHttpError()
        .WaitAndRetryAsync(3, retry => TimeSpan.FromSeconds(Math.Pow(2, retry)));

    builder.Services.AddHttpClient("mlflow-health", (sp, http) =>
    {
        var opt = sp.GetRequiredService<Microsoft.Extensions.Options.IOptions<MLflowOptions>>().Value;
        http.BaseAddress = new Uri(opt.TrackingUri);
        http.Timeout = TimeSpan.FromSeconds(opt.RequestTimeoutSeconds);
    }).AddPolicyHandler(retryPolicy);

    var redisOptions = builder.Configuration.GetSection("Redis").Get<RedisOptions>() ?? new RedisOptions();
    builder.Services.AddSingleton<IConnectionMultiplexer>(
        ConnectionMultiplexer.Connect($"{redisOptions.Host}:{redisOptions.Port}"));

    builder.Services.AddSingleton<IDbService, DbService>();
    builder.Services.AddSingleton<IRedisCacheService, RedisCacheService>();
    builder.Services.AddSingleton<IRecommendationService, RecommendationService>();
    builder.Services.AddSingleton<IRankingService, RankingService>();
    builder.Services.AddSingleton<IPreferenceService, PreferenceService>();
    builder.Services.AddSingleton<IOpportunityService, OpportunityService>();
    builder.Services.AddSingleton<IMonitoringService, MonitoringService>();

    builder.Services.AddHealthChecks()
        .AddCheck<PostgresHealthCheck>("postgres", tags: new[] { "db", "critical" })
        .AddCheck<RedisHealthCheck>("redis", tags: new[] { "cache", "critical" })
        .AddCheck<MLflowHealthCheck>("mlflow", tags: new[] { "ml" });

    builder.Services.AddCors(o => o.AddDefaultPolicy(p => p.AllowAnyOrigin().AllowAnyMethod().AllowAnyHeader()));
    builder.Services.AddControllers().AddNewtonsoftJson();
    builder.Services.AddEndpointsApiExplorer();
    builder.Services.AddSwaggerGen(c =>
    {
        c.SwaggerDoc("v1", new OpenApiInfo
        {
            Title = "ShopGraph Recommendation API",
            Version = "v1.0",
            Description = "Real-time e-commerce recommendation and ranking platform API. Author: Nitin Reddy Bommidi",
            Contact = new OpenApiContact { Name = "Nitin Reddy Bommidi" }
        });
    });

    var app = builder.Build();

    app.UseSerilogRequestLogging();
    app.UseSwagger();
    app.UseSwaggerUI(c => c.SwaggerEndpoint("/swagger/v1/swagger.json", "ShopGraph API v1.0"));

    app.Use(async (context, next) =>
    {
        var requestId = context.Request.Headers["X-Request-ID"].FirstOrDefault() ?? Guid.NewGuid().ToString();
        context.Response.Headers["X-Request-ID"] = requestId;
        await next();
    });

    app.UseCors();
    app.MapControllers();

    app.MapHealthChecks("/health", new HealthCheckOptions
    {
        ResponseWriter = async (ctx, report) =>
        {
            ctx.Response.ContentType = "application/json";
            var payload = new
            {
                status = report.Status.ToString(),
                platform = "ShopGraph",
                results = report.Entries.Select(e => new { key = e.Key, status = e.Value.Status.ToString() })
            };
            await ctx.Response.WriteAsync(JsonSerializer.Serialize(payload));
        }
    });

    app.MapHealthChecks("/health/ready", new HealthCheckOptions
    {
        Predicate = check => check.Tags.Contains("critical"),
        ResponseWriter = async (ctx, report) =>
        {
            ctx.Response.ContentType = "application/json";
            await ctx.Response.WriteAsync(JsonSerializer.Serialize(new { status = report.Status.ToString() }));
        }
    });

    app.MapHealthChecks("/health/live", new HealthCheckOptions
    {
        Predicate = _ => false,
        ResponseWriter = async (ctx, _) =>
        {
            ctx.Response.ContentType = "application/json";
            await ctx.Response.WriteAsync(JsonSerializer.Serialize(new { status = "Healthy" }));
        }
    });

    Log.Information("ShopGraph Recommendation API starting...");
    app.Run();
}
catch (Exception ex)
{
    Log.Fatal(ex, "ShopGraph API terminated unexpectedly");
}
finally
{
    Log.CloseAndFlush();
}
