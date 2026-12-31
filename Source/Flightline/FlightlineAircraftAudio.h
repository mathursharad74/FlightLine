#pragma once
#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "Sound/SoundWaveProcedural.h"
#include <atomic>
#include "FlightlineAircraftAudio.generated.h"

// Original fighter cabin synthesis, not a recording or a validated F-16 acoustic model.
// Engine telemetry uses N2 percent * 100 (0..10000), not physical turbine shaft RPM.
// Audio sample state belongs exclusively to the audio render thread.
struct FFlightlineAudioSynth
{
 double ShaftPhase=0, TurbinePhase=0, FilteredWind=0, FilteredMechanical=0;
 double RPM=0;
 float Speed=0, Gain=0;
 double GunEnvelope=0;
 uint32 NoiseState=0x170B145u;
 static constexpr int32 SampleRate=48000;
 void Render(int16* Output, int32 Frames, float TargetRPM, float TargetMPH, bool bAudible);
 void GunPulse(){GunEnvelope=1.;}
};

UCLASS()
class FLIGHTLINE_API UFlightlineAircraftSoundWave : public USoundWaveProcedural
{
 GENERATED_BODY()
public:
 UFlightlineAircraftSoundWave(const FObjectInitializer& Initializer);
 void SetTelemetry(float RPM, float MPH, bool bAudible);
 void QueueGunPulse(){GunPending.store(true,std::memory_order_relaxed);}
 virtual int32 OnGeneratePCMAudio(TArray<uint8>& OutAudio, int32 NumSamples) override;
private:
 std::atomic<float> TargetRPM{0}, TargetSpeed{0};
 std::atomic<bool> Audible{false};
 std::atomic<bool> GunPending{false};
 FFlightlineAudioSynth Synth;
};

// Attach as a default subobject to FlightlinePawn. Samples telemetry automatically;
// continuous generation remains independent of scenery/frame-rate stalls.
UCLASS(ClassGroup=(Flightline), meta=(BlueprintSpawnableComponent))
class FLIGHTLINE_API UFlightlineAircraftAudio : public UActorComponent
{
 GENERATED_BODY()
public:
 UFlightlineAircraftAudio();
 void PlayGunPulse(){if(Wave)Wave->QueueGunPulse();}
 virtual void BeginPlay() override;
 virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* Tick) override;
 virtual void EndPlay(const EEndPlayReason::Type Reason) override;
private:
 UPROPERTY(Transient) UFlightlineAircraftSoundWave* Wave=nullptr;
 UPROPERTY(Transient) class UAudioComponent* Speaker=nullptr;
 bool bMuted=false;
};
