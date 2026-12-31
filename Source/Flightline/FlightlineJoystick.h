#pragma once
#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "FlightlineJoystick.generated.h"

struct FFlightlineJoystickSample
{
 bool bConnected=false, bSupported=false;
 float Roll=0, Pitch=0, Yaw=0, Throttle=0;
 float RawX=0, RawY=0, RawZ=0, RawR=0;
 uint32 Buttons=0;
 int32 POV=-1, DeviceId=-1;
 uint32 VendorId=0, ProductId=0, ConnectionId=0;
 double AgeSeconds=DBL_MAX, PollMilliseconds=0;
 FString Name;
};

// Pure mapping helpers also used by hardware-independent automation.
struct FLIGHTLINE_API FFlightlineJoystickMapping
{
 static bool UseAutomationPilot(bool LiveBenchmark,bool Unattended,bool Requested){return LiveBenchmark&&Unattended&&Requested;}
 static float Unit(double Value, double Minimum, double Maximum);
 static float Centered(double Value, double Minimum, double Maximum, double Center, float Deadzone=.07f);
 static float FullThrowCommand(float Value){return FMath::IsFinite(Value)?FMath::Clamp(Value*1.5f,-1.f,1.f):0.f;}
 static void MakeSafe(FFlightlineJoystickSample& Sample);
 static float PrimaryAxis(bool JoystickConnected,bool Active,float Stick,float Keyboard){const float V=JoystickConnected?Stick:Keyboard;return Active&&FMath::IsFinite(V)?FMath::Clamp(V,-1.f,1.f):0.f;}
};

class FFlightlineJoystickWorker;
UCLASS(ClassGroup=(Flightline))
class FLIGHTLINE_API UFlightlineJoystick : public UActorComponent
{
 GENERATED_BODY()
public:
 UFlightlineJoystick();
 virtual ~UFlightlineJoystick() override;
 FFlightlineJoystickSample GetSample() const;
 // Explicit user action only. Never learns centers on startup or reconnect.
 bool CalibrateCenter();
protected:
 virtual void BeginPlay() override;
 virtual void EndPlay(const EEndPlayReason::Type Reason) override;
private:
 TSharedPtr<FFlightlineJoystickWorker> Worker;
};
