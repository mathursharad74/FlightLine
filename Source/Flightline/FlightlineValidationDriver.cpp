#include "FlightlineValidationDriver.h"
#include "FlightlineAirports.h"
#include "FlightlinePawn.h"
#include "FlightlineCockpit.h"
#include "FlightlineEnemyF16.h"
#include "FlightlineRoadTraffic.h"
#include "FlightlineRoadSurface.h"
#include "FlightlineCityScenery.h"
#include "FlightlineVegetation.h"
#include "FlightlineTerrainScenery.h"
#include "Camera/CameraComponent.h"
#include "Camera/PlayerCameraManager.h"
#include "GameFramework/PlayerController.h"
#include "Components/SceneComponent.h"
#include "Engine/Engine.h"
#include "GameFramework/GameUserSettings.h"
#include "Engine/GameViewportClient.h"
#include "Engine/DirectionalLight.h"
#include "EngineUtils.h"
#include "HAL/IConsoleManager.h"
#include "UnrealClient.h"
#include "ImageUtils.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "Misc/FileHelper.h"
#include "Misc/Crc.h"
#include "HAL/FileManager.h"
#include "HAL/PlatformTime.h"
#include "HAL/PlatformMisc.h"
#include "Dom/JsonObject.h"
#include "Serialization/JsonSerializer.h"
#include "DynamicRHI.h"
#include "RHIGlobals.h"
#include "RenderTimer.h"

namespace {
struct FCabinView { const TCHAR* Name; FRotator Rotation; FVector Lean; float FOV=105; float SunYaw=-999; float SunElevation=0; };
struct FControlView{const TCHAR* Name;FRotator Look;float E,A,Left,Right,Elevator,FOV;};
const FControlView ControlViews[]={
 {TEXT("left-neutral"),FRotator(-20,-135,0),0,0,0,0,0,90},
 {TEXT("left-right-roll"),FRotator(-20,-135,0),0,1,21.5,-21.5,0,90},
 {TEXT("right-right-roll"),FRotator(-20,135,0),0,1,21.5,-21.5,0,90},
 {TEXT("left-left-roll"),FRotator(-20,-135,0),0,-1,-21.5,21.5,0,90},
 {TEXT("right-left-roll"),FRotator(-20,135,0),0,-1,-21.5,21.5,0,90},
 {TEXT("stick-neutral"),FRotator(-28,83,0),0,0,0,0,0,65},
 {TEXT("stick-aft-right"),FRotator(-28,83,0),1,1,21.5,-21.5,-25,65},
 {TEXT("stick-forward-left"),FRotator(-28,83,0),-1,-1,-21.5,21.5,25,65}
};
const FCabinView CabinViews[]={
 {TEXT("forward-wide"),FRotator(-10,0,0),FVector::ZeroVector},
 {TEXT("left"),FRotator(-10,-90,0),FVector::ZeroVector},
 {TEXT("right"),FRotator(-10,90,0),FVector::ZeroVector},
 {TEXT("rear"),FRotator(-10,165,0),FVector::ZeroVector},
 {TEXT("floor"),FRotator(-75,0,0),FVector::ZeroVector},
 {TEXT("roof"),FRotator(65,0,0),FVector::ZeroVector},
 {TEXT("lean-left"),FRotator(-10,-90,0),FVector(-18,-22,12)},
 {TEXT("lean-right"),FRotator(-10,90,0),FVector(18,22,12)},
 {TEXT("lean-forward-floor"),FRotator(-70,0,0),FVector(18,0,-12)},
 {TEXT("lean-rear-roof"),FRotator(60,165,0),FVector(-18,0,12)},
 {TEXT("panel-close"),FRotator(-18,0,0),FVector::ZeroVector,40},
 {TEXT("panel-oblique"),FRotator(-20,35,0),FVector(18,0,0),60},
 {TEXT("door-left-framed"),FRotator(0,-90,0),FVector(0,22,0),105},
 {TEXT("door-right-framed"),FRotator(0,90,0),FVector::ZeroVector,85},
 {TEXT("left-console"),FRotator(-53,-60,0),FVector(0,-6,0),85},
 {TEXT("right-console"),FRotator(-53,60,0),FVector(0,6,0),85},
 // Matched view: only the solar position changes. Keeping sun overhead or
 // painting the same screen glare in all three captures defeats this check.
 {TEXT("sun-direct"),FRotator(-6,0,0),FVector::ZeroVector,90,8,12},
 {TEXT("sun-edge"),FRotator(-6,0,0),FVector::ZeroVector,90,-36,12},
 {TEXT("sun-away"),FRotator(-6,0,0),FVector::ZeroVector,90,166,12}
};
}

