#pragma once
#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "FlightlineLandmarks.generated.h"
class UTextRenderComponent;
UCLASS()
class FLIGHTLINE_API UFlightlineLandmarks : public UActorComponent {
 GENERATED_BODY()
public:
 UFlightlineLandmarks();
 void Toggle();
 virtual void BeginPlay() override;
 virtual void TickComponent(float Dt,ELevelTick Type,FActorComponentTickFunction* F) override;
 static bool ValidCoordinate(double Lat,double Lon,double Height);
private:
 struct FPlace {FString Name;FVector Base;bool Stadium=false;};
 TArray<FPlace> Places;
 UPROPERTY() TArray<UTextRenderComponent*> Labels;
 bool Enabled=true;
 float Age=1;
};
