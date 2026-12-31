#pragma once
#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "FlightlineRunwayLights.generated.h"
class UInstancedStaticMeshComponent;
class ACameraActor;
class UProceduralMeshComponent;
UCLASS()
class FLIGHTLINE_API UFlightlineRunwayLights : public UActorComponent {
 GENERATED_BODY()
public:
 UFlightlineRunwayLights();
 void SetGroundSampler(TFunction<bool(float,float,float&)> Sampler) { GroundSampler=MoveTemp(Sampler);UpdateHeights(); }
 virtual void BeginPlay() override;
 virtual void TickComponent(float DeltaSeconds,ELevelTick TickType,FActorComponentTickFunction* Function) override;
 static FLinearColor EdgeColor(float RemainingM,float LengthM);
 static FLinearColor CenterColor(float RemainingM,int32 Index);
 static FLinearColor EndColor(bool ViewedFromOutside);
 static double LocatorDiameterCm(double DistanceCm);
 int32 SurfaceCount()const;
 void SetSurfaceVisibility(bool Visible);
 void SetSurfaceRayTracing(bool Visible);
private:
 friend class FFlightlineRunwayLightRules;
 struct FRunway { FVector2D A,B;float Width;bool bCenterline;bool bHighIntensity; };
 struct FFixture { FVector Position;int32 Runway=0,Kind=0,Index=0;float Station=0;bool bGroundAvailable=false;float LastGroundHeight=0; };
 TArray<FRunway> Runways;TArray<FFixture> Fixtures;
 UPROPERTY() TArray<UProceduralMeshComponent*> RunwaySurfaces;
 void BuildRunwaySurfaces();
 UPROPERTY() UInstancedStaticMeshComponent* Lamps=nullptr;
 UPROPERTY() UInstancedStaticMeshComponent* Housings=nullptr;
 UPROPERTY() ACameraActor* DiagnosticCamera=nullptr;
 TFunction<bool(float,float,float&)> GroundSampler;
 float UpdateAge=0,HeightUpdateAge=1,ValidationAge=0;int32 CaptureIndex=0;bool bValidation=false;
 void UpdateHeights();
 void UpdateColors(const FVector& Viewer);
 void UpdateDiagnostic();
};
