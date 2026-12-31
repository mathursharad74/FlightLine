#include "FlightlineAircraftAudio.h"
#include "FlightlinePawn.h"
#include "Components/AudioComponent.h"
#include "Engine/World.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#if WITH_DEV_AUTOMATION_TESTS
#include "Misc/AutomationTest.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "HAL/FileManager.h"
#include "Serialization/BufferArchive.h"
#endif

void FFlightlineAudioSynth::Render(int16* Output, int32 Frames, float TargetRPM, float TargetMPH, bool bAudible)
{
 TargetRPM=FMath::IsFinite(TargetRPM)?FMath::Clamp(TargetRPM,0.f,10000.f):0.f;
 TargetMPH=FMath::IsFinite(TargetMPH)?FMath::Clamp(TargetMPH,0.f,1600.f):0.f;
 constexpr double TwoPi=6.28318530717958647692;
 // Sample-rate smoothing prevents 20 Hz solver steps from clicking; pause fades in 25 ms.
 const float RPMBlend=1.f-FMath::Exp(-1.f/(SampleRate*.10f));
 const float SpeedBlend=1.f-FMath::Exp(-1.f/(SampleRate*.20f));
 const float GainBlend=1.f-FMath::Exp(-1.f/(SampleRate*.025f));
 for(int32 I=0;I<Frames;++I)
 {
  RPM+=(TargetRPM-RPM)*RPMBlend;
  Speed+=(TargetMPH-Speed)*SpeedBlend;
  Gain+=((bAudible?1.f:0.f)-Gain)*GainBlend;
  const double Spool=RPM/10000.;
  const double Running=FMath::Clamp(Spool/.25,0.,1.);
  const double Power=FMath::Clamp((Spool-.55)/.45,0.,1.);
  const double Air=FMath::Clamp(Speed/700.f,0.f,2.f);
  // Compressor rumble and whine stay below Nyquist at every valid spool.
  ShaftPhase+=TwoPi*(35.+95.*Spool)/SampleRate;
  TurbinePhase+=TwoPi*(450.+2200.*Spool)/SampleRate;
  if(ShaftPhase>=TwoPi) ShaftPhase-=TwoPi;
  if(TurbinePhase>=TwoPi) TurbinePhase-=TwoPi;
  NoiseState=1664525u*NoiseState+1013904223u;
  const double Noise=double(NoiseState>>8)*(2./16777215.)-1.;
  FilteredWind+=.18*(Noise-FilteredWind);
  FilteredMechanical+=.055*(Noise-FilteredMechanical);
  const double Rumble=.025*FMath::Sin(ShaftPhase)+.013*FMath::Sin(2.*ShaftPhase);
  const double Whine=(.018+.025*Power)*(FMath::Sin(TurbinePhase)+.25*FMath::Sin(2.*TurbinePhase));
  // Broadband exhaust grows at military power; no cylinder/propeller pulses.
  const double Roar=FilteredMechanical*(.20+.65*Power*Power)
      +(Noise-FilteredWind)*(.012+.045*Power);
  const double Engine=Running*(Rumble+Whine+Roar);
  const double Wind=FilteredWind*.065*Air*Air;
  // Analytic layer sum remains below full scale under declared limits; final guard for future layers.
  // Original game-effect transient, filtered to suggest a short cabin thump.
  const double Gun=bAudible?GunEnvelope*(FilteredMechanical*.38+Noise*.095):0.;
  GunEnvelope*=.9990;
  const double Sample=FMath::Clamp((Engine+Wind+Gun)*Gain,-.85,.85);
  Output[I]=int16(FMath::RoundToInt(Sample*32767.));
 }
}

UFlightlineAircraftSoundWave::UFlightlineAircraftSoundWave(const FObjectInitializer& Initializer)
 :Super(Initializer)
{
 SetSampleRate(FFlightlineAudioSynth::SampleRate);
 NumChannels=1;
 SampleByteSize=sizeof(int16);
 Duration=INDEFINITELY_LOOPING_DURATION;
 bLooping=true;
 SoundGroup=SOUNDGROUP_Default;
}

