#pragma once
#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "Async/Future.h"
#include "FlightlineDensityBudget.h"
#include "FlightlineCityScenery.generated.h"
class UMeshComponent;class UMaterialInterface;class UMaterialInstanceDynamic;class UStaticMesh;class ACameraActor;
USTRUCT()
struct FFlightlineCityActive {
 GENERATED_BODY()
 int32 Tier=0,Buildings=0,ExtraBuildings=0;
 UPROPERTY() TArray<UMeshComponent*> Components;
 UPROPERTY() TArray<UMaterialInstanceDynamic*> Materials;
};
UCLASS()
class FLIGHTLINE_API UFlightlineCityScenery : public UActorComponent {
 GENERATED_BODY()
public:
 UFlightlineCityScenery();
 virtual void BeginPlay() override;
 virtual void TickComponent(float,ELevelTick,FActorComponentTickFunction*) override;
 bool IsReady();
 struct FCity {int32 Id=0,MappedParts=-1;FString Name,Ascii,Jurisdiction,AirportIdent;double E=0,N=0;int64 Population=0;};
 const TArray<FCity>& Catalogue(){IsReady();return Cities;}
 bool FindCity(const FString&,FCity&);
 bool FindCity(int32,FCity&);
 static bool KeepBuilding(float Height,float Area,int32 Tier);
 int32 RenderedBuildings()const;
 double MaxCommitMilliseconds()const{return MaxCommitMs;}
 int32 DensityLevel()const{return ForcedDensity>=0?ForcedDensity:Density.Level;}
 int32 ExtraBuildings()const{int32 N=0;for(const auto& R:Active)N+=R.Value.ExtraBuildings;return N;}
 int32 DensityRetreats()const{return Density.Retreats;}
 double DensityBudgetMs()const{return Density.BudgetMs;}
private:
 friend class FFlightlineCityRules;
 friend class FFlightlineDensityRules;
 struct FEntry{FIntPoint Key;FString File;float MaxHeight=0;int32 Count=0;};
 struct FInstances {int32 Style=0;TArray<FTransform> Poses;TArray<FLinearColor> Colors;};
 struct FMesh {int32 Style=0;TArray<FVector> V,N;TArray<FVector2D> UV;TArray<FLinearColor> C;TArray<int32> I;};
 struct FBuild {FEntry Entry;int32 Tier=0,Buildings=0,ExtraBuildings=0;bool Valid=false;TArray<FInstances> Instances;TArray<FMesh> Meshes;double PrepareMs=0;};
 using FBuildPtr=TSharedPtr<FBuild,ESPMode::ThreadSafe>;
 using FActive=FFlightlineCityActive;
 UPROPERTY() TMap<FIntPoint,FFlightlineCityActive> Active;
 TMap<FIntPoint,FEntry> Entries;TArray<FCity> Cities;TMap<FIntPoint,int32> Wanted;TArray<FIntPoint> Queue;TSet<FIntPoint> Failed;
 TMap<FIntPoint,TArray<FIntPoint>> SpatialBuckets;
 TFuture<FBuildPtr> Pending;FBuildPtr Building;int32 InstanceCursor=0,MeshCursor=0;
 TArray<UMeshComponent*> Staging,Retiring;
 UPROPERTY() TArray<UMeshComponent*> Owned;
 UPROPERTY() TArray<UMaterialInterface*> Materials;
 UPROPERTY() TArray<UStaticMesh*> Shapes;
 UPROPERTY() TArray<UMaterialInstanceDynamic*> StagingMaterials;
 UPROPERTY() ACameraActor* ReviewCamera=nullptr;
 bool Attempted=false,Ready=false;float Age=3;FVector2D LastCenter=FVector2D(MAX_dbl);double MaxCommitMs=0,ReviewStarted=0;bool ReviewCaptured=false;
 TArray<double> ReviewFrames;double ReviewLast=0;
 FFlightlineDensityBudget Density;int32 ForcedDensity=-1;
 double DensityStarted=0,DensityLastFrame=0,DensityWindowStart=0;
 FVector2D DensityOrigin=FVector2D(MAX_dbl);TArray<double> DensityFrames;
 void UpdateDensity(const FVector2D& Center);
 static FBuildPtr Prepare(FEntry,int32,TFunction<bool(float,float,float&)>);
 void Plan(FVector2D);
 void Pump();
 void Review();
};
