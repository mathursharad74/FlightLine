#pragma once
#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "Async/Future.h"
#include "FlightlineRegionalTerrain.generated.h"
class ACameraActor;class UProceduralMeshComponent;class UMaterialInterface;class UStaticMeshComponent;
UCLASS()
class FLIGHTLINE_API UFlightlineRegionalTerrain:public UActorComponent {
 GENERATED_BODY()
public:
 UFlightlineRegionalTerrain();
 virtual void BeginPlay()override;
 virtual void TickComponent(float,ELevelTick,FActorComponentTickFunction*)override;
 bool IsReady();
 static int32 QualityStride(double Distance,const float* Errors);
 static float SnowCoverage(float HeightM,float Slope,double Latitude,bool Water=false);
 static FColor SatelliteMappedColor(FColor Mapped,FLinearColor Satellite);
 void SetWetness(float Value);
 void PrimeAt(double East,double North);
 bool TryHeight(double East,double North,float& Height)const;
 bool HasVisualCoverage(double East,double North)const;
 int32 ActiveCount()const{return Active.Num();}
 double MaxCommitMilliseconds()const{return MaxCommitMs;}
 int32 ShoreResourceUploads()const{return ShoreUploads;}
 void Visit(double Latitude,double Longitude,double Height=2500);
private:
 friend class UFlightlineCityScenery;
 friend class FFlightlineRegionalRules;
 friend class FFlightlineTerrainVisuals;
 friend class FFlightlineCoastalRules;
 struct FEntry{FIntPoint Key;FString File,MaskFile,ImageFile,ShoreFile,ColorFile,CoastFile;FVector2D Center;float PeakError[5]={0,0,0,0,0};bool SeaCoast=false;};
 struct FChunk{TArray<FVector> V,N;TArray<FVector2D> UV;TArray<int32> I;TArray<FLinearColor> Colors;};
 struct FMip{int32 W=0,H=0;TArray64<uint8> Pixels;};
 struct FPrepared{FIntPoint Key;int32 Stride=1,Grid=451;FVector2D Origin;TArray<FVector> Points;TArray<uint8> Sea;TArray<FChunk> Chunks;TArray<FMip> Mips,ShoreMips,CoastMips;bool SeaCoast=false,HasShore=false;bool Valid=false,UnknownLand=false,HasWater=false;double PrepareMs=0;};
 using FData=TSharedPtr<FPrepared,ESPMode::ThreadSafe>;
 struct FActive{FData Data;TArray<UProceduralMeshComponent*> Components;};
 TMap<FIntPoint,FEntry> Entries;TMap<FIntPoint,FActive> Active;
 TMap<FIntPoint,int32> Wanted;TArray<FIntPoint> Queue;
 TSet<FIntPoint> Failed;
 TFuture<FData> Pending;FData Building;int32 ChunkCursor=0;
 TArray<UProceduralMeshComponent*> Staging,Retiring;
 UPROPERTY() TArray<UProceduralMeshComponent*> Owned;
 UPROPERTY() UMaterialInterface* Material=nullptr;
 UPROPERTY() UMaterialInterface* BuildingMaterial=nullptr;
 UPROPERTY() UStaticMeshComponent* Ocean=nullptr;
 bool BuildingShoreUploaded=false,BuildingCoastUploaded=false;int32 ShoreUploads=0;
 FString Root;bool Attempted=false,Ready=false;FVector2D LastCenter=FVector2D(MAX_dbl);float Age=3,Wetness=0;double MaxCommitMs=0;
 UPROPERTY() ACameraActor* ReviewCamera=nullptr;
 FVector SurfaceRoadAnchor=FVector::ZeroVector,SurfaceRoadForward=FVector::ForwardVector;bool SurfaceRoadFound=false;
 double ReviewStarted=0,ReviewLast=0,ReviewCaptureAge=0;int32 BridgeReviewCapture=0;bool ReviewCaptured=false;TArray<double> ReviewFrames;
 void TickReview();
 void Plan(FVector2D Center);
 void Pump(bool Synchronous=false);
 static FData Prepare(FEntry Entry,int32 Stride);
 static bool HeightAt(const FPrepared&,double E,double N,float& H);
};
