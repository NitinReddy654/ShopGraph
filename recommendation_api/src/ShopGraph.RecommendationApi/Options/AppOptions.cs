using System.ComponentModel.DataAnnotations;

namespace ShopGraph.RecommendationApi.Options;

public class DatabaseOptions
{
    [Required]
    public string Postgres { get; set; } = string.Empty;
}

public class RedisOptions
{
    [Required]
    public string Host { get; set; } = "redis";
    public int Port { get; set; } = 6379;
    public int RecommendationTtlSeconds { get; set; } = 3600;
}

public class KafkaOptions
{
    [Required]
    public string BootstrapServers { get; set; } = "kafka:29092";
    public string Topic { get; set; } = "shopgraph.clickstream";
}

public class MLflowOptions
{
    [Required]
    public string TrackingUri { get; set; } = "http://mlflow:5000";
    public int RequestTimeoutSeconds { get; set; } = 30;
}

public class ElasticsearchOptions
{
    [Required]
    public string Url { get; set; } = "http://elasticsearch:9200";
    public string Index { get; set; } = "shopgraph-analytics";
}
