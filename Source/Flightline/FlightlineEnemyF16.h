#pragma once
#include "CoreMinimal.h"

class AActor;
class USceneComponent;

namespace FlightlineEnemyF16 {
// Original visual airframe, in centimetres: +X nose, +Y starboard, +Z up.
void Build(AActor* Opponent,USceneComponent* Root);
// Clean airframe surfaces visible through the ownship canopy, no duplicate cabin.
void BuildPilotExterior(AActor* Pilot,USceneComponent* Root,TArray<USceneComponent*>* Controls=nullptr);
void AnimatePilotControls(const TArray<USceneComponent*>& Controls,float LeftAileronDeg,float RightAileronDeg,float ElevatorDeg);
}
