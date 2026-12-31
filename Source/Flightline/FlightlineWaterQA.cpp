#include "FlightlineValidationDriver.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "FlightlinePawn.h"
#include "FlightlineWaterAppearance.h"
#include "FlightlineRegionalTerrain.h"
#include "FlightlineGeodesy.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Camera/PlayerCameraManager.h"
#include "GameFramework/PlayerController.h"
#include "Components/DirectionalLightComponent.h"
#include "EngineUtils.h"
#include "Engine/World.h"
#include "HAL/IConsoleManager.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Serialization/JsonSerializer.h"
#include "UnrealClient.h"

namespace {
struct FWaterCase{const TCHAR* Name;double Lat,Lon,Height,TargetLat,TargetLon,TargetHeight;float Wind,SunPitch,SunYaw;bool Animated,Night,VR;};
const FWaterCase DefaultCases[]={
 {TEXT("harbor-calm"),42.325,-70.975,80,42.325,-70.970,0,0,-12,270,false,false,false},
 {TEXT("harbor-windy"),42.325,-70.975,80,42.325,-70.970,0,22,-12,270,true,false,false},
 {TEXT("harbor-sun-away"),42.325,-70.975,80,42.325,-70.970,0,22,-12,90,false,false,false},
 {TEXT("overhead"),42.325,-70.975,180,42.32501,-70.975,0,22,-40,270,false,false,false},
 {TEXT("high-altitude"),42.325,-70.975,1500,42.345,-70.960,0,22,-25,270,true,false,false},
 {TEXT("lake-windy"),44.48,-73.32,100,44.485,-73.31,30,18,-12,245,true,false,false},
 {TEXT("harbor-night"),42.325,-70.975,80,42.325,-70.970,0,12,-12,270,false,true,false},
 {TEXT("harbor-vr-policy"),42.325,-70.975,80,42.325,-70.970,0,22,-12,270,true,false,true}
};
const FWaterCase CoastalCases[]={
 {TEXT("beach-calm"),42.416,-70.9825,100,42.418,-70.985,1,0,-30,270,false,false,false},
 {TEXT("rock-low"),42.6928,-70.6300,45,42.6920,-70.6320,2,0,-30,270,false,false,false},
 {TEXT("rock-overhead"),42.692,-70.633,180,42.69201,-70.633,0,0,-30,270,false,false,false},
 {TEXT("urban-waterfront"),42.360,-71.042,100,42.360,-71.049,5,0,-30,270,false,false,false}
};
bool IsCoastalFrames(){return FParse::Param(FCommandLine::Get(),TEXT("FlightlineCoastalFrames"));}
const FWaterCase* WaterCases(){return IsCoastalFrames()?CoastalCases:DefaultCases;}
int32 WaterCaseCount(){return IsCoastalFrames()?UE_ARRAY_COUNT(CoastalCases):UE_ARRAY_COUNT(DefaultCases);}

}
void UFlightlineValidationDriver::TickWaterQA(){
 auto* Water=Plane->FindComponentByClass<UFlightlineWaterAppearance>();
 if(Stage>=WaterCaseCount()){
  if(Water)Water->SetDiagnosticAnimation(false);
  auto J=MakeShared<FJsonObject>();J->SetBoolField(TEXT("complete"),Comparisons.Num()==WaterCaseCount()*8);J->SetArrayField(TEXT("captures"),Comparisons);if(IsCoastalFrames())J->SetStringField(TEXT("coastal_scope"),TEXT("Actual packaged4coastal poses with8consecutive paused frames each; source-class appearance and temporal stability, not worn-headset acceptance"));J->SetStringField(TEXT("scope"),TEXT("Actual packaged water/coastal cases with8consecutive frames each. VR case applies low-reflection desktop CVars only; no worn-headset or stereo qualification. Environment sky/sun reflection, not dynamic reflected objects."));FString S;FJsonSerializer::Serialize(J,TJsonWriterFactory<>::Create(&S));FFileHelper::SaveStringToFile(S,*(Root/TEXT("water-views.json")));Finished=true;FPlatformMisc::RequestExit(false);return;
 }
 const auto& C=WaterCases()[Stage];const double Now=FPlatformTime::Seconds();Plane->bPaused=true;Plane->WindSpeedKts=C.Wind;Plane->WindFromDegrees=270;Plane->CloudLevel=Plane->RainLevel=Plane->SnowLevel=0;Plane->VisibilityKm=80;
 // The paused solver can still publish its last pose. Hold the diagnostic location
 // every frame, before scenery ticks, so a remote camera never streams Boston.
 FVector2D DiagnosticEye,DiagnosticTarget;if(FlightlineGeo::Project(C.Lat,C.Lon,DiagnosticEye)&&FlightlineGeo::Project(C.TargetLat,C.TargetLon,DiagnosticTarget)){
  const FVector Eye(DiagnosticEye.Y*100,DiagnosticEye.X*100,C.Height*100),Target(DiagnosticTarget.Y*100,DiagnosticTarget.X*100,C.TargetHeight*100);Plane->SetActorLocation(Eye-(Target-Eye).GetSafeNormal()*50000);
 }
 if(Water){Water->SetDiagnosticAnimation(C.Animated);Water->AddTickPrerequisiteComponent(this);}
 if(!WaterInitialized){
  WaterInitialized=true;StageStarted=Now;WaterBurst=0;
  TArray<UActorComponent*> SceneComponents;Plane->GetComponents(SceneComponents);for(auto* Component:SceneComponents)if(Component!=this)Component->AddTickPrerequisiteComponent(this);
  if(!WaterCamera){WaterCamera=GetWorld()->SpawnActor<ACameraActor>();WaterCamera->GetCameraComponent()->SetFieldOfView(75);WaterCamera->GetCameraComponent()->PostProcessSettings.bOverride_MotionBlurAmount=true;WaterCamera->GetCameraComponent()->PostProcessSettings.MotionBlurAmount=0;}
  FVector2D E,T;if(!FlightlineGeo::Project(C.Lat,C.Lon,E)||!FlightlineGeo::Project(C.TargetLat,C.TargetLon,T))return;
  const FVector Eye(E.Y*100,E.X*100,C.Height*100),Target(T.Y*100,T.X*100,C.TargetHeight*100);const FVector Look=(Target-Eye).GetSafeNormal();
  Plane->SetActorLocation(Eye-Look*50000);WaterCamera->SetActorLocation(Eye);WaterCamera->SetActorRotation((Target-Eye).Rotation());
  if(auto* R=Plane->FindComponentByClass<UFlightlineRegionalTerrain>())R->PrimeAt(Plane->GetActorLocation().Y/100,Plane->GetActorLocation().X/100);
  if(auto* PC=GetWorld()->GetFirstPlayerController()){PC->SetViewTarget(WaterCamera);PC->PlayerCameraManager->SetGameCameraCutThisFrame();}
  for(TActorIterator<AActor> It(GetWorld());It;++It){TArray<UDirectionalLightComponent*> Lights;It->GetComponents(Lights);for(auto* L:Lights){L->SetWorldRotation(FRotator(C.SunPitch,C.SunYaw,0));L->SetIntensity(C.Night?.025f:60000.f);}}
  if(C.VR)for(const TCHAR* Name:{TEXT("r.Lumen.Reflections.Allow"),TEXT("r.Lumen.DiffuseIndirect.Allow"),TEXT("r.SSR.Quality"),TEXT("r.RayTracing.Enable")})if(auto* V=IConsoleManager::Get().FindConsoleVariable(Name))V->Set(0,ECVF_SetByCode);
 }
 if(auto* PC=GetWorld()->GetFirstPlayerController())PC->PlayerCameraManager->UpdateCamera(0);
 const double Warm=(Stage==0||Stage==5||Stage==6)?16:7;
 if(Now-StageStarted>=Warm&&PendingName.IsEmpty()&&WaterBurst<8){PendingName=FString::Printf(TEXT("water-%02d-%s-%02d.png"),Stage,C.Name,WaterBurst);FScreenshotRequest::RequestScreenshot(Root/PendingName,false,false);}
}
void UFlightlineValidationDriver::CaptureWaterMetadata(const TSharedPtr<FJsonObject>& J){
 const auto& C=WaterCases()[FMath::Clamp(Stage,0,int32(WaterCaseCount())-1)];J->SetStringField(TEXT("case"),C.Name);J->SetNumberField(TEXT("group"),Stage);J->SetNumberField(TEXT("wind_knots"),C.Wind);J->SetNumberField(TEXT("camera_height_m"),C.Height);J->SetBoolField(TEXT("animated"),C.Animated);J->SetBoolField(TEXT("night"),C.Night);J->SetBoolField(TEXT("vr_policy_only"),C.VR);
 if(auto* W=Plane->FindComponentByClass<UFlightlineWaterAppearance>()){J->SetNumberField(TEXT("water_clock_seconds"),W->ClockSeconds());J->SetBoolField(TEXT("water_collection_ready"),W->IsReady());}
 ++WaterBurst;if(WaterBurst==8){++Stage;WaterInitialized=false;}
}
