#include "FlightlinePawn.h"
#include "FlightlineJoystick.h"
#include "FlightlineMiniMap.h"
#include "GameFramework/PlayerController.h"
#include "Engine/Engine.h"
#include "Misc/Paths.h"
#include "Misc/FileHelper.h"
#include "HAL/FileManager.h"
#include "Dom/JsonObject.h"
#include "Serialization/JsonSerializer.h"
#include "UnrealClient.h"

void AFlightlinePawn::ApplyJoystickSample(const FFlightlineJoystickSample& S,float Step,bool Focus,APlayerController* PC){
 const bool Valid=S.bConnected&&S.bSupported&&FMath::IsFinite(S.AgeSeconds)&&S.AgeSeconds>=0&&S.AgeSeconds<=.25
  &&FMath::IsFinite(S.Roll)&&FMath::IsFinite(S.Pitch)&&FMath::IsFinite(S.Yaw)&&FMath::IsFinite(S.Throttle);
 JoystickAxes=FVector::ZeroVector;bJoystickBrakes=false;
 if(!Valid){
  if(bJoystickConnected){bPaused=true;bLooking=false;Elevator=Aileron=Rudder=0;SetMouseReleased(true);}
  bJoystickConnected=false;bJoystickThrottleArmed=false;bJoystickThrottleSeeded=false;JoystickPreviousButtons=0;
  JoystickStatus=TEXT("Joystick: disconnected or stale — keyboard controls available");return;
 }
 const FString Identity=FString::Printf(TEXT("%u:%u:%u:%llu"),uint32(S.DeviceId),uint32(S.VendorId),uint32(S.ProductId),uint64(S.ConnectionId));
 if(!bJoystickConnected||Identity!=JoystickIdentity||!bJoystickThrottleSeeded){
  JoystickIdentity=Identity;JoystickPreviousButtons=S.Buttons;JoystickInitialThrottle=S.Throttle;bJoystickThrottleArmed=false;bJoystickThrottleSeeded=true;
 }
 bJoystickConnected=true;
 const uint32 Pressed=S.Buttons&~JoystickPreviousButtons;JoystickPreviousButtons=S.Buttons;
 if(VR.bRequested&&Focus){
  if(Pressed&(1u<<5))ToggleVRMenu();
  if(Pressed&(1u<<4))RecenterVR();
  if(bVRMenuOpen){
   bJoystickThrottleArmed=false;JoystickInitialThrottle=S.Throttle;
   const int32 Hat=S.POV>=0&&S.POV<36000?((S.POV+4500)/9000)%4:-1;
   if(Hat!=VRPreviousPOV){if(Hat==0)NavigateVRMenu(-1);else if(Hat==2)NavigateVRMenu(1);else if(Hat==1)AdjustVRMenu(1);else if(Hat==3)AdjustVRMenu(-1);}VRPreviousPOV=Hat;
   if(Pressed&(1u<<1))SelectVRMenu();
   JoystickStatus=TEXT("VR menu: hat navigate/adjust, button 2 select, button 6 close, button 5 recenter");return;
  }
 }
 const bool Active=Focus&&!IsMenuOpen();
 if(!Active){bJoystickThrottleArmed=false;JoystickInitialThrottle=S.Throttle;}
 else {
  JoystickAxes=FVector(FFlightlineJoystickMapping::FullThrowCommand(S.Roll),FFlightlineJoystickMapping::FullThrowCommand(S.Pitch),FMath::Clamp(S.Yaw,-1.f,1.f));
  if(Pressed&(1u<<1))Pause();
  if(Pressed&(1u<<2))AdjustFlaps(1);
  if(Pressed&(1u<<3))AdjustFlaps(-1);
  if(!VR.bRequested&&(Pressed&(1u<<4)))CenterHead();
  if(!VR.bRequested&&(Pressed&(1u<<5)))ToggleFreeLook();
  bJoystickBrakes=(S.Buttons&1u)!=0;
  if(!VR.bRequested&&S.POV>=0&&S.POV<36000){const float Angle=FMath::DegreesToRadians(S.POV/100.f);TargetHeadYaw+=FMath::Sin(Angle)*Step*90;TargetHeadPitch+=FMath::Cos(Angle)*Step*60;}
  const bool KeyboardPower=PC&&(PC->IsInputKeyDown(EKeys::W)||PC->IsInputKeyDown(EKeys::S));
  if(KeyboardPower){bJoystickThrottleArmed=false;JoystickInitialThrottle=S.Throttle;}
  if(!bPaused&&bReady&&!KeyboardPower){
   if(!bJoystickThrottleArmed&&(FMath::Abs(S.Throttle-JoystickInitialThrottle)>=.03f||FMath::Abs(S.Throttle-Throttle)<=.04f))bJoystickThrottleArmed=true;
   if(bJoystickThrottleArmed)Throttle=FMath::Clamp(S.Throttle,0.f,1.f);
  }
 }
 JoystickStatus=FString::Printf(TEXT("Joystick ONLY: %s | roll %+.2f pitch %+.2f rudder %+.2f | lever %.0f%% %s | F9 center (paused)"),*S.Name,S.Roll,S.Pitch,S.Yaw,S.Throttle*100,bJoystickThrottleArmed?TEXT("ACTIVE"):TEXT("move lever to engage"));
}

void AFlightlinePawn::CalibrateJoystickCenter(){
 const bool Success=bPaused&&Joystick&&Joystick->CalibrateCenter();
 if(GEngine)GEngine->AddOnScreenDebugMessage(175,6,Success?FColor::Green:FColor::Yellow,
  Success?TEXT("Joystick center saved. Keep stick/twist released when centering."):TEXT("Pause first, release the stick and twist, then press F9 to center the connected joystick."));
}

