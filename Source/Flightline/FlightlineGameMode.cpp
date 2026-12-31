#include "FlightlineGameMode.h"
#include "FlightlinePawn.h"
#include "FlightlineDogfight.h"
AFlightlineGameMode::AFlightlineGameMode(){DefaultPawnClass=AFlightlinePawn::StaticClass();HUDClass=AFlightlineDuelHUD::StaticClass();}
void AFlightlineGameMode::BeginPlay(){Super::BeginPlay();}
