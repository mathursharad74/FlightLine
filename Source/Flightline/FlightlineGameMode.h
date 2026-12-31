#pragma once
#include "CoreMinimal.h"
#include "GameFramework/GameModeBase.h"
#include "FlightlineGameMode.generated.h"
UCLASS()
class FLIGHTLINE_API AFlightlineGameMode : public AGameModeBase {
 GENERATED_BODY()
public:
 AFlightlineGameMode();
 virtual void BeginPlay() override;
};
