#include "FlightlineVR.h"
#include "FlightlineCloudScenery.h"
#include "FlightlinePawn.h"
#include "FlightlineDogfight.h"
#include "FlightlineCityScenery.h"
#include "HeadMountedDisplayFunctionLibrary.h"
#include "IXRTrackingSystem.h"
#include "IHeadMountedDisplay.h"
#include "DynamicRHI.h"
#include "RHIGlobals.h"
#include "RenderTimer.h"
#include "Camera/CameraComponent.h"
#include "Components/LineBatchComponent.h"
#include "Engine/Canvas.h"
#include "Engine/CanvasRenderTarget2D.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "GameFramework/WorldSettings.h"
#include "HAL/IConsoleManager.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "Misc/ConfigCacheIni.h"
#include "Misc/App.h"
#include "CanvasItem.h"
#include "TimerManager.h"
#include "Misc/Paths.h"
#include "Misc/FileHelper.h"
#include "HAL/FileManager.h"
#include "Dom/JsonObject.h"
#include "Serialization/JsonSerializer.h"
#include "ImageUtils.h"
#include "UnrealClient.h"
#include "HAL/PlatformApplicationMisc.h"
#if PLATFORM_WINDOWS
#include "Windows/AllowWindowsPlatformTypes.h"
THIRD_PARTY_INCLUDES_START
#include <Windows.h>
THIRD_PARTY_INCLUDES_END
#include "Windows/HideWindowsPlatformTypes.h"
#endif

