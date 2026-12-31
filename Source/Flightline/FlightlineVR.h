#pragma once
#include "CoreMinimal.h"
#include "Components/StereoLayerComponent.h"
#include "FlightlineVR.generated.h"

// Runtime observations, not simulated headset support. Unit tests exercise this
// safety gate; a physical OpenXR session is still required for VR acceptance.
struct FFlightlineVRState
{
 bool bRequested=false,bActive=false,bReady=false;
 void Observe(bool Stereo,bool Tracked,bool Focused,bool Worn){bActive=bRequested&&Stereo;bReady=bActive&&Tracked&&Focused&&Worn;}
};

UCLASS()
class FLIGHTLINE_API UFlightlineVRLayer : public UStereoLayerComponent
{
 GENERATED_BODY()
public:
 UFlightlineVRLayer(){StereoLayerType=SLT_FaceLocked;bLiveTexture=true;bNoAlphaChannel=false;}
};
