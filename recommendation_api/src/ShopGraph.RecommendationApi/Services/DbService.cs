using Dapper;
using Npgsql;
using ShopGraph.RecommendationApi.Options;
using Microsoft.Extensions.Options;

namespace ShopGraph.RecommendationApi.Services;

public class DbService : IDbService
{
    private readonly string _connectionString;

    public DbService(IOptions<DatabaseOptions> options)
    {
        _connectionString = options.Value.Postgres;
    }

    public async Task<IEnumerable<T>> QueryAsync<T>(string sql, object? parameters = null, CancellationToken ct = default)
    {
        await using var conn = new NpgsqlConnection(_connectionString);
        await conn.OpenAsync(ct);
        return await conn.QueryAsync<T>(sql, parameters);
    }

    public async Task<int> ExecuteAsync(string sql, object? parameters = null, CancellationToken ct = default)
    {
        await using var conn = new NpgsqlConnection(_connectionString);
        await conn.OpenAsync(ct);
        return await conn.ExecuteAsync(sql, parameters);
    }
}