namespace {
const TCHAR* QualityNames[]={TEXT("r.ScreenPercentage"),TEXT("xr.SecondaryScreenPercentage.HMDRenderTarget"),TEXT("r.Shadow.Virtual.ResolutionLodBiasDirectional"),TEXT("r.Lumen.Reflections.Allow"),TEXT("r.Lumen.HardwareRayTracing"),TEXT("foliage.DensityScale"),TEXT("r.MotionBlurQuality"),TEXT("r.Lumen.DiffuseIndirect.Allow"),TEXT("r.VolumetricFog"),TEXT("r.SSR.Quality"),TEXT("r.ContactShadows"),TEXT("r.AmbientOcclusionLevels"),TEXT("r.TSR.History.ScreenPercentage"),TEXT("r.TSR.History.UpdateQuality"),TEXT("r.TSR.ShadingRejection.Flickering"),TEXT("r.VolumetricRenderTarget.UpsamplingMode"),TEXT("r.VolumetricRenderTarget.ReprojectionBoxConstraint"),TEXT("r.VolumetricCloud.SampleMinCount"),TEXT("r.VolumetricCloud.ViewRaySampleMaxCount"),TEXT("r.VolumetricCloud.SampleClampCount"),TEXT("r.VolumetricRenderTarget.Mode"),TEXT("r.VSync"),TEXT("t.MaxFPS"),TEXT("r.RayTracing.Enable")};
const float VRQuality[]={75,85,2,0,0,.5f,0,0,0,0,0,0,100,2,1,0,1,16,128,96,0,0,0,0};
static_assert(UE_ARRAY_COUNT(QualityNames)==UE_ARRAY_COUNT(VRQuality));
const int32 MenuCount=28;
const FName VRQualityTag(TEXT("Flightline.VR.Quality"));
}
void AFlightlinePawn::InitializeVR(){
 Camera->bLockToHmd=false;
 if(GConfig)GConfig->GetFloat(TEXT("Flightline.VR"),TEXT("SeatHeightCm"),VRSeatHeight,GGameUserSettingsIni);
 VRSeatHeight=FMath::IsFinite(VRSeatHeight)?FMath::Clamp(VRSeatHeight,-25.f,25.f):0;
 VRStatus=TEXT("Desktop mode / F10 Quest USB VR");
 int32 RequestedTier=VRGraphicsTier;if(FParse::Value(FCommandLine::Get(),TEXT("FlightlineVRGraphicsTier="),RequestedTier))VRGraphicsTier=FMath::Clamp(RequestedTier,0,2);
 const bool Validation=FParse::Param(FCommandLine::Get(),TEXT("FlightlineVRPanelValidation"));
 if((FParse::Param(FCommandLine::Get(),TEXT("vr"))||Validation)&&!FParse::Param(FCommandLine::Get(),TEXT("FlightlineDesktop")))ToggleVR();
 if(FParse::Param(FCommandLine::Get(),TEXT("FlightlineDesktop")))UHeadMountedDisplayFunctionLibrary::EnableHMD(false);
 if(Validation){
  FTimerHandle ReportTimer;
  float Seconds=20;FParse::Value(FCommandLine::Get(),TEXT("FlightlineVRValidationSeconds="),Seconds);Seconds=FMath::Clamp(Seconds,15.f,3600.f);
  GetWorld()->GetTimerManager().SetTimer(ReportTimer,[this](){
   const FString Dir=FPaths::ProjectSavedDir()/TEXT("Validation");IFileManager::Get().MakeDirectory(*Dir,true);
   auto J=MakeShared<FJsonObject>();J->SetBoolField(TEXT("vr_requested"),VR.bRequested);J->SetBoolField(TEXT("stereo_active"),VR.bActive);J->SetBoolField(TEXT("tracked_focus_ready"),VR.bReady);J->SetBoolField(TEXT("hmd_connected"),UHeadMountedDisplayFunctionLibrary::IsHeadMountedDisplayConnected());J->SetStringField(TEXT("runtime"),UHeadMountedDisplayFunctionLibrary::GetVersionString());J->SetStringField(TEXT("headset"),VRHeadsetName);J->SetBoolField(TEXT("solver_ready"),bReady);J->SetBoolField(TEXT("paused"),bPaused);J->SetBoolField(TEXT("joystick_connected"),bJoystickConnected);J->SetBoolField(TEXT("physical_headset_certified"),false);
   bool Saved=false;if(VRPanel){TArray<FColor> Pixels;auto* R=VRPanel->GameThread_GetRenderTargetResource();if(R&&R->ReadPixels(Pixels)){TArray64<uint8> PNG;FImageUtils::PNGCompressImageArray(1024,1024,MakeArrayView(Pixels),PNG);Saved=FFileHelper::SaveArrayToFile(PNG,*(Dir/TEXT("vr-menu-panel.png")));}}
   J->SetNumberField(TEXT("stereo_frames"),VRStereoFrames);J->SetNumberField(TEXT("tracked_frames"),VRTrackedFrames);J->SetNumberField(TEXT("observed_head_translation_cm"),VRMaxHeadTravel);J->SetNumberField(TEXT("observed_head_rotation_deg"),VRMaxHeadTurn);
   auto Stats=[&](const TCHAR* Name,TArray<double> Values){Values.Sort();auto Row=MakeShared<FJsonObject>();Row->SetNumberField(TEXT("samples"),Values.Num());if(Values.Num()){Row->SetNumberField(TEXT("median_ms"),Values[Values.Num()/2]);Row->SetNumberField(TEXT("p95_ms"),Values[FMath::Min(Values.Num()-1,int(Values.Num()*.95))]);Row->SetNumberField(TEXT("p99_ms"),Values[FMath::Min(Values.Num()-1,int(Values.Num()*.99))]);Row->SetNumberField(TEXT("max_ms"),Values.Last());}J->SetObjectField(Name,Row);};Stats(TEXT("focused_wall_frame"),VRWallFrames);Stats(TEXT("app_rhi_gpu_frame"),VRGPUFrames);Stats(TEXT("game_thread_work"),VRGameFrames);Stats(TEXT("render_thread_work"),VRRenderFrames);Stats(TEXT("rhi_thread_work"),VRRHIFrames);
   J->SetStringField(TEXT("timing_scope"),TEXT("Wall/RHI GPU frame timing after 10s continuous valid focused tracking; not compositor delivery, ASW, USB latency or motion-to-photon."));
   if(GEngine&&GEngine->XRSystem.IsValid()&&GEngine->XRSystem->GetHMDDevice()){const auto Size=GEngine->XRSystem->GetHMDDevice()->GetIdealRenderTargetSize();J->SetNumberField(TEXT("ideal_stereo_target_width"),Size.X);J->SetNumberField(TEXT("ideal_stereo_target_height"),Size.Y);}
   J->SetNumberField(TEXT("xr_secondary_screen_percentage"),UHeadMountedDisplayFunctionLibrary::GetXRSecondaryScreenPercentage());
   J->SetNumberField(TEXT("vr_graphics_tier"),VRGraphicsTier);
   J->SetBoolField(TEXT("panel_pixels_saved"),Saved);J->SetStringField(TEXT("scope"),TEXT("Real runtime query, observed runtime poses and rendered menu texture. This does not alone prove USB transport, binocular comfort or headset performance."));
   const bool Fallback=(!VR.bActive&&bPaused&&!Camera->bLockToHmd&&bMouseReleased);J->SetBoolField(TEXT("no_headset_fallback_safe"),Fallback);
   FString Text;FJsonSerializer::Serialize(J,TJsonWriterFactory<>::Create(&Text));FFileHelper::SaveStringToFile(Text,*(Dir/TEXT("unreal-vr-session.json")));FScreenshotRequest::RequestScreenshot(Dir/TEXT("vr-desktop-mirror.png"),true,false);
   FTimerHandle Exit;GetWorld()->GetTimerManager().SetTimer(Exit,[Saved,Fallback,this](){FPlatformMisc::RequestExitWithStatus(false,Saved&&(Fallback||VR.bActive)?0:2);},2,false);
  },Seconds,false);
 }
}
void AFlightlinePawn::ApplyVRQuality(bool Enable){
 if(Enable==bVRQualityApplied)return;
 if(Enable){for(int32 I=0;I<UE_ARRAY_COUNT(QualityNames);++I)if(auto* C=IConsoleManager::Get().FindConsoleVariable(QualityNames[I])){
  float Value=VRQuality[I];
  if(VRGraphicsTier==0){if(I==0)Value=65;if(I==1)Value=80;if(I==12)Value=100;if(I==13)Value=2;}
  if(VRGraphicsTier==2){if(I==0)Value=100;if(I==1)Value=100;if(I==12)Value=150;if(I==13)Value=3;if(I==18)Value=256;if(I==19)Value=128;if(I==20)Value=1;}
  C->Set(Value,ECVF_SetByTemp,VRQualityTag);
 }}
 else IConsoleManager::Get().UnsetAllConsoleVariablesWithTag(VRQualityTag,ECVF_SetByTemp);
 bVRQualityApplied=Enable;
}
void AFlightlinePawn::ToggleVR(){
 if(VR.bRequested){DisableVR();return;}
 VRDesktopFOV=Camera->FieldOfView;VR.bRequested=true;VRWallFrames.Reset();VRGPUFrames.Reset();VRGameFrames.Reset();VRRenderFrames.Reset();VRRHIFrames.Reset();VRLastFrameStamp=VRReadySince=0;VRStereoFrames=VRTrackedFrames=0;VRMaxHeadTravel=VRMaxHeadTurn=0;bVRHeadSeeded=false;
 bMissionOpen=bWeatherMenuOpen=bCreditsOpen=false;bVRMenuOpen=true;VRSelection=0;
 ToggleMouseCapture();bJoystickThrottleArmed=false;bVRRecenterPending=true;
 UHeadMountedDisplayFunctionLibrary::SetTrackingOrigin(EHMDTrackingOrigin::Local);
 UHeadMountedDisplayFunctionLibrary::EnableHMD(true);
 HeadMount->SetRelativeLocationAndRotation(FVector(-10,-23,75+VRSeatHeight),FRotator::ZeroRotator);
 TargetHeadYaw=TargetHeadPitch=0;TargetLean=FVector::ZeroVector;
 VRStatus=TEXT("Waiting for wired Quest Link / Meta OpenXR. F10 returns to desktop.");
 const FString Version=UHeadMountedDisplayFunctionLibrary::GetVersionString();
 UE_LOG(LogTemp,Log,TEXT("FLIGHTLINE_VR requested runtime=%s connected=%d"),*Version,UHeadMountedDisplayFunctionLibrary::IsHeadMountedDisplayConnected());
}
void AFlightlinePawn::DisableVR(){
 VR=FFlightlineVRState();bVRMenuOpen=false;bVRRecenterPending=false;
 UHeadMountedDisplayFunctionLibrary::EnableHMD(false);Camera->bLockToHmd=false;
 Camera->SetRelativeLocationAndRotation(FVector::ZeroVector,FRotator::ZeroRotator);
 ApplyVRQuality(false);Camera->SetFieldOfView(VRDesktopFOV);
 if(VRLayer)VRLayer->SetVisibility(false);if(VRMarkers)VRMarkers->Flush();
 TargetHeadYaw=0;TargetHeadPitch=-10;TargetLean=FVector::ZeroVector;
 HeadMount->SetRelativeLocationAndRotation(FVector(-10,-23,75),FRotator(-10,0,0));
 ToggleMouseCapture();bJoystickThrottleArmed=false;
 VRStatus=TEXT("Desktop restored / paused / F10 Quest USB VR");
}
void AFlightlinePawn::RecenterVR(){
 if(!VR.bActive)return;
 UHeadMountedDisplayFunctionLibrary::ResetOrientationAndPosition(0,EOrientPositionSelector::OrientationAndPosition);
 HeadMount->SetRelativeLocationAndRotation(FVector(-10,-23,75+VRSeatHeight),FRotator::ZeroRotator);
 bVRRecenterPending=false;
 bVRHeadSeeded=false;
}
void AFlightlinePawn::ToggleVRMenu(){
 bVRMenuOpen=!bVRMenuOpen;ToggleMouseCapture();bJoystickThrottleArmed=false;VRPreviousPOV=-1;
}
void AFlightlinePawn::NavigateVRMenu(int32 Direction){if(bVRMenuOpen)VRSelection=(VRSelection+Direction+MenuCount)%MenuCount;}
void AFlightlinePawn::AdjustVRMenu(int32 D){
 if(!bVRMenuOpen)return;
 switch(VRSelection){
 case 26:if(CityScenery&&CityScenery->Catalogue().Num())VRSelectedCity=(VRSelectedCity+D+CityScenery->Catalogue().Num())%CityScenery->Catalogue().Num();break;
 case 9:WindSpeedKts=FMath::Clamp(WindSpeedKts+D,0.f,50.f);break;
 case 10:WindFromDegrees=FMath::Fmod(WindFromDegrees+D*5+360,360);break;
 case 11:GustKts=FMath::Clamp(GustKts+D,0.f,30.f);break;
 case 12:TurbulenceLevel=FMath::Clamp(TurbulenceLevel+D*.05f,0.f,1.f);break;
 case 13:RainLevel=FMath::Clamp(RainLevel+D*.05f,0.f,1.f);break;
 case 14:SnowLevel=FMath::Clamp(SnowLevel+D*.05f,0.f,1.f);break;
 case 15:VisibilityKm=FMath::Clamp(VisibilityKm+D*.5f,.25f,50.f);break;
 case 16:CloudLevel=FMath::Clamp(CloudLevel+D*.05f,0.f,1.f);break;
 case 17:TemperatureC=FMath::Clamp(TemperatureC+D,-40.f,45.f);break;
 case 18:PressureHpa=FMath::Clamp(PressureHpa+D,850.f,1100.f);break;
 case 20:VRSeatHeight=FMath::Clamp(VRSeatHeight+D, -25.f,25.f);HeadMount->SetRelativeLocation(FVector(-10,-23,75+VRSeatHeight));if(GConfig){GConfig->SetFloat(TEXT("Flightline.VR"),TEXT("SeatHeightCm"),VRSeatHeight,GGameUserSettingsIni);GConfig->Flush(false,GGameUserSettingsIni);}break;
 default:break;
 }
}
void AFlightlinePawn::SelectVRMenu(){
 if(!bVRMenuOpen)return;
 switch(VRSelection){
 case 0:bVRMenuOpen=false;Pause();break;
 case 1:case 2:case 3:SelectedMission=VRSelection==1?TEXT("dogfight"):VRSelection==2?TEXT("freeflight"):TEXT("runway");PrepareMission();bVRMenuOpen=false;break;
 case 4:bVRMenuOpen=false;LockDogfightTarget();break;
 case 5:case 6:case 7:case 8:SetWeatherPreset(VRSelection-5);SaveSession();break;
 case 19:RecenterVR();break;
 case 21:ApplyVRQuality(false);VRGraphicsTier=(VRGraphicsTier+1)%3;ApplyVRQuality(true);VRWallFrames.Reset();VRGPUFrames.Reset();VRGameFrames.Reset();VRRenderFrames.Reset();VRRHIFrames.Reset();VRReadySince=VRLastFrameStamp=0;break;
 case 22:bVRMenuOpen=false;ToggleMouseCapture();break;
 case 23:DisableVR();break;
 case 24:FApp::SetVolumeMultiplier(FApp::GetVolumeMultiplier()>0?0.f:1.f);break;
 case 25:ExitGame();break;
 case 26:AdjustVRMenu(1);break;
 case 27:if(CityScenery&&CityScenery->Catalogue().IsValidIndex(VRSelectedCity))TravelToCity(CityScenery->Catalogue()[VRSelectedCity].Id);break;
 default:AdjustVRMenu(1);break;
 }
}
void AFlightlinePawn::TickVR(float Dt){
 if(VRMarkers)VRMarkers->Flush();
 if(!VR.bRequested)return;
 bool UsesFocus=false,Focus=true;UHeadMountedDisplayFunctionLibrary::GetVRFocusState(UsesFocus,Focus);
 const bool Stereo=GEngine&&GEngine->IsStereoscopic3D()&&UHeadMountedDisplayFunctionLibrary::IsHeadMountedDisplayConnected();
 const bool Tracked=GEngine&&GEngine->XRSystem.IsValid()&&GEngine->XRSystem->IsTracking(IXRTrackingSystem::HMDDeviceId)&&GEngine->XRSystem->HasValidTrackingPosition();
 const bool Worn=UHeadMountedDisplayFunctionLibrary::GetHMDWornState()!=EHMDWornState::NotWorn;
 const bool WasActive=VR.bActive,WasReady=VR.bReady;
 VR.Observe(Stereo,Tracked,!UsesFocus||Focus,Worn);
 const double Now=FPlatformTime::Seconds();
 if(VR.bReady){if(VRReadySince==0)VRReadySince=Now;if(Now-VRReadySince>10&&VRLastFrameStamp>0&&VRWallFrames.Num()<500000){VRWallFrames.Add((Now-VRLastFrameStamp)*1000);const uint32 GPU=RHIGetGPUFrameCycles();if(GPU)VRGPUFrames.Add(FPlatformTime::ToMilliseconds(GPU));if(GGameThreadTime)VRGameFrames.Add(FPlatformTime::ToMilliseconds(GGameThreadTime));if(GRenderThreadTime)VRRenderFrames.Add(FPlatformTime::ToMilliseconds(GRenderThreadTime));if(GRHIThreadTime)VRRHIFrames.Add(FPlatformTime::ToMilliseconds(GRHIThreadTime));}}else VRReadySince=0;
 VRLastFrameStamp=Now;
 if(Stereo)++VRStereoFrames;
 if(Tracked){FQuat Q;FVector Position;if(GEngine->XRSystem->GetCurrentPose(IXRTrackingSystem::HMDDeviceId,Q,Position)){
  ++VRTrackedFrames;if(!bVRHeadSeeded){VRFirstHead=Position;VRFirstOrientation=Q;bVRHeadSeeded=true;}
  VRMaxHeadTravel=FMath::Max(VRMaxHeadTravel,FVector::Distance(Position,VRFirstHead));VRMaxHeadTurn=FMath::Max(VRMaxHeadTurn,FMath::RadiansToDegrees(Q.AngularDistance(VRFirstOrientation)));
 }}
 Camera->bLockToHmd=VR.bActive;
 if(!VR.bReady){bPaused=true;bGunTriggerBlocked=true;Elevator=Aileron=Rudder=0;JoystickAxes=FVector::ZeroVector;bJoystickBrakes=false;bJoystickThrottleArmed=false;}
 if(WasReady&&!VR.bReady){bVRMenuOpen=true;VRPreviousPOV=-1;SetMouseReleased(true);UE_LOG(LogTemp,Warning,TEXT("FLIGHTLINE_VR tracking/focus/session lost; explicit resume required"));}
 if(!WasActive&&VR.bActive){VRHeadsetName=UHeadMountedDisplayFunctionLibrary::GetHMDDeviceName().ToString();ApplyVRQuality(true);GetWorld()->GetWorldSettings()->WorldToMeters=100;}
 if(VR.bReady&&bVRRecenterPending)RecenterVR();
#if PLATFORM_WINDOWS
 // Link can own desktop keyboard focus while the application owns XR focus.
 // Only handle background edges here; normal foreground bindings remain sole owner.
 const bool PauseDown=(::GetAsyncKeyState('P')&0x8000)!=0;
 const bool CenterDown=(::GetAsyncKeyState(VK_SPACE)&0x8000)!=0;
 if(VR.bReady&&!FPlatformApplicationMisc::IsThisApplicationForeground()){
  if(PauseDown&&!bVRPauseKeyDown)KeyboardPause();
  if(CenterDown&&!bVRCenterKeyDown)VRRecenterKey();
 }
 bVRPauseKeyDown=PauseDown;bVRCenterKeyDown=CenterDown;
#endif
 VRStatus=VR.bReady?TEXT("OpenXR tracked / joystick flight / button 6 menu / button 5 recenter"):VR.bActive?TEXT("VR paused: restore tracking, headset wear and Link focus"):TEXT("VR unavailable: start wired Meta Quest Link. F10 desktop; F10 again retries.");
 if(!VRPanel&&(VR.bActive||FParse::Param(FCommandLine::Get(),TEXT("FlightlineVRPanelValidation")))){
  VRPanel=UCanvasRenderTarget2D::CreateCanvasRenderTarget2D(GetWorld(),UCanvasRenderTarget2D::StaticClass(),1024,1024);VRPanel->ClearColor=FLinearColor::Transparent;VRPanel->OnCanvasRenderTargetUpdate.AddDynamic(this,&AFlightlinePawn::DrawVRPanel);
  VRLayer=NewObject<UFlightlineVRLayer>(this,TEXT("HeadsetMenu"));VRLayer->SetupAttachment(Camera);VRLayer->SetRelativeLocation(FVector(110,0,0));VRLayer->SetQuadSize(FVector2D(85,85));VRLayer->SetPriority(100);VRLayer->RegisterComponent();VRLayer->SetTexture(VRPanel);
 }
 if(VRLayer){VRLayer->SetVisibility(ShouldShowVRPanel());VRPanelAge+=Dt;if(VRPanelAge>.1f){VRPanelAge=0;if(ShouldShowVRPanel()){VRPanel->FastUpdateResource();VRLayer->MarkTextureForUpdate();}}}
 if(!VR.bActive||!Dogfight||!Dogfight->IsActive()||!Dogfight->HasRadarBlip())return;
 if(!VRMarkers){VRMarkers=NewObject<ULineBatchComponent>(this,TEXT("StereoTargetMarkers"));VRMarkers->RegisterComponent();}
 const FVector Target=Dogfight->State().Enemy,Eye=Camera->GetComponentLocation();
 const float Radius=FMath::Max(50.f,float(FVector::Distance(Target,Eye)*.009f));
 const FVector R=Camera->GetRightVector()*Radius,U=Camera->GetUpVector()*Radius;
 const FVector Corners[]={Target-R,Target+U,Target+R,Target-U};
 const FLinearColor Col=Dogfight->IsLocked()?FLinearColor(1,.25f,.1f):FLinearColor(1,.75f,.2f);
 for(int I=0;I<4;++I)VRMarkers->DrawLine(Corners[I],Corners[(I+1)%4],Col,SDPG_World,3,0);
 if(Dogfight->IsLocked()){
  const FVector Lead=GetActorLocation()+Dogfight->LeadDirection()*95000;const FVector LR=Camera->GetRightVector()*650,LU=Camera->GetUpVector()*650;
  const FVector C[]={Lead-LR-LU,Lead+LR-LU,Lead+LR+LU,Lead-LR+LU};
  for(int I=0;I<4;++I)VRMarkers->DrawLine(C[I],C[(I+1)%4],FLinearColor(.2f,1,.4f),SDPG_World,2,0);
 }
}
void AFlightlinePawn::DrawVRPanel(UCanvas* C,int32 W,int32 H){
 if(!C)return;
 auto Text=[&](const FString& T,float X,float Y,float Scale,FLinearColor Col=FLinearColor::White){C->K2_DrawText(GEngine->GetMediumFont(),T,FVector2D(X,Y),FVector2D(Scale,Scale),Col,1,FLinearColor::Black,FVector2D(1,1),false,false,true,FLinearColor::Black);};
 if(!bVRMenuOpen){
  if(bPaused)Text(TEXT("PAUSED  /  P or button 2 Fly  /  Space recenter"),70,860,1.1f);
  if(Dogfight&&Dogfight->IsActive())Text(FString::Printf(TEXT("F-16  %.2f km  %s  /  GUN %d  /  HITS %d"),Dogfight->RangeKm(),Dogfight->IsLocked()?TEXT("LOCK"):TEXT("SEARCH"),Dogfight->State().Ammo,Dogfight->State().PlayerHits),70,910,1.1f,FLinearColor(.3f,1,.5f));
  if(Dogfight&&Dogfight->State().Phase==FFlightlineDuel::EPhase::Won)Text(TEXT("VICTORY / ENEMY DOWN / button 6 new mission"),70,810,1.2f,FLinearColor(.3f,1,.5f));
  if(Dogfight&&Dogfight->State().Phase==FFlightlineDuel::EPhase::Lost)Text(TEXT("DEFEAT / button 6 new mission"),70,810,1.2f,FLinearColor(1,.3f,.2f));
  return;
 }
 FCanvasTileItem Background(FVector2D(24,24),FVector2D(976,976),FLinearColor(.015f,.025f,.04f,.96f));Background.BlendMode=SE_BLEND_Translucent;C->DrawItem(Background);
 Text(TEXT("FLIGHTLINE / QUEST USB VR"),55,48,1.6f);Text(VRStatus,55,98,.8f);
 Text(TEXT("Hat / arrows: navigate & adjust   Button 2 / Enter: select"),55,135,.95f);
 Text(TEXT("P: Fly/pause   Space: recenter   Button 6 / F2: menu"),55,166,.95f);
 if(FlightlineCloud::Enabled())Text(FlightlineCloud::Status(),55,197,.7f,FLinearColor(.4f,.85f,1));
 TArray<FString> Items={TEXT("Fly / resume (requires valid headset + solver)"),TEXT("Prepare guns-only dogfight"),TEXT("Prepare Boston free flight"),TEXT("Prepare Logan runway"),TEXT("Lock / unlock enemy"),TEXT("Clear weather"),TEXT("Rain preset"),TEXT("Snow preset"),TEXT("Storm preset"),FString::Printf(TEXT("Wind speed: %.0f kt"),WindSpeedKts),FString::Printf(TEXT("Wind FROM: %.0f true"),WindFromDegrees),FString::Printf(TEXT("Additional gust: %.0f kt"),GustKts),FString::Printf(TEXT("Turbulence: %.2f"),TurbulenceLevel),FString::Printf(TEXT("Rain: %.2f"),RainLevel),FString::Printf(TEXT("Snow: %.2f"),SnowLevel),FString::Printf(TEXT("Visibility: %.1f km"),VisibilityKm),FString::Printf(TEXT("Cloud: %.2f"),CloudLevel),FString::Printf(TEXT("Temperature: %.0f C"),TemperatureC),FString::Printf(TEXT("Pressure: %.0f hPa"),PressureHpa),TEXT("Recenter seated view"),FString::Printf(TEXT("Seat height: %+.0f cm"),VRSeatHeight),FString::Printf(TEXT("Graphics: %s (select to cycle)"),VRGraphicsTier==0?TEXT("Performance"):VRGraphicsTier==1?TEXT("Balanced anti-flicker"):TEXT("Sharper / GPU heavy")),TEXT("Close menu / remain paused"),TEXT("Return to desktop"),TEXT("Mute / unmute audio"),TEXT("Exit simulator"),FString::Printf(TEXT("Town/city: %s (left/right)"),CityScenery&&CityScenery->Catalogue().IsValidIndex(VRSelectedCity)?*(CityScenery->Catalogue()[VRSelectedCity].Jurisdiction+TEXT(" / ")+CityScenery->Catalogue()[VRSelectedCity].Name):TEXT("unavailable")),TEXT("Prepare selected city / remain paused")};
 const int Start=FMath::Clamp(VRSelection-6,0,MenuCount-13);
 for(int I=Start;I<FMath::Min(Start+13,MenuCount);++I)Text((I==VRSelection?TEXT("> "):TEXT("  "))+Items[I],60,220+(I-Start)*44,1.2f,I==VRSelection?FLinearColor(1,.8f,.2f):FLinearColor::White);
 Text(FString::Printf(TEXT("%d / %d   |   %s"),VRSelection+1,MenuCount,*JoystickStatus.Left(88)),55,830,.8f);
 Text(TEXT("HUD collimation approximate. Audio: select Quest Link in Windows."),55,880,.8f);
 Text(TEXT("Release trigger after pause. Close menu, then Fly to resume."),55,922,.75f);
}
