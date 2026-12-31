#pragma once
#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "FlightlineWaterAppearance.generated.h"
class UMaterialParameterCollection;
class UDirectionalLightComponent;
UCLASS()
class FLIGHTLINE_API UFlightlineWaterAppearance:public UActorComponent {
 GENERATED_BODY()
public:
 UFlightlineWaterAppearance();
 virtual void BeginPlay()override;
 virtual void TickComponent(float Dt,ELevelTick,FActorComponentTickFunction*)override;
 static FLinearColor WindVector(float Knots,float FromDegrees,float Clouds);
 static double AdvanceClock(double Clock,float Dt,bool Paused);
 void SetDiagnosticAnimation(bool Value){if(AllowDiagnostic)DiagnosticAnimation=Value;}
 double ClockSeconds()const{return Clock;}
 bool IsReady()const{return Collection!=nullptr;}
private:
 UPROPERTY() UMaterialParameterCollection* Collection=nullptr;
 UPROPERTY() UDirectionalLightComponent* Sun=nullptr;
 double Clock=0;
 bool AllowDiagnostic=false,DiagnosticAnimation=false;
};