void UFlightlineAircraftSoundWave::SetTelemetry(float RPM, float MPH, bool bAudible)
{
 TargetRPM.store(RPM,std::memory_order_relaxed);
 TargetSpeed.store(MPH,std::memory_order_relaxed);
 Audible.store(bAudible,std::memory_order_relaxed);
}

int32 UFlightlineAircraftSoundWave::OnGeneratePCMAudio(TArray<uint8>& OutAudio,int32 NumSamples)
{
 OutAudio.SetNumUninitialized(NumSamples*sizeof(int16));
 if(GunPending.exchange(false,std::memory_order_relaxed))Synth.GunPulse();
 Synth.Render(reinterpret_cast<int16*>(OutAudio.GetData()),NumSamples,
     TargetRPM.load(std::memory_order_relaxed),TargetSpeed.load(std::memory_order_relaxed),
     Audible.load(std::memory_order_relaxed));
 return NumSamples;
}

UFlightlineAircraftAudio::UFlightlineAircraftAudio()
{
 PrimaryComponentTick.bCanEverTick=true;
 PrimaryComponentTick.TickGroup=TG_PostPhysics;
}

void UFlightlineAircraftAudio::BeginPlay()
{
 Super::BeginPlay();
 bMuted=FParse::Param(FCommandLine::Get(),TEXT("FlightlineMute"));
 // Headless automation has no device. Avoid allocating a source there.
 if(!GetWorld()||!GetWorld()->AllowAudioPlayback()||bMuted) return;
 Wave=NewObject<UFlightlineAircraftSoundWave>(this);
 Speaker=NewObject<UAudioComponent>(GetOwner(),TEXT("AircraftCabinSound"));
 Speaker->bAutoActivate=false;
 Speaker->bAutoDestroy=false;
 Speaker->bAllowSpatialization=false; // Cabin mix follows the pilot; no distance-volume surprises.
 Speaker->SetVolumeMultiplier(.65f);
 Speaker->SetSound(Wave);
 Speaker->RegisterComponent();
 Speaker->Play();
}

void UFlightlineAircraftAudio::TickComponent(float DeltaTime,ELevelTick TickType,FActorComponentTickFunction* Tick)
{
 Super::TickComponent(DeltaTime,TickType,Tick);
 if(Wave)
 {
  const AFlightlinePawn* Pilot=Cast<AFlightlinePawn>(GetOwner());
  Wave->SetTelemetry(Pilot?Pilot->EngineRPM:0, Pilot?Pilot->AirspeedMPH:0,
      Pilot&&!Pilot->bPaused&&!bMuted);
 }
}

void UFlightlineAircraftAudio::EndPlay(const EEndPlayReason::Type Reason)
{
 if(Wave) Wave->SetTelemetry(0,0,false);
 if(Speaker){Speaker->Stop();Speaker->DestroyComponent();Speaker=nullptr;}
 Wave=nullptr;
 Super::EndPlay(Reason);
}

#if WITH_DEV_AUTOMATION_TESTS
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FFlightlineAudioTelemetry,"Flightline.Audio.ProceduralTelemetry",
 EAutomationTestFlags::EditorContext|EAutomationTestFlags::EngineFilter)
