#pragma once
#include "CoreMinimal.h"

// Nominal 2048x1024 atlas coordinates, shared by physical bezels and live faces.
namespace FlightlineCockpitLayout {
inline const FVector2D Airspeed(450,330),Attitude(640,330),Altimeter(830,330);
inline const FVector2D Turn(450,530),Heading(640,530),VerticalSpeed(830,530);
inline const FVector2D NavUpper(1020,330),NavLower(1020,530);
inline const FVector2D Fuel(160,430),Flaps(310,430),Trim(160,590),RPM(1020,710);
inline const FVector2D Clock(240,290),Electrical(310,590);
constexpr float MainRadius=62,EngineRadius=46,ClockRadius=40;
constexpr float GaugeScale=4.f/3.f;
constexpr float RadioLeft=1160,RadioRight=1490,RadioTop=260,RadioBottom=650;
}

