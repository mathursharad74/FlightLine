#pragma once
#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "Async/Future.h"
#include "FlightlineVegetation.generated.h"
class UHierarchicalInstancedStaticMeshComponent;
class UStaticMesh;
class ACameraActor;
UCLASS()
class FLIGHTLINE_API UFlightlineVegetation : public UActorComponent {
 GENERATED_BODY()
public:
 UFlightlineVegetation();
 void SetElevationSampler(TFunction<bool(float,float,float&)> Sampler){ElevationSampler=MoveTemp(Sampler);LastCenter=FVector2D(MAX_dbl);RefreshAge=3;}
 virtual void BeginPlay() override;
 virtual void TickComponent(float,ELevelTick,FActorComponentTickFunction*) override;
 int32 GetTreeCount() const{return TreeCount;}
 int32 GetShrubCount() const{return ShrubCount;}
 int32 GetGrassCount() const{return GrassCount;}
 double GetMaxWorkSliceMs()const{return MaxWorkSliceMs;}
 double GetMaxCommitMs()const{return MaxCommitMs;}
 double GetLastPreparationMs()const{return LastPreparationMs;}
 double GetLastMaskPreparationMs()const{return LastMaskPreparationMs;}
 int32 GetRefreshCount()const{return RefreshCount;}
private:
 friend class FFlightlineVegetationMasks;
 friend class FFlightlineVegetationCandidates;
 struct FPolygon {TArray<TArray<FVector2D>> Rings;FBox2D Bounds;};
 struct FSegment {FVector2D A,B;float Radius=12;};
 struct FCover {TArray<uint8> Pixels;};
 struct FMaskFiles{FIntPoint Key;FString Cover,Water,Road;};
 struct FMaskData{TMap<FIntPoint,FCover> Covers;TArray<FPolygon> Water;TArray<FSegment> Roads;TMap<FIntPoint,TArray<int32>> WaterCells,BuildingCells,RoadCells;FIntPoint Tile;double Milliseconds=0;};
 struct FCandidate{FVector2D P;uint32 Seed;double Distance;};
 struct FCandidateData{TArray<FCandidate> Kinds[3];double Milliseconds=0;};
 using FMaskPtr=TSharedPtr<FMaskData,ESPMode::ThreadSafe>;
 using FCandidatePtr=TSharedPtr<FCandidateData,ESPMode::ThreadSafe>;
 using FBoundsPtr=TSharedPtr<const TArray<FBox2D>,ESPMode::ThreadSafe>;
 UPROPERTY() TArray<UHierarchicalInstancedStaticMeshComponent*> Plants;
 UPROPERTY() TArray<UStaticMesh*> GeneratedMeshes;
 UPROPERTY() ACameraActor* DiagnosticCamera=nullptr;
 TFunction<bool(float,float,float&)> ElevationSampler;
 FString Root;TMap<FIntPoint,FString> CoverFiles,WaterFiles,RoadFiles;
 TMap<FIntPoint,FCover> Covers;
 TArray<FPolygon> Towns,Buildings,LocalWater;
 TArray<FVector4> GroundCoverage;
 TArray<FSegment> Runways,LocalRoads;
 TMap<FIntPoint,TArray<int32>> WaterCells,BuildingCells,RoadCells;
 FVector2D LastCenter=FVector2D(MAX_dbl);FIntPoint LastTile{MAX_int32,MAX_int32};
 float RefreshAge=3;int32 TreeCount=0,ShrubCount=0,GrassCount=0;
 bool bReady=false,bRegionalCoordinates=false;
 FBoundsPtr BuildingBounds;
 TFuture<FMaskPtr> MaskPreparation;
 TFuture<FCandidatePtr> CandidatePreparation;
 FCandidatePtr Candidates;
 TArray<FTransform> PendingTransforms[8];
 FVector2D BuildCenter=FVector2D::ZeroVector;
 int32 PlacementKind=0,PlacementIndex=0,PendingCounts[3]={0,0,0},CommitStage=-1,RefreshCount=0;
 bool bPlacing=false;
 double MaxWorkSliceMs=0,MaxCommitMs=0,LastPreparationMs=0,LastMaskPreparationMs=0;
 bool WorkBusy()const{return MaskPreparation.IsValid()||CandidatePreparation.IsValid()||bPlacing||CommitStage>=0;}
 void PumpWork(double BudgetMs,bool Priming=false);
 void StartCandidates();
 static FMaskPtr PrepareMasks(TArray<FMaskFiles> Files,FBoundsPtr Bounds,FVector2D Center);
 static FCandidatePtr PrepareCandidates(FVector2D Center);
 bool bDiagnostic=false,bDiagnosticSelected=false;
 float DiagnosticAge=0;int32 DiagnosticCapture=0;
 FVector DiagnosticFocus=FVector::ZeroVector;
 void DiagnosticTick(float);
 void Refresh(const FVector2D&);
 void LoadLocalMasks(const FVector2D&);
 FVector2D SourcePoint(const FVector2D&)const;
 uint8 ClassifySource(const FVector2D&)const;
 uint8 Classify(const FVector2D&) const;
 bool Permits(const FVector2D&,int32 Kind,float& Height) const;
 static bool Inside(const FVector2D&,const FPolygon&);
 static float DistanceToSegment(const FVector2D&,const FSegment&);
 static bool AllowedClass(uint8,int32);
};
