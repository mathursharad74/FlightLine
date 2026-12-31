#pragma once
#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "FlightlineAirports.generated.h"
class UInstancedStaticMeshComponent;class UProceduralMeshComponent;class UMaterialInterface;class UTextRenderComponent;class ACameraActor;
UCLASS()
class FLIGHTLINE_API UFlightlineAirports:public UActorComponent {
 GENERATED_BODY()
public:
 UFlightlineAirports();
 struct FRunway{FString Id,Name,Surface;FVector2D A,B;float Width=0,ZA=0,ZB=0,DisplacedA=0,DisplacedB=0;bool HaveZA=false,HaveZB=false,Lighted=false;};
 struct FAirport{int32 Id=0;FString Ident,Name,Region,Type;FVector2D P;float Z=0;bool HaveZ=false;TArray<FRunway> Runways;};
 bool IsReady();const TArray<FAirport>& Catalogue(){IsReady();return Airports;}
 void SetGroundSampler(TFunction<bool(float,float,float&)> F){Ground=MoveTemp(F);}
 void ToggleLocators(){Locators=!Locators;Age=2;}
 bool LocatorsEnabled()const{return Locators;}
 int32 NearbyCount()const{return Nearby.Num();}int32 FixtureCount()const{return LightCount;}
 double MaxWorkMilliseconds()const{return MaxWorkMs;}
 static float LocatorDiameterM(float DistanceM){return FMath::Clamp(DistanceM*.0035f,2.f,120.f);}
 virtual void BeginPlay()override;virtual void TickComponent(float,ELevelTick,FActorComponentTickFunction*)override;
private:
 friend class FFlightlineAirportRules;
 TArray<FAirport> Airports;TMap<FIntPoint,TArray<int32>> Buckets;TArray<int32> Nearby;
 UPROPERTY() UInstancedStaticMeshComponent* Lamps=nullptr;
 UPROPERTY() TArray<UTextRenderComponent*> Labels;
 UPROPERTY() TMap<FString,UProceduralMeshComponent*> Surfaces;
 TMap<FString,TArray<float>> SurfaceHeights;
 TSet<FString> ProvisionalSurfaces;
 UPROPERTY() UMaterialInterface* Asphalt=nullptr;
 UPROPERTY() UMaterialInterface* TerrainMaterial=nullptr;
 UPROPERTY() UMaterialInterface* PaintMaterial=nullptr;
 TFunction<bool(float,float,float&)> Ground;
 struct FJob{FString Key;int32 Airport=0,Runway=0;};TArray<FJob> Jobs;TSet<FString> Wanted;
 struct FSurface{FJob Job;int32 Steps=0,Columns=3,Row=0;bool Provisional=false;TArray<FVector> V,N;TArray<FVector2D> UV;TArray<FLinearColor> C;TArray<int32>I;};TUniquePtr<FSurface> Building;
 bool Attempted=false,Ready=false,Locators=true;float Age=2;int32 LightCount=0;double MaxWorkMs=0;
 void Select(const FVector2D&);void UpdateLights(const FVector&);void PumpSurface();
 UPROPERTY() ACameraActor* ReviewCamera=nullptr;
 FString ReviewIdent;double ReviewStarted=0;bool ReviewCaptured=false;
 void Review();
 bool Altitude(const FAirport&,float&)const;
};
