#include "FlightlineValidationDriver.h"
#include "FlightlinePawn.h"
#include "FlightlineRunwayLights.h"
#include "FlightlineCockpit.h"
#include "Components/PrimitiveComponent.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/StaticMesh.h"
#include "Components/StaticMeshComponent.h"
#include "Camera/CameraComponent.h"
#include "Camera/CameraActor.h"
#include "Camera/PlayerCameraManager.h"
#include "GameFramework/PlayerController.h"
#include "EngineUtils.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "HAL/PlatformTime.h"
#include "HAL/PlatformMisc.h"
#include "HAL/IConsoleManager.h"
#include "Dom/JsonObject.h"
#include "Serialization/JsonSerializer.h"
#include "UnrealClient.h"

void UFlightlineValidationDriver::TickRunwayQA(){
 const double Now=FPlatformTime::Seconds();
 if(!LiveReset){Plane->ResetAircraft(true);Started=Now;LivePrevious=Plane->GetActorLocation();LiveReset=true;return;}
 const double Age=Now-Started;
 const bool LiveDisplay=FParse::Param(FCommandLine::Get(),TEXT("FlightlineRunwayLiveDisplay"));
 if(LiveDisplay&&LastFrameTime>0&&Age>=10)FrameMS.Add((Now-LastFrameTime)*1000);LastFrameTime=Now;
 const float Knots=Plane->AirspeedMPH/1.150779f;RunwayQAMaxKnots=FMath::Max(RunwayQAMaxKnots,Knots);
 const FVector Position=Plane->GetActorLocation();LiveDistance+=FVector::Dist2D(Position,LivePrevious)/100;LivePrevious=Position;
 Plane->bPaused=Age<8||!Plane->bReady||Plane->PendingReset.IsValid();
 Plane->Throttle=FMath::Clamp(float((Age-8)/6),0.f,1.f);Plane->Gear=1;Plane->SpeedBrake=0;
 Plane->TargetHeadYaw=0;Plane->TargetHeadPitch=-10;Plane->Camera->SetFieldOfView(85);
 if(Age>4){
  if(FParse::Param(FCommandLine::Get(),TEXT("FlightlineFreezeHUD"))&&Plane->Cockpit)Plane->Cockpit->SetHUDUpdatesEnabled(false);
  TArray<UPrimitiveComponent*> Parts;Plane->GetComponents(Parts);
  for(auto* Part:Parts){const FString Name=Part->GetName();
   if(Name.StartsWith(TEXT("F16Ownship"))||Name.StartsWith(TEXT("Ownship"))){if(FParse::Param(FCommandLine::Get(),TEXT("FlightlineNoOwnShadow")))Part->SetCastShadow(false);if(FParse::Param(FCommandLine::Get(),TEXT("FlightlineNoOwnRT")))Part->SetVisibleInRayTracing(false);}
   if(Name==TEXT("FighterHUDCombinerGlass" )&&FParse::Param(FCommandLine::Get(),TEXT("FlightlineNoHUDGlass")))Part->SetVisibility(false);
  }
 }
 if(FParse::Param(FCommandLine::Get(),TEXT("FlightlineRunwaySurfaceCamera"))){
  if(!RunwayQACamera){RunwayQACamera=GetWorld()->SpawnActor<ACameraActor>();RunwayQACamera->GetCameraComponent()->SetFieldOfView(85);if(auto* PC=GetWorld()->GetFirstPlayerController())PC->SetViewTarget(RunwayQACamera);}
  const FTransform T=Plane->GetActorTransform();RunwayQACamera->SetActorLocationAndRotation(T.TransformPosition(FVector(1500,0,180)),(T.GetRotation()*FRotator(-12,0,0).Quaternion()).Rotator());
  // This diagnostic actor moves after the pawn. Refresh the cached view now,
  // otherwise screenshot readbacks can leave it behind the moving aircraft.
  if(auto* PC=GetWorld()->GetFirstPlayerController())if(PC->PlayerCameraManager)PC->PlayerCameraManager->UpdateCamera(0);
 }
 auto* Lights=Plane->FindComponentByClass<UFlightlineRunwayLights>();
 if(Age>4&&Lights&&Lights->SurfaceCount()==6){
  const bool HideLegacy=FParse::Param(FCommandLine::Get(),TEXT("FlightlineRunwayHideLegacy"));
  if(HideLegacy)for(TActorIterator<AStaticMeshActor> It(GetWorld());It;++It)if(UStaticMesh* M=It->GetStaticMeshComponent()->GetStaticMesh())if(M->GetName().StartsWith(TEXT("Runway_")))It->SetActorHiddenInGame(true);
  if(FParse::Param(FCommandLine::Get(),TEXT("FlightlineRunwayHideProcedural")))Lights->SetSurfaceVisibility(false);
  if(FParse::Param(FCommandLine::Get(),TEXT("FlightlineRunwayNoRT")))Lights->SetSurfaceRayTracing(false);
  RunwayQALayersSet=true;
 }
 const float Targets[]={0,20,40,80,120,150};
 if(!LiveDisplay&&Age>=6&&Plane->bReady&&RunwayQALayersSet&&RunwayQATarget<UE_ARRAY_COUNT(Targets)&&RunwayQABurst==0&&PendingName.IsEmpty()&&Knots>=Targets[RunwayQATarget]){RunwayQABurst=8;++RunwayQATarget;}
 if(RunwayQABurst>0&&PendingName.IsEmpty()){
  PendingName=FString::Printf(TEXT("runway-motion-%03d.png"),Comparisons.Num());FScreenshotRequest::RequestScreenshot(Root/PendingName,false,false);--RunwayQABurst;
 }
 if((LiveDisplay&&Age>=30)||(RunwayQATarget==UE_ARRAY_COUNT(Targets)&&RunwayQABurst==0&&PendingName.IsEmpty())||Age>=90){
  Finished=true;auto J=MakeShared<FJsonObject>();J->SetStringField(TEXT("scope"),TEXT("Actual JSBSim ground acceleration with consecutive rendered bursts at speed thresholds. Capture overhead is not a gameplay frame-time benchmark. Images require temporal inspection."));
  J->SetBoolField(TEXT("passed_capture_integrity"),Comparisons.Num()==48&&RunwayQAMaxKnots>=150&&Plane->bReady);J->SetNumberField(TEXT("max_ias_knots"),RunwayQAMaxKnots);J->SetNumberField(TEXT("distance_m"),LiveDistance);J->SetNumberField(TEXT("elapsed_seconds"),Age);J->SetArrayField(TEXT("captures"),Comparisons);
  J->SetBoolField(TEXT("live_display_replay"),LiveDisplay);J->SetBoolField(TEXT("passed_display_replay"),LiveDisplay&&RunwayQAMaxKnots>=150&&Plane->bReady);if(LiveDisplay)J->SetStringField(TEXT("scope"),TEXT("Visible30second ground roll without screenshot readback overhead. Physical display tearing requires operator observation; a successful replay does not certify visual stability."));
  for(const TCHAR* Name:{TEXT("r.VSync"),TEXT("r.AntiAliasingMethod")})if(auto* V=IConsoleManager::Get().FindConsoleVariable(Name))J->SetNumberField(Name,V->GetInt());
  if(FrameMS.Num()){FrameMS.Sort();J->SetNumberField(TEXT("display_frame_median_ms"),FrameMS[FrameMS.Num()/2]);J->SetNumberField(TEXT("display_frame_p95_ms"),FrameMS[FMath::FloorToInt((FrameMS.Num()-1)*.95)]);}
  int32 Legacy=0,Visible=0;for(TActorIterator<AStaticMeshActor> It(GetWorld());It;++It)if(UStaticMesh* M=It->GetStaticMeshComponent()->GetStaticMesh())if(M->GetName().StartsWith(TEXT("Runway_"))){++Legacy;Visible+=!It->IsHidden();}
  J->SetNumberField(TEXT("legacy_runways"),Legacy);J->SetNumberField(TEXT("visible_legacy_runways"),Visible);J->SetNumberField(TEXT("procedural_runways"),Lights?Lights->SurfaceCount():0);J->SetBoolField(TEXT("hide_legacy"),FParse::Param(FCommandLine::Get(),TEXT("FlightlineRunwayHideLegacy")));J->SetBoolField(TEXT("hide_procedural"),FParse::Param(FCommandLine::Get(),TEXT("FlightlineRunwayHideProcedural")));
  FString Text;FJsonSerializer::Serialize(J,TJsonWriterFactory<>::Create(&Text));FFileHelper::SaveStringToFile(Text,*(Root/TEXT("runway-motion.json")));FPlatformMisc::RequestExit(false);
 }
}
