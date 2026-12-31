#pragma once
#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "FlightlineRouteGuides.generated.h"
class UInstancedStaticMeshComponent;
class UTextRenderComponent;
class ACameraActor;
class UCanvas;
UCLASS()
class FLIGHTLINE_API UFlightlineRouteGuides : public UActorComponent {
 GENERATED_BODY()
public:
 UFlightlineRouteGuides();
 virtual void BeginPlay() override;
 virtual void TickComponent(float,ELevelTick,FActorComponentTickFunction*) override;
 void Toggle();
 void CycleDestination();
 void DrawGuideHUD(UCanvas*);
 static const TCHAR* DestinationName(int32);
 static FVector2D Endpoint(int32);
 static double DestinationRangeNM(int32,FVector,double* Bearing=nullptr);
 struct FGate {FVector Center,Forward;};
 static TArray<FGate> BuildRoute(int32 Destination=2);
 static int32 NextGate(const TArray<FGate>&,FVector Position);
 static constexpr double AltitudeM=1524.;
 static constexpr double WidthM=600.;
 static constexpr double HeightM=240.;
 static constexpr double SpacingM=3704.;
private:
 UPROPERTY() UInstancedStaticMeshComponent* Beams=nullptr;
 UPROPERTY() UTextRenderComponent* Label=nullptr;
 UPROPERTY() ACameraActor* ReviewCamera=nullptr;
 TArray<FGate> Gates;
 int32 Destination=0; double TargetNM=0,NextNM=0,BearingTrue=0; FString LastLabel;
 bool Enabled=true;int32 Shown=-1,ReviewShot=0;float Age=1;double Started=0;
 void Show(int32 Index);
};
