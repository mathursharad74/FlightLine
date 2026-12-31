#pragma once
#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "FlightlineTerrainElevation.generated.h"

// Numeric MassGIS DEM sampler. Coordinates are inherited east/north metres;
// heights are source NAVD88 metres. No ellipsoidal or arbitrary altitude offset.
UCLASS(ClassGroup=(Flightline),meta=(BlueprintSpawnableComponent))
class FLIGHTLINE_API UFlightlineTerrainElevation : public UActorComponent
{
 GENERATED_BODY()
public:
 UFlightlineTerrainElevation();
 virtual void BeginPlay() override;
 bool Initialize(const FString& OptionalRoot=FString());
 bool TrySample(double EastM,double NorthM,float& HeightM);
 int32 GetIndexedTileCount() const{return TileFiles.Num();}
 int32 GetCachedTileCount() const{return Cache.Num();}
private:
 struct FCachedTile {TArray<float> Samples;uint64 LastUse=0;bool bAvailable=false;};
 FString Root;
 TMap<FIntPoint,FString> TileFiles;
 TMap<FIntPoint,FCachedTile> Cache;
 uint64 UseCounter=0;
 int32 Grid=257;
 double TileSize=10000,Step=39.0625;
 bool bAttemptedInitialization=false;
 const FCachedTile* GetTile(FIntPoint Tile);
 bool TryTile(FIntPoint Tile,double EastM,double NorthM,float& HeightM);
};