bool FFlightlineAudioTelemetry::RunTest(const FString& Parameters)
{
 TArray<int16> PCM; PCM.SetNumZeroed(FFlightlineAudioSynth::SampleRate);
 FFlightlineAudioSynth Synth;
 TArray<int16> Demonstration;
 auto Energy=[&](){double E=0;for(int16 V:PCM) E+=double(V)*V;return FMath::Sqrt(E/PCM.Num());};
 Synth.Render(PCM.GetData(),PCM.Num(),0,0,true);
 TestEqual(TEXT("Stationary engine-off cabin is silent"),Energy(),0.);
 Synth.Render(PCM.GetData(),PCM.Num(),6000,0,true);
 const double Idle=Energy();
 Demonstration.Append(PCM);
 TestTrue(TEXT("Idle engine is audible"),Idle>300.);
 Synth.Render(PCM.GetData(),PCM.Num(),10000,700,true);
 Demonstration.Append(PCM);
 TestTrue(TEXT("High turbine spool and airflow increase sound energy"),Energy()>Idle);
 TestTrue(TEXT("Turbine spool smoothly reaches target"),FMath::Abs(Synth.RPM-10000)<1.f);
 int32 Peak=0;for(int16 V:PCM) Peak=FMath::Max(Peak,FMath::Abs(int32(V)));
 TestTrue(TEXT("Output has clipping headroom"),Peak<28000);
 Synth.Render(PCM.GetData(),PCM.Num(),10000,700,false);
 Demonstration.Append(PCM);
 Synth.Render(PCM.GetData(),PCM.Num(),10000,700,false);
 TestEqual(TEXT("Pause fades to digital silence"),Energy(),0.);
 Synth.Render(PCM.GetData(),PCM.Num(),NAN,NAN,true);
 TestTrue(TEXT("Invalid telemetry sanitized"),FMath::IsFinite(Synth.RPM)&&FMath::IsFinite(Synth.Speed));
 FFlightlineAudioSynth Extreme;
 Extreme.Render(PCM.GetData(),PCM.Num(),1.e30f,1.e30f,true);
 TestTrue(TEXT("Extreme turbine telemetry bounded"),Extreme.RPM<=10000.f&&Extreme.Speed<=1600.f);
 int32 ExtremePeak=0;for(int16 V:PCM) ExtremePeak=FMath::Max(ExtremePeak,FMath::Abs(int32(V)));
 TestTrue(TEXT("Extreme telemetry preserves output headroom"),ExtremePeak<28000);
 // Buffer boundaries must not restart oscillator/noise state and introduce clicks.
 FFlightlineAudioSynth Whole,Split;
 TArray<int16> WholePCM,SplitPCM; WholePCM.SetNumUninitialized(4096);SplitPCM.SetNumUninitialized(4096);
 Whole.Render(WholePCM.GetData(),4096,8500,500,true);
 Split.Render(SplitPCM.GetData(),1024,8500,500,true);
 Split.Render(SplitPCM.GetData()+1024,3072,8500,500,true);
 TestTrue(TEXT("Continuous synthesis independent of callback buffer size"),
     FMemory::Memcmp(WholePCM.GetData(),SplitPCM.GetData(),4096*sizeof(int16))==0);
 // Actual renderer output, for listening review: one second idle, power-up, pause fade.
 FBufferArchive WAV;
 auto Tag=[&](const ANSICHAR* Value){WAV.Serialize(const_cast<ANSICHAR*>(Value),4);};
 uint32 Size=36+Demonstration.Num()*sizeof(int16), FormatSize=16, Rate=48000, ByteRate=96000;
 uint16 Format=1,Channels=1,Alignment=2,Bits=16;
 uint32 DataSize=Demonstration.Num()*sizeof(int16);
 Tag("RIFF");WAV<<Size;Tag("WAVE");Tag("fmt ");WAV<<FormatSize;
 WAV<<Format<<Channels<<Rate<<ByteRate<<Alignment<<Bits;Tag("data");WAV<<DataSize;
 WAV.Serialize(Demonstration.GetData(),DataSize);
 const FString Destination=FPaths::Combine(FPaths::ProjectSavedDir(),TEXT("Validation/aircraft-audio-synthesis-review.wav"));
 IFileManager::Get().MakeDirectory(*FPaths::GetPath(Destination),true);
 TestTrue(TEXT("Listening sample exported"),FFileHelper::SaveArrayToFile(WAV,*Destination));
 AddInfo(FString::Printf(TEXT("Original synthesis: idle RMS %.1f PCM; peak %d PCM. Review: %s"),Idle,Peak,*Destination));
 return true;
}
#endif
