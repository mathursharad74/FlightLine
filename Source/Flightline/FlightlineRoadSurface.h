#pragma once
#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "Async/Future.h"
#include "FlightlineRoadSurface.generated.h"
class UProceduralMeshComponent;
class UMaterialInterface;
class UMaterialInstanceDynamic;
UCLASS()
class FLIGHTLINE_API UFlightlineRoadSurface : public UActorComponent {
 GENERATED_BODY()
public:
 UFlightlineRoadSurface();
 void SetGroundSampler(TFunction<bool(float,float,float&)> Value){GroundSampler=MoveTemp(Value);LastCenter=FVector2D(MAX_dbl);Age=3;}
 void PrimeAt(float East,float North);
 bool TrySurfaceHeight(float East,float North,float& Height) const;
 int32 GetRenderedQuadCount()const{return Quads.Num();}
 double GetMaxWorkSliceMs()const{return MaxWorkSliceMs;}
 double GetMaxCommitMs()const{return MaxCommitMs;}
 double GetLastPreparationMs()const{return LastPreparationMs;}
 int32 GetRefreshCount()const{return RefreshCount;}
 virtual void BeginPlay()override;
 virtual void TickComponent(float,ELevelTick,FActorComponentTickFunction*)override;
private:
 friend class FFlightlineRoadSurfaceContact;
 friend class UFlightlineRegionalTerrain; // Packaged visual-review camera reads actual published quads.
 friend class FFlightlineBridgeContinuity;
 struct FQuad{FVector P[4];FBox2D Bounds;};
 struct FCandidate{FVector2D P[4],UV[4],Tangent;float Deck[2]={-MAX_flt,-MAX_flt}; bool Structure=false,Pier=false,Ramp=false;};
 struct FBeam{FVector A,B;float Width=1,Depth=1;FLinearColor Color=FLinearColor(.35f,.36f,.34f);};
 struct FPrepared{TArray<FCandidate> Candidates;TArray<FBeam> Beams;int32 Bridges=0,Routes=0;double Milliseconds=0;};
 struct FRetiredData{TArray<FQuad> Quads;TMap<FIntPoint,TArray<int32>> Cells;};
 using FPreparedPtr=TSharedPtr<FPrepared,ESPMode::ThreadSafe>;
 UPROPERTY() TArray<UProceduralMeshComponent*> Meshes;
 UPROPERTY() TArray<UProceduralMeshComponent*> BuildingMeshes;
 UPROPERTY() TArray<UProceduralMeshComponent*> RetiringMeshes;
 UPROPERTY() UMaterialInterface* Material=nullptr;
 UPROPERTY() UMaterialInterface* StructureMaterial=nullptr;
 UPROPERTY() UMaterialInstanceDynamic* ActiveRoadMaterial=nullptr;
 UPROPERTY() UMaterialInstanceDynamic* ActiveStructureMaterial=nullptr;
 UPROPERTY() UMaterialInstanceDynamic* BuildingRoadMaterial=nullptr;
 UPROPERTY() UMaterialInstanceDynamic* BuildingStructureMaterial=nullptr;
 TArray<FVector> StructureVertices,StructureNormals;TArray<FVector2D> StructureUV;TArray<int32> StructureIndices;TArray<FLinearColor> StructureColors;
 int32 BeamIndex=0;FString BridgeFile;
 TFunction<bool(float,float,float&)> GroundSampler;
 TMap<FIntPoint,FString> Files;
 TArray<FQuad> Quads,BuildingQuads;TMap<FIntPoint,TArray<int32>> Cells,BuildingCells;
 TArray<FVector> ChunkVertices,ChunkNormals,ChunkTangents;
 TArray<FVector2D> ChunkUV;TArray<int32> ChunkIndices;
 TFuture<FPreparedPtr> Preparation;FPreparedPtr Prepared;
 FVector2D BuildCenter=FVector2D::ZeroVector;
 int32 LastTerrainCount=-1; bool bTerrainRefreshPending=false;
 int32 CandidateIndex=0,RefreshCount=0;bool bBuilding=false;
 double MaxWorkSliceMs=0,MaxCommitMs=0,LastPreparationMs=0;
 FString Root;FVector2D LastCenter=FVector2D(MAX_dbl);float Age=3;bool bReady=false;
 void Rebuild(const FVector2D&);
 void PumpBuild(double BudgetMs,bool Priming=false);
 void CommitChunk(bool Priming);
 void AppendBeam(const FBeam& Beam);
 bool BuildQuad(const FCandidate& C,FQuad& Q)const;
 static FPreparedPtr Prepare(const TArray<FString>& Paths,FVector2D Center,const FString& Bridges=FString());
 static bool TriangleHeight(const FVector2D&,const FVector&,const FVector&,const FVector&,float&);
};