UFlightlineValidationDriver::UFlightlineValidationDriver(){PrimaryComponentTick.bCanEverTick=true;PrimaryComponentTick.TickGroup=TG_PostUpdateWork;}
void UFlightlineValidationDriver::BeginPlay(){
 Super::BeginPlay();Benchmark=FParse::Param(FCommandLine::Get(),TEXT("FlightlineBenchmark"));
 CabinCapture=!Benchmark&&FParse::Param(FCommandLine::Get(),TEXT("FlightlineCabinCapture"));
 ControlCapture=FParse::Param(FCommandLine::Get(),TEXT("FlightlineControlCapture"));
 MotionCapture=!Benchmark&&FParse::Param(FCommandLine::Get(),TEXT("FlightlineMotionCapture"));
 LiveFlight=FParse::Param(FCommandLine::Get(),TEXT("FlightlineLiveFlightBenchmark"));
 RunwayQA=FParse::Param(FCommandLine::Get(),TEXT("FlightlineRunwayVisualQA"));
 WaterQA=FParse::Param(FCommandLine::Get(),TEXT("FlightlineWaterQA"));
 Enabled=WaterQA||LiveFlight||Benchmark||FParse::Param(FCommandLine::Get(),TEXT("FlightlineCapture"));Plane=Cast<AFlightlinePawn>(GetOwner());
 SetComponentTickEnabled(Enabled&&Plane);if(!Enabled||!Plane)return;
 AddTickPrerequisiteActor(Plane);Plane->bPaused=true;
 if(auto* Settings=UGameUserSettings::GetGameUserSettings()){int32 W=1920,H=1080;FParse::Value(FCommandLine::Get(),TEXT("ResX="),W);FParse::Value(FCommandLine::Get(),TEXT("ResY="),H);Settings->SetScreenResolution(FIntPoint(FMath::Clamp(W,640,3840),FMath::Clamp(H,480,2160)));Settings->SetFullscreenMode(EWindowMode::Windowed);Settings->ApplyResolutionSettings(false);}
 Root=FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir()/TEXT("Validation"));IFileManager::Get().MakeDirectory(*Root,true);
 if(GEngine)GEngine->bEnableOnScreenDebugMessages=false;
 CaptureHandle=UGameViewportClient::OnScreenshotCaptured().AddUObject(this,&UFlightlineValidationDriver::OnPixels);
 Started=StageStarted=FPlatformTime::Seconds();if(LiveFlight){FParse::Value(FCommandLine::Get(),TEXT("FlightlineLiveFlightSeconds="),LiveDuration);LiveDuration=FMath::Clamp(LiveDuration,30.,600.);return;}SetFixture();
}
void UFlightlineValidationDriver::SetFixture(){
 if(!Plane)return;Plane->bPaused=true;
 const FVector Positions[]={FVector(-70600,3400,60000),FVector(50000,-250000,35000),FVector(50000,-450000,40000)};
 const int32 Fixture=Benchmark?FMath::Clamp(Stage,0,2):0;
 const FVector Position=Positions[Fixture]+(Benchmark?FVector(1200,600,0)*(FPlatformTime::Seconds()-StageStarted):FVector::ZeroVector);
 const FRotator View=Fixture==0?FRotator(Benchmark?-8:0,19.68,0):(FVector(0,-380000,7000)-Position).Rotation();
 Plane->SetActorLocationAndRotation(Position,View);
 Plane->HeadMount->SetRelativeRotation(!Benchmark&&Stage==1?FRotator(-28,10,0):(!Benchmark&&Stage==2?FRotator(-10,90,0):FRotator(Benchmark?0:-10,0,0)));
 Plane->Camera->SetFieldOfView(Benchmark?68:Stage==1?90:85);
 if(FParse::Param(FCommandLine::Get(),TEXT("FlightlineHUDStability"))){
  Plane->HeadMount->SetRelativeLocation(FVector(-10,-23,75));
  Plane->HeadMount->SetRelativeRotation(FRotator::ZeroRotator);
  Plane->Camera->SetFieldOfView(85);
 }
 if(ControlCapture){const auto& V=ControlViews[FMath::Clamp(Stage,0,int32(UE_ARRAY_COUNT(ControlViews))-1)];Plane->HeadMount->SetRelativeRotation(V.Look);Plane->Camera->SetFieldOfView(V.FOV);FlightlineEnemyF16::AnimatePilotControls(Plane->FlightControlSurfaces,V.Left,V.Right,V.Elevator);if(Plane->Cockpit){Plane->Cockpit->Update(345,5000,0,7500,100,0,0,0,0,20,V.E,V.A);Plane->Cockpit->TickComponent(0,LEVELTICK_All,nullptr);}}
 if(CabinCapture){
  const auto& Cabin=CabinViews[FMath::Clamp(Stage,0,int32(UE_ARRAY_COUNT(CabinViews))-1)];
  Plane->HeadMount->SetRelativeLocation(FVector(-10,-23,75)+Cabin.Lean);
  Plane->HeadMount->SetRelativeRotation(Cabin.Rotation);
  Plane->Camera->SetFieldOfView(Cabin.FOV);
  if(Cabin.SunYaw>-360&&LastPoseStage!=Stage){
   const FVector ToSun=FRotator(Cabin.SunElevation,View.Yaw+Cabin.SunYaw,0).Vector();
   for(TActorIterator<ADirectionalLight> It(GetWorld());It;++It)It->SetActorRotation((-ToSun).Rotation());
  }
 }
 if(MotionCapture){
  const float T=FPlatformTime::Seconds()-Started;
  Plane->SetActorRotation(FRotator(4*FMath::Sin(T*.4f),19.68,8*FMath::Sin(T*.3f)));
  Plane->HeadMount->SetRelativeLocation(FVector(-10,-23,75)+FVector(12*FMath::Sin(T*.35f),15*FMath::Sin(T*.25f),8*FMath::Sin(T*.45f)));
  Plane->HeadMount->SetRelativeRotation(FRotator(-10+55*FMath::Sin(T*.4f),140*FMath::Sin(T*.3f),0));
  Plane->Camera->SetFieldOfView(75+30*FMath::Sin(T*.2f));
 }
 if(!MotionCapture&&LastPoseStage!=Stage){if(auto* PC=Cast<APlayerController>(Plane->GetController())){if(PC->PlayerCameraManager)PC->PlayerCameraManager->SetGameCameraCutThisFrame();}LastPoseStage=Stage;}
}
void UFlightlineValidationDriver::TickComponent(float Dt,ELevelTick Type,FActorComponentTickFunction* Function){
 Super::TickComponent(Dt,Type,Function);if(!Enabled||!Plane||Finished)return;if(WaterQA){TickWaterQA();return;}if(LiveFlight){if(RunwayQA)TickRunwayQA();else TickLiveFlight();return;}SetFixture();
 const double Elapsed=FPlatformTime::Seconds()-StageStarted;
 if(Benchmark){
  if(Elapsed>=5&&Elapsed<10){FrameMS.Add(Dt*1000.);const uint32 Cycles=RHIGetGPUFrameCycles();if(Cycles>0)GPUMS.Add(FPlatformTime::ToMilliseconds(Cycles));}
  if(Elapsed>=10&&PendingName.IsEmpty()){FinishStage();const TCHAR* Names[]={TEXT("Logan"),TEXT("Harbor"),TEXT("Downtown")};PendingName=FString::Printf(TEXT("route-%s.png"),Names[FMath::Clamp(Stage,0,2)]);FScreenshotRequest::RequestScreenshot(Root/PendingName,false,false);}
 }else if(ControlCapture){
  if(Elapsed>=(Stage==0?8.:3.)&&PendingName.IsEmpty()){PendingName=FString::Printf(TEXT("controls-%s.png"),ControlViews[FMath::Clamp(Stage,0,int32(UE_ARRAY_COUNT(ControlViews))-1)].Name);FScreenshotRequest::RequestScreenshot(Root/PendingName,false,false);}
 }else if(MotionCapture){
  if(Elapsed>=5&&PendingName.IsEmpty()){PendingName=FString::Printf(TEXT("motion-%d.png"),Stage);FScreenshotRequest::RequestScreenshot(Root/PendingName,false,false);}
 }else if(CabinCapture){
  if(Stage<int32(UE_ARRAY_COUNT(CabinViews))&&Elapsed>=(Stage==0?5.:3.)&&PendingName.IsEmpty()){
   PendingName=FString::Printf(TEXT("cabin-%s.png"),CabinViews[Stage].Name);
   FScreenshotRequest::RequestScreenshot(Root/PendingName,false,false);
  }
 }else{
  if(Stage<3){if(Elapsed>=5&&PendingName.IsEmpty()){PendingName=FString::Printf(TEXT("cockpit-%s.png"),Stage==0?TEXT("forward"):Stage==1?TEXT("down"):TEXT("right"));FScreenshotRequest::RequestScreenshot(Root/PendingName,false,false);}}
  else if(CaptureIndex<3&&Elapsed>=5+CaptureIndex){PendingName=FString::Printf(TEXT("paused-repeat-%d.png"),CaptureIndex);FScreenshotRequest::RequestScreenshot(Root/PendingName,false,false);++CaptureIndex;}
  else if(CaptureIndex>=3&&Elapsed>=9)Finish();
 }
 if(FPlatformTime::Seconds()-Started>90)Finish();
}
void UFlightlineValidationDriver::TickLiveFlight(){
 const double Now=FPlatformTime::Seconds();
 if(!LiveReset){Plane->ResetAircraft(false);if(!FParse::Param(FCommandLine::Get(),TEXT("FlightlineCityBenchmark")))Plane->PendingReset->SetNumberField(TEXT("heading"),270);Started=LastFrameTime=Now;LivePrevious=Plane->GetActorLocation();LiveReset=true;return;}
 const double Frame=(Now-LastFrameTime)*1000;LastFrameTime=Now;
 if(Plane->bReady&&!Plane->PendingReset.IsValid())Plane->bPaused=false;
 const FVector Position=Plane->GetActorLocation();LiveDistance+=FVector::Dist2D(Position,LivePrevious)/100;LivePrevious=Position;
 const double Elapsed=Now-Started;
 if(auto* City=Plane->FindComponentByClass<UFlightlineCityScenery>()){MaxCityParts=FMath::Max(MaxCityParts,City->RenderedBuildings());MaxExtraParts=FMath::Max(MaxExtraParts,City->ExtraBuildings());MaxDensityLevel=FMath::Max(MaxDensityLevel,City->DensityLevel());}
 if(Elapsed<=10)StartupFrameMS.Add(Frame);
 if(Elapsed>10){CapturePresentation();if(GGameThreadTime)GameMS.Add(FPlatformTime::ToMilliseconds(GGameThreadTime));if(GRenderThreadTime)RenderMS.Add(FPlatformTime::ToMilliseconds(GRenderThreadTime));if(GRHIThreadTime)RHIMS.Add(FPlatformTime::ToMilliseconds(GRHIThreadTime));FrameMS.Add(Frame);const uint32 GPU=RHIGetGPUFrameCycles();if(GPU)GPUMS.Add(FPlatformTime::ToMilliseconds(GPU));if(Frame>=50){auto Event=MakeShared<FJsonObject>();Event->SetNumberField(TEXT("seconds"),Elapsed);Event->SetNumberField(TEXT("frame_ms"),Frame);Event->SetNumberField(TEXT("east_m"),Position.Y/100);Event->SetNumberField(TEXT("north_m"),Position.X/100);HitchEvents.Add(MakeShared<FJsonValueObject>(Event));UE_LOG(LogTemp,Log,TEXT("LIVE_FLIGHT_HITCH t=%.2f frame_ms=%.2f east=%.1f north=%.1f"),Elapsed,Frame,Position.Y/100,Position.X/100);}}
 if(Elapsed>10&&Frame>=20){auto Event=MakeShared<FJsonObject>();Event->SetNumberField(TEXT("seconds"),Elapsed);Event->SetNumberField(TEXT("wall_ms"),Frame);Event->SetNumberField(TEXT("gpu_ms"),RHIGetGPUFrameCycles()?FPlatformTime::ToMilliseconds(RHIGetGPUFrameCycles()):0);Event->SetNumberField(TEXT("game_ms"),FPlatformTime::ToMilliseconds(GGameThreadTime));Event->SetNumberField(TEXT("render_ms"),FPlatformTime::ToMilliseconds(GRenderThreadTime));Event->SetNumberField(TEXT("rhi_ms"),FPlatformTime::ToMilliseconds(GRHIThreadTime));MicroHitchEvents.Add(MakeShared<FJsonValueObject>(Event));}
 if(Elapsed<LiveDuration)return;
 Finished=true;auto Report=MakeShared<FJsonObject>();Report->SetStringField(TEXT("scope"),FParse::Param(FCommandLine::Get(),TEXT("FlightlineCityBenchmark"))?TEXT("Actual unpaused JSBSim flight toward selected city center, normal scenery streaming. First10s excluded; diagnostic foreground bypass. Wall-clock frames include stalls."):TEXT("Actual unpaused JSBSim trimmed westbound flight with game scenery updates. First10s excluded; diagnostic-only foreground bypass. Wall-clock frames include streaming stalls."));Report->SetStringField(TEXT("adapter"),GRHIAdapterName);Report->SetNumberField(TEXT("elapsed_seconds"),Elapsed);Report->SetNumberField(TEXT("distance_m"),LiveDistance);Report->SetBoolField(TEXT("solver_ready"),Plane->bReady);Report->SetNumberField(TEXT("altitude_ft"),Plane->AltitudeFeet);Report->SetArrayField(TEXT("hitches_over_50ms"),HitchEvents);Report->SetArrayField(TEXT("microstutters_over_20ms"),MicroHitchEvents);auto Present=MakeShared<FJsonObject>();Present->SetNumberField(TEXT("samples"),PresentSamples);Present->SetNumberField(TEXT("consecutive_intervals"),PresentIntervals);Present->SetNumberField(TEXT("held_refreshes"),HeldRefreshes);Present->SetNumberField(TEXT("last_hresult"),PresentResult);Present->SetStringField(TEXT("scope"),TEXT("DXGI flip-model statistics sampled without blocking; multi-monitor/driver limitations apply; skipped samples are not assumed perfect"));Report->SetObjectField(TEXT("presentation"),Present);for(const TCHAR* N:{TEXT("r.VSync"),TEXT("t.MaxFPS")})if(auto* V=IConsoleManager::Get().FindConsoleVariable(N))Report->SetNumberField(N,V->GetFloat());
 auto Stats=[&](const TCHAR* Name,TArray<double> Values){Values.Sort();auto Row=MakeShared<FJsonObject>();Row->SetNumberField(TEXT("samples"),Values.Num());if(Values.Num()){Row->SetNumberField(TEXT("median_ms"),Values[Values.Num()/2]);Row->SetNumberField(TEXT("p95_ms"),Values[FMath::Min(Values.Num()-1,int(Values.Num()*.95))]);Row->SetNumberField(TEXT("p99_ms"),Values[FMath::Min(Values.Num()-1,int(Values.Num()*.99))]);Row->SetNumberField(TEXT("max_ms"),Values.Last());int N100=0,N250=0;for(double V:Values){N100+=V>100;N250+=V>250;}Row->SetNumberField(TEXT("over_100ms"),N100);Row->SetNumberField(TEXT("over_250ms"),N250);for(double Limit:{16.6667,20.,25.,33.3333}){int Count=0;for(double V:Values)Count+=V>Limit;Row->SetNumberField(FString::Printf(TEXT("over_%.2fms"),Limit),Count);}}Report->SetObjectField(Name,Row);};Stats(TEXT("startup_wall_frame"),StartupFrameMS);Stats(TEXT("wall_frame"),FrameMS);Stats(TEXT("gpu"),GPUMS);Stats(TEXT("game_thread_work"),GameMS);Stats(TEXT("render_thread_work"),RenderMS);Stats(TEXT("rhi_thread_work"),RHIMS);
 auto Work=MakeShared<FJsonObject>();
 if(auto* City=Plane->FindComponentByClass<UFlightlineCityScenery>()){Work->SetNumberField(TEXT("city_max_commit_ms"),City->MaxCommitMilliseconds());Work->SetNumberField(TEXT("city_max_rendered_building_parts"),MaxCityParts);Work->SetNumberField(TEXT("city_final_rendered_building_parts"),City->RenderedBuildings());Work->SetNumberField(TEXT("density_peak_level"),MaxDensityLevel);Work->SetNumberField(TEXT("density_final_level"),City->DensityLevel());Work->SetNumberField(TEXT("density_max_extra_parts"),MaxExtraParts);Work->SetNumberField(TEXT("density_final_extra_parts"),City->ExtraBuildings());Work->SetNumberField(TEXT("density_retreats"),City->DensityRetreats());Work->SetNumberField(TEXT("density_budget_ms"),City->DensityBudgetMs());}
 if(auto* C=Plane->FindComponentByClass<UFlightlineRoadTraffic>()){Work->SetNumberField(TEXT("traffic_max_tick_ms"),C->GetMaxTickMS());Work->SetNumberField(TEXT("traffic_max_handoff_ms"),C->GetMaxApplyMS());Work->SetNumberField(TEXT("traffic_max_render_ms"),C->GetMaxRenderMS());}
 if(auto* C=Plane->FindComponentByClass<UFlightlineRoadSurface>()){Work->SetNumberField(TEXT("road_max_slice_ms"),C->GetMaxWorkSliceMs());Work->SetNumberField(TEXT("road_max_commit_ms"),C->GetMaxCommitMs());Work->SetNumberField(TEXT("road_refreshes"),C->GetRefreshCount());}
 if(auto* C=Plane->FindComponentByClass<UFlightlineVegetation>()){Work->SetNumberField(TEXT("vegetation_max_slice_ms"),C->GetMaxWorkSliceMs());Work->SetNumberField(TEXT("vegetation_max_commit_ms"),C->GetMaxCommitMs());Work->SetNumberField(TEXT("vegetation_refreshes"),C->GetRefreshCount());}
 if(auto* C=Plane->FindComponentByClass<UFlightlineTerrainScenery>())Work->SetNumberField(TEXT("terrain_max_commit_ms"),C->GetMaxStreamingCommitMilliseconds());
 if(auto* A=Plane->FindComponentByClass<UFlightlineAirports>()){Work->SetNumberField(TEXT("airport_max_tick_ms"),A->MaxWorkMilliseconds());Work->SetNumberField(TEXT("airport_visible_fixture_instances"),A->FixtureCount());Work->SetNumberField(TEXT("airport_nearby_sites"),A->NearbyCount());}
 Report->SetObjectField(TEXT("scenery_game_thread_work"),Work);
 FString Text;FJsonSerializer::Serialize(Report,TJsonWriterFactory<>::Create(&Text));FFileHelper::SaveStringToFile(Text,*(Root/TEXT("unreal-live-flight-performance.json")));FPlatformMisc::RequestExit(false);
}
void UFlightlineValidationDriver::FinishStage(){
 auto J=MakeShared<FJsonObject>();const TCHAR* Names[]={TEXT("Logan"),TEXT("Harbor"),TEXT("Downtown")};J->SetStringField(TEXT("fixture"),Names[FMath::Clamp(Stage,0,2)]);
 auto Stats=[&J](const FString& Name,TArray<double>& Values){Values.Sort();J->SetNumberField(Name+TEXT("_samples"),Values.Num());if(Values.Num()){J->SetNumberField(Name+TEXT("_median_ms"),Values[Values.Num()/2]);J->SetNumberField(Name+TEXT("_p95_ms"),Values[FMath::Min(Values.Num()-1,FMath::FloorToInt(Values.Num()*.95))]);}Values.Reset();};
 Stats(TEXT("frame"),FrameMS);Stats(TEXT("gpu"),GPUMS);Stats(TEXT("game_thread_work"),GameMS);Stats(TEXT("render_thread_work"),RenderMS);Stats(TEXT("rhi_thread_work"),RHIMS);Reports.Add(MakeShared<FJsonValueObject>(J));
}
void UFlightlineValidationDriver::OnPixels(int32 Width,int32 Height,const TArray<FColor>& Pixels){
 if(!Enabled||PendingName.IsEmpty())return;
 TArray64<uint8> PNG;FImageUtils::PNGCompressImageArray(Width,Height,MakeArrayView(Pixels),PNG);const bool Saved=FFileHelper::SaveArrayToFile(PNG,*(Root/PendingName));
 auto J=MakeShared<FJsonObject>();J->SetStringField(TEXT("file"),PendingName);J->SetBoolField(TEXT("saved"),Saved);J->SetNumberField(TEXT("width"),Width);J->SetNumberField(TEXT("height"),Height);J->SetNumberField(TEXT("crc32"),FCrc::MemCrc32(Pixels.GetData(),Pixels.Num()*sizeof(FColor)));
 if(WaterQA){CaptureWaterMetadata(J);Comparisons.Add(MakeShared<FJsonValueObject>(J));PendingName.Reset();return;}
 if(RunwayQA){J->SetNumberField(TEXT("ias_knots"),Plane->AirspeedMPH/1.150779f);J->SetNumberField(TEXT("east_m"),Plane->GetActorLocation().Y/100);J->SetNumberField(TEXT("north_m"),Plane->GetActorLocation().X/100);J->SetNumberField(TEXT("altitude_m"),Plane->GetActorLocation().Z/100);J->SetNumberField(TEXT("pitch_degrees"),Plane->PitchDegrees);J->SetNumberField(TEXT("roll_degrees"),Plane->RollDegrees);J->SetBoolField(TEXT("paused"),Plane->bPaused);J->SetNumberField(TEXT("group"),RunwayQATarget-1);}
 if(RunwayQA){
  FVector C;FRotator R;if(auto* PC=GetWorld()->GetFirstPlayerController())PC->GetPlayerViewPoint(C,R);
  auto Vec=[&](const TCHAR* Name,FVector V){TArray<TSharedPtr<FJsonValue>> Values;for(double X:{V.X,V.Y,V.Z})Values.Add(MakeShared<FJsonValueNumber>(X));J->SetArrayField(Name,Values);};
  Vec(TEXT("camera_cm"),C);const FRotationMatrix Basis(R);Vec(TEXT("camera_forward"),Basis.GetUnitAxis(EAxis::X));Vec(TEXT("camera_right"),Basis.GetUnitAxis(EAxis::Y));Vec(TEXT("camera_up"),Basis.GetUnitAxis(EAxis::Z));J->SetNumberField(TEXT("horizontal_fov"),85);
  float H;if(auto* Terrain=Plane->FindComponentByClass<UFlightlineTerrainScenery>())if(Terrain->TryRenderedHeight(C.Y/100,C.X/100,H))J->SetNumberField(TEXT("runway_ground_cm"),(H+.18)*100);
 }
 if(CabinCapture){
  const auto& Cabin=CabinViews[FMath::Clamp(Stage,0,int32(UE_ARRAY_COUNT(CabinViews))-1)];
  J->SetNumberField(TEXT("horizontal_fov_degrees"),Cabin.FOV);
  J->SetNumberField(TEXT("head_pitch_degrees"),Cabin.Rotation.Pitch);J->SetNumberField(TEXT("head_yaw_degrees"),Cabin.Rotation.Yaw);
  J->SetStringField(TEXT("head_lean_cm"),Cabin.Lean.ToString());
  if(Cabin.SunYaw>-360){J->SetNumberField(TEXT("sun_airframe_yaw_degrees"),Cabin.SunYaw);J->SetNumberField(TEXT("sun_elevation_degrees"),Cabin.SunElevation);}
 }
 if(PendingName.StartsWith(TEXT("paused-repeat"))){
  if(PreviousPixels.Num()==Pixels.Num()&&Pixels.Num()){
   double Sum=0;int32 Changed=0,Max=0;for(int32 I=0;I<Pixels.Num();++I){const auto A=Pixels[I],B=PreviousPixels[I];const int32 R=FMath::Abs(int32(A.R)-B.R),G=FMath::Abs(int32(A.G)-B.G),Blue=FMath::Abs(int32(A.B)-B.B);Sum+=R+G+Blue;Max=FMath::Max(Max,FMath::Max3(R,G,Blue));if(R||G||Blue)++Changed;}
   J->SetNumberField(TEXT("mean_absolute_rgb_byte_delta"),Sum/(Pixels.Num()*3.));J->SetNumberField(TEXT("changed_pixel_fraction"),double(Changed)/Pixels.Num());J->SetNumberField(TEXT("max_rgb_byte_delta"),Max);
  }PreviousPixels=Pixels;
 }Comparisons.Add(MakeShared<FJsonValueObject>(J));const bool Route=PendingName.StartsWith(TEXT("route-"));if(Route||PendingName.StartsWith(TEXT("cockpit-"))||PendingName.StartsWith(TEXT("cabin-"))||PendingName.StartsWith(TEXT("motion-"))||PendingName.StartsWith(TEXT("controls-"))){++Stage;StageStarted=FPlatformTime::Seconds();}PendingName.Reset();if((ControlCapture&&Stage>=int32(UE_ARRAY_COUNT(ControlViews)))||(Route&&Stage>=3)||(MotionCapture&&Stage>=6)||(CabinCapture&&Stage>=int32(UE_ARRAY_COUNT(CabinViews))))Finish();
}
void UFlightlineValidationDriver::Finish(){
 Finished=true;auto J=MakeShared<FJsonObject>();J->SetStringField(TEXT("scope"),Benchmark?TEXT("Three scripted moving camera routes after 5 seconds warmup and 5 seconds measured per route. This is rendered scene performance, not flight physics timing."):TEXT("Actual Unreal stationary cockpit captures. Pixel deltas reported without asserting identical temporal rendering."));
 J->SetStringField(TEXT("adapter"),GRHIAdapterName);J->SetStringField(TEXT("rhi"),GDynamicRHI?GDynamicRHI->GetName():TEXT("Unavailable"));J->SetBoolField(TEXT("vr_requested"),Plane&&Plane->IsVRRequested());J->SetBoolField(TEXT("stereo_active"),GEngine&&GEngine->IsStereoscopic3D());J->SetBoolField(TEXT("tracked_focus_ready"),Plane&&Plane->VR.bReady);if(Plane)J->SetNumberField(TEXT("vr_graphics_tier"),Plane->VRGraphicsTier);J->SetArrayField(TEXT("fixtures"),Reports);J->SetArrayField(TEXT("captures"),Comparisons);J->SetNumberField(TEXT("elapsed_seconds"),FPlatformTime::Seconds()-Started);
 if(ControlCapture)J->SetStringField(TEXT("scope"),TEXT("Eight synthetic actuator/camera poses: rendered ownship wing and cockpit stick inspection. Dynamics/telemetry correctness validated separately; image files alone do not prove artifact absence."));
 if(MotionCapture)J->SetStringField(TEXT("scope"),TEXT("Thirty-second continuous cockpit/head motion and zoom sweep. Six rendered samples; images require visual artifact review, not proof of artifact absence."));
 if(CabinCapture)J->SetStringField(TEXT("scope"),TEXT("Nineteen rendered cabin inspection views including consoles, rear, roof, legal lean extremes, and three matched solar positions. Views settle for three seconds (five at startup). Images require visual gap, clipping and glare review."));
 J->SetStringField(TEXT("gpu_timing_limit"),TEXT("Missing or zero RHI cycles are omitted. Verify adapter and rendering settings in engine log; frame Dt includes game/render/vsync scheduling."));
 FString Text;auto Writer=TJsonWriterFactory<>::Create(&Text);FJsonSerializer::Serialize(J,Writer);FFileHelper::SaveStringToFile(Text,*(Root/(Benchmark?TEXT("unreal-performance.json"):ControlCapture?TEXT("unreal-control-visuals.json"):MotionCapture?TEXT("unreal-motion-review.json"):CabinCapture?TEXT("unreal-cabin-gap-review.json"):TEXT("unreal-capture-stability.json"))));
 FPlatformMisc::RequestExit(false);
}
void UFlightlineValidationDriver::EndPlay(const EEndPlayReason::Type Reason){if(CaptureHandle.IsValid())UGameViewportClient::OnScreenshotCaptured().Remove(CaptureHandle);Super::EndPlay(Reason);}








