#pragma once
#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "Async/Future.h"
#include "FlightlineTerrainScenery.generated.h"
class UFlightlineTerrainElevation;class UProceduralMeshComponent;class UTexture2D;class UMaterialInterface;class UMaterialInstanceDynamic;class UStaticMeshComponent;class AStaticMeshActor;class IImageWrapperModule;
UCLASS()
class FLIGHTLINE_API UFlightlineTerrainScenery : public UActorComponent {
 GENERATED_BODY()
public:
 UFlightlineTerrainScenery();
 void SetElevationComponent(UFlightlineTerrainElevation* Value);
 void PrimeAt(float East,float North);
 void NotifyRegionalChange(){RebaseExisting();}
 bool TryRenderedHeight(float East,float North,float& Height) const;
 bool HasVisualCoverage(float East,float North) const;
 int32 GetRenderedTileCount() const{return Tiles.Num();}
 int32 GetFailedTileCount() const{return FailedTiles.Num();}
 double GetMaxStreamingCommitMilliseconds() const{return MaxCommitMs;}
 void SetWeatherWetness(float Value);
 virtual void BeginPlay() override;
 virtual void TickComponent(float,ELevelTick,FActorComponentTickFunction*) override;
private:
 friend class FFlightlineRenderedTerrain;
 struct FImage {FString File,Coverage;FVector4 Bounds;};
 struct FTile {FIntPoint Key;TArray<float> Heights;TArray<uint8> Valid,KnownWater;};
 struct FLand {TArray<TArray<FVector2D>> Rings;FBox2D Bounds;};
 struct FPreparedTile;
 UPROPERTY() UFlightlineTerrainElevation* Elevation=nullptr;
 UPROPERTY() UMaterialInterface* TerrainMaterial=nullptr;
 UPROPERTY() TArray<UProceduralMeshComponent*> Meshes;
 UPROPERTY() TArray<UTexture2D*> Textures;
 UPROPERTY() TArray<UMaterialInstanceDynamic*> Materials;
 UPROPERTY() UStaticMeshComponent* Ocean=nullptr;
 TArray<FTile> Tiles;TArray<FLand> Land;
 TMap<FIntPoint,FImage> Images;
 TSharedPtr<const TMap<FIntPoint,FString>,ESPMode::ThreadSafe> DEMFiles;
 IImageWrapperModule* ImageModule=nullptr;
 TFuture<TSharedPtr<FPreparedTile,ESPMode::ThreadSafe>> Preparation;
 TArray<FIntPoint> WorkQueue;
 TSet<FIntPoint> FailedTiles;
 FIntPoint PreparingKey{MAX_int32,MAX_int32};
 TMap<TWeakObjectPtr<AActor>,float> OriginalActorZ;
 TSet<TWeakObjectPtr<AActor>> HiddenOldAerial;
 TArray<TWeakObjectPtr<AStaticMeshActor>> RebaseActors;
 int32 RebaseCursor=0,AerialE=0,AerialN=0,AerialE0=0,AerialN0=0,AerialE1=0,AerialN1=0;
 bool bRebaseAgain=false,bAerialChecking=false;
 FString Root;FIntPoint LastTile{MAX_int32,MAX_int32};float Age=3,Wetness=0;
 double MaxCommitMs=0;
 bool bInitialized=false;
 void Refresh(const FIntPoint&,bool Synchronous=false);
 bool BuildTile(FIntPoint Key,const FImage& Image);
 static TSharedPtr<FPreparedTile,ESPMode::ThreadSafe> PrepareTile(FIntPoint Key,FImage Image,FString DataRoot,TArray<FLand> LandCopy,TSharedPtr<const TMap<FIntPoint,FString>,ESPMode::ThreadSafe> DEM,IImageWrapperModule* Decoder);
 bool CommitTile(const TSharedPtr<FPreparedTile,ESPMode::ThreadSafe>& Prepared);
 TArray<FLand> TileLand(FIntPoint Key) const;
 void PumpStreaming();
 void RebaseExisting();
 void ProcessRebase(double BudgetMilliseconds=.8,int32 QueryBudget=512);
 bool IsLand(const FVector2D&,const TArray<int32>&) const;
 static bool TriangleHeight(float U,float V,float A,float B,float C,float D,float& H);
};
