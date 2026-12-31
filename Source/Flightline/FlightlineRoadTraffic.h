#pragma once
#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "Async/Future.h"
#include "FlightlineRoadTraffic.generated.h"
class UInstancedStaticMeshComponent;
class ACameraActor;
UCLASS()
class FLIGHTLINE_API UFlightlineRoadTraffic : public UActorComponent {
 GENERATED_BODY()
public:
 UFlightlineRoadTraffic();
 void SetElevationSampler(TFunction<float(float,float)> Sampler) { ElevationSampler=MoveTemp(Sampler); }
 void SetGroundSampler(TFunction<bool(float,float,float&)> Sampler) { GroundSampler=MoveTemp(Sampler);RenderCars(); }
 void SetRoadSurfaceSampler(TFunction<bool(float,float,float&)> Sampler) { RoadSurfaceSampler=MoveTemp(Sampler);RenderCars(); }
 void SetPaused(bool Value) { bPaused=Value; }
 double GetMaxTickMS() const { return MaxTickMS; }
 double GetMaxApplyMS() const { return MaxApplyMS; }
 double GetLastPrepareMS() const { return LastPrepareMS; }
 double GetMaxRenderMS() const { return MaxRenderMS; }
 virtual void BeginPlay() override;
 virtual void TickComponent(float DeltaSeconds,ELevelTick TickType,FActorComponentTickFunction* Function) override;
private:
 friend class FFlightlineRoadMotion;
 struct FRoad { FString Key; TArray<FVector2D> Points; TArray<float> Distances; float Length=0,Speed=13.4f,SpawnMin=0,SpawnMax=0; bool bTwoWay=true; };
 struct FCar { int32 Road=0,Color=0; float Distance=0,Speed=0; int32 Direction=1; };
 using FRoadCache=TMap<FString,TSharedPtr<const TArray<FRoad>,ESPMode::ThreadSafe>>;
 struct FPreparedRoads { TArray<FRoad> Roads;TArray<FCar> Cars;FRoadCache Cache;double PrepareMS=0;int32 FilesRead=0,CacheHits=0; };
 TFuture<FPreparedRoads> PendingRoads;
 FRoadCache PreparedCache;
 double LastPrepareMS=0,MaxApplyMS=0,MaxTickMS=0,MaxRenderMS=0;
 int32 CompletedLoads=0,TotalFilesRead=0,TotalCacheHits=0;
 UPROPERTY() TArray<UInstancedStaticMeshComponent*> Meshes;
 UPROPERTY() ACameraActor* ValidationCamera=nullptr;
 TArray<FRoad> Roads; TArray<FCar> Cars;
 TMap<FIntPoint,FString> TileFiles;
 TArray<FVector4> GroundCoverage;
 bool bRequireCoverage=false;
 TFunction<float(float,float)> ElevationSampler;
 TFunction<bool(float,float,float&)> GroundSampler;
 TFunction<bool(float,float,float&)> RoadSurfaceSampler;
 FRandomStream Random{170172};
 FString DataRoot;
 FIntPoint LastTile{MAX_int32,MAX_int32};
 FVector LastTrafficCenter=FVector(MAX_flt);
 bool bValidation=false;float ValidationAge=0,NextValidationLog=5;double ValidationTravel=0;
 float TileSize=10000,RefreshAge=3,GroundRefreshAge=1; bool bPaused=true;
 void RefreshRoads(const FVector& View);
 void PollRoads();
 static FPreparedRoads PrepareRoads(const TArray<FString>& Files,FVector2D Center,const FRoadCache& Cache);
 void Populate();
 bool HasSpace(const FCar& Candidate,int32 Ignore=-1) const;
 bool HasGround(const FVector2D& Point,float Inset=0) const;
 bool SampleGround(const FVector2D& Point,float& Height) const;
 bool SampleVehicleSurface(const FVector2D& Point,float& Height) const;
 void RenderCars();
};
