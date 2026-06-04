FROM mcr.microsoft.com/dotnet/sdk:8.0 AS build
WORKDIR /src
COPY src/ShopGraph.RecommendationApi/ShopGraph.RecommendationApi.csproj src/ShopGraph.RecommendationApi/
RUN dotnet restore src/ShopGraph.RecommendationApi/ShopGraph.RecommendationApi.csproj
COPY src/ShopGraph.RecommendationApi/ src/ShopGraph.RecommendationApi/
COPY appsettings.json appsettings.Production.json ./
RUN dotnet publish src/ShopGraph.RecommendationApi/ShopGraph.RecommendationApi.csproj -c Release -o /app/publish

FROM mcr.microsoft.com/dotnet/aspnet:8.0
WORKDIR /app
COPY --from=build /app/publish .
EXPOSE 80
ENV ASPNETCORE_URLS=http://+:80
HEALTHCHECK --interval=30s --timeout=10s --retries=3 CMD wget --spider -q http://localhost:80/health || exit 1
ENTRYPOINT ["dotnet", "ShopGraph.RecommendationApi.dll"]
