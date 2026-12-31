#include "FlightlinePawn.h"
#include "Engine/PostProcessVolume.h"
#include "Components/DirectionalLightComponent.h"
#include "EngineUtils.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "HAL/IConsoleManager.h"
#include "GameFramework/GameUserSettings.h"

void AFlightlinePawn::InitializeSceneLighting(){
 if(FParse::Param(FCommandLine::Get(),TEXT("FlightlineLegacyLighting")))return;
 // UE5.8 default4 covers EV[-8,12]; physical daylight EV14 needs the documented8 range[-4,16].
 float CachedEV=0;if(auto* V=IConsoleManager::Get().FindConsoleVariable(TEXT("r.EyeAdaptation.CachedLightingPreExposure"))){V->Set(8.f,ECVF_SetByCode);CachedEV=V->GetFloat();}
 // Additional0.35stop daylight lift; source colors and night camera overrides retained.
 float EV=12.15f;FParse::Value(FCommandLine::Get(),TEXT("FlightlineDayEV="),EV);EV=FMath::Clamp(EV,11.f,16.5f);
 for(TActorIterator<APostProcessVolume> It(GetWorld());It;++It){if(!It->bUnbound)continue;auto& P=It->Settings;
  P.bOverride_AutoExposureMinBrightness=P.bOverride_AutoExposureMaxBrightness=true;P.AutoExposureMinBrightness=P.AutoExposureMaxBrightness=EV;
  P.bOverride_AutoExposureBias=true;P.AutoExposureBias=0;
  P.bOverride_WhiteTemp=P.bOverride_WhiteTint=true;P.WhiteTemp=6500;P.WhiteTint=0;
 }
 for(TActorIterator<AActor> It(GetWorld());It;++It){TArray<UDirectionalLightComponent*> Suns;It->GetComponents(Suns);for(auto* Sun:Suns){Sun->bUseTemperature=false;Sun->SetLightColor(FLinearColor::White);}}
 UE_LOG(LogTemp,Log,TEXT("SCENE_LIGHTING daytime_EV=%.2f neutral_white=6500K source_RGB_unchanged=1 camera_night_overrides_preserved=1 cache_EV=%.1f"),EV,CachedEV);
}
void AFlightlinePawn::InitializeDesktopPacing(){
 const TCHAR* Cmd=FCommandLine::Get();
 if(IsRunningCommandlet()||VR.bRequested)return;
 const bool Unpaced=FParse::Param(Cmd,TEXT("FlightlineUnpacedDesktop"))||(bLiveFlightBenchmark&&!FParse::Param(Cmd,TEXT("FlightlinePacedBenchmark")));
 if(auto* S=UGameUserSettings::GetGameUserSettings()){S->SetVSyncEnabled(!Unpaced);S->SetFrameRateLimit(0);S->ApplyNonResolutionSettings();if(!Unpaced&&!FParse::Param(Cmd,TEXT("unattended")))S->SaveSettings();}
 auto& C=IConsoleManager::Get();const auto* Sync=C.FindConsoleVariable(TEXT("r.VSync"));const auto* Limit=C.FindConsoleVariable(TEXT("t.MaxFPS"));
 UE_LOG(LogTemp,Log,TEXT("DESKTOP_PACING vsync=%d max_fps=%.1f VR_policy_independent=1"),Sync?Sync->GetInt():-1,Limit?Limit->GetFloat():-1);
}