void AFlightlinePawn::TickJoystickValidation(float Dt){
 const float Before=JoystickValidationAge;JoystickValidationAge+=Dt;
 const auto S=Joystick->GetSample();++JoystickValidationSamples;
 if(auto* PC=Cast<APlayerController>(GetController())){const bool Keys=PC->IsInputKeyDown(EKeys::Right)||PC->IsInputKeyDown(EKeys::Left)||PC->IsInputKeyDown(EKeys::Z)||PC->IsInputKeyDown(EKeys::X)||PC->IsInputKeyDown(EKeys::Down);if(Keys)++KeyboardInterferenceSamples;if(bJoystickConnected&&!IsMenuOpen())MaximumAxisOwnershipError=FMath::Max(MaximumAxisOwnershipError,float((FVector(Aileron,Elevator,Rudder)-JoystickAxes).Size()));if(FMath::FloorToInt(Before*10)!=FMath::FloorToInt(JoystickValidationAge*10)){auto T=MakeShared<FJsonObject>();T->SetNumberField(TEXT("seconds"),JoystickValidationAge);T->SetBoolField(TEXT("keyboard_flight_keys_down"),Keys);T->SetStringField(TEXT("axis_source"),bJoystickConnected?TEXT("joystick"):TEXT("keyboard"));T->SetNumberField(TEXT("stick_roll"),JoystickAxes.X);T->SetNumberField(TEXT("final_aileron"),Aileron);T->SetNumberField(TEXT("final_elevator"),Elevator);T->SetNumberField(TEXT("final_rudder"),Rudder);T->SetNumberField(TEXT("bank_deg"),RollDegrees);T->SetNumberField(TEXT("roll_rate_rad_sec"),MeasuredRollRate);T->SetNumberField(TEXT("wind_knots"),WindSpeedKts);T->SetNumberField(TEXT("turbulence"),TurbulenceLevel);InputOwnershipTrace.Add(MakeShared<FJsonValueObject>(T));}}
 if(S.bConnected&&S.bSupported){++JoystickValidationConnected;JoystickValidationButtons|=S.Buttons;JoystickValidationMaxPollMs=FMath::Max(JoystickValidationMaxPollMs,S.PollMilliseconds);const float Values[]={S.Roll,S.Pitch,S.Yaw,S.Throttle};for(int I=0;I<4;++I){JoystickValidationMin[I]=FMath::Min(JoystickValidationMin[I],double(Values[I]));JoystickValidationMax[I]=FMath::Max(JoystickValidationMax[I],double(Values[I]));}}
 const FString Folder=FPaths::Combine(FPaths::ProjectSavedDir(),TEXT("Validation"));
 if(Before<8&&JoystickValidationAge>=8){IFileManager::Get().MakeDirectory(*Folder,true);FScreenshotRequest::RequestScreenshot(FPaths::Combine(Folder,TEXT("joystick-status.png")),true,false);}
 if(JoystickValidationAge<12)return;
 auto Report=MakeShared<FJsonObject>();Report->SetBoolField(TEXT("connected"),S.bConnected&&S.bSupported);Report->SetStringField(TEXT("name"),S.Name);Report->SetNumberField(TEXT("vendor_id"),S.VendorId);Report->SetNumberField(TEXT("product_id"),S.ProductId);Report->SetNumberField(TEXT("samples"),JoystickValidationSamples);Report->SetNumberField(TEXT("connected_samples"),JoystickValidationConnected);Report->SetNumberField(TEXT("usb_poll_max_ms_off_game_thread"),JoystickValidationMaxPollMs);Report->SetNumberField(TEXT("sample_age_seconds"),S.AgeSeconds);Report->SetNumberField(TEXT("buttons_seen_mask"),JoystickValidationButtons);
 const TCHAR* Names[]={TEXT("roll"),TEXT("pitch"),TEXT("rudder"),TEXT("throttle")};for(int I=0;I<4;++I){Report->SetNumberField(FString(Names[I])+TEXT("_minimum"),JoystickValidationMin[I]);Report->SetNumberField(FString(Names[I])+TEXT("_maximum"),JoystickValidationMax[I]);}
 Report->SetBoolField(TEXT("solver_ready"),bReady);Report->SetBoolField(TEXT("paused"),bPaused);Report->SetNumberField(TEXT("solver_seconds"),SolverTime);
 Report->SetNumberField(TEXT("keyboard_interference_samples"),KeyboardInterferenceSamples);Report->SetNumberField(TEXT("maximum_axis_ownership_error"),MaximumAxisOwnershipError);Report->SetArrayField(TEXT("input_trace"),InputOwnershipTrace);
 if(MiniMap){Report->SetNumberField(TEXT("map_cached_tiles"),MiniMap->CachedTiles());Report->SetNumberField(TEXT("map_drawn_frames"),MiniMap->DrawnFrames());}
 Report->SetStringField(TEXT("scope"),TEXT("Actual WinMM USB samples from packaged game; solver time is reported separately. Unobserved physical deflections/buttons remain manual checks."));
 FString Text;FJsonSerializer::Serialize(Report,TJsonWriterFactory<>::Create(&Text));IFileManager::Get().MakeDirectory(*Folder,true);FFileHelper::SaveStringToFile(Text,*FPaths::Combine(Folder,TEXT("unreal-joystick.json")));FPlatformMisc::RequestExit(false);
}

#include "FlightlineCloudScenery.inl"
