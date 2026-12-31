#include "Misc/AutomationTest.h"
#include "FlightlinePawn.h"
#include "FlightlineJoystick.h"
#include "Camera/CameraComponent.h"
#include "Engine/World.h"
#include "Engine/Engine.h"
#include "HAL/IConsoleManager.h"

#if WITH_DEV_AUTOMATION_TESTS
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FFlightlineVRGateAutomation,"Flightline.VR.SessionSafetyGate",EAutomationTestFlags::EditorContext|EAutomationTestFlags::EngineFilter)
bool FFlightlineVRGateAutomation::RunTest(const FString&){
 FFlightlineVRState S;S.Observe(true,true,true,true);TestFalse(TEXT("Desktop is never implicitly VR"),S.bActive);
 S.bRequested=true;S.Observe(false,true,true,true);TestFalse(TEXT("Missing stereo is not a ready headset"),S.bReady);
 S.Observe(true,true,true,true);TestTrue(TEXT("Valid focused worn tracked stereo session ready"),S.bReady);
 S.Observe(true,false,true,true);TestFalse(TEXT("Tracking loss gates flight"),S.bReady);
 S.Observe(true,true,false,true);TestFalse(TEXT("Runtime overlay/focus loss gates flight"),S.bReady);
 S.Observe(true,true,true,false);TestFalse(TEXT("Headset removal gates flight"),S.bReady);
 S.Observe(false,false,false,false);TestFalse(TEXT("Cable loss clears active session"),S.bActive);
 return true;
}
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FFlightlineVRPawnAutomation,"Flightline.VR.CameraAndJoystickIsolation",EAutomationTestFlags::EditorContext|EAutomationTestFlags::EngineFilter)
bool FFlightlineVRPawnAutomation::RunTest(const FString&){
 const auto Options=UWorld::InitializationValues().AllowAudioPlayback(false).CreatePhysicsScene(false).CreateNavigation(false).CreateAISystem(false);
 auto* W=UWorld::CreateWorld(EWorldType::Game,false,NAME_None,nullptr,true,ERHIFeatureLevel::Num,&Options);GEngine->CreateNewWorldContext(EWorldType::Game).SetCurrentWorld(W);
 auto* P=W->SpawnActor<AFlightlinePawn>();
 if(!TestNotNull(TEXT("Pawn spawned"),P)){W->DestroyWorld(false);GEngine->DestroyWorldContext(W);return false;}
 const FTransform Body=P->GetActorTransform();P->VR.bRequested=true;P->bReady=true;P->bPaused=true;
 const float Fov=P->Camera->FieldOfView;
 P->AdjustZoom(-30);P->SetHeadLean(FVector(15,20,10));P->LookOn();
 TestEqual(TEXT("Q/A cannot distort headset optical FOV"),P->Camera->FieldOfView,Fov);TestTrue(TEXT("Desktop lean excluded"),P->TargetLean.IsNearlyZero());TestFalse(TEXT("Mouse look excluded in VR"),P->bLooking);
 P->VR.Observe(true,false,true,true);P->Pause();TestTrue(TEXT("Invalid XR cannot resume solver"),P->bPaused);
 P->VR.Observe(true,true,true,true);P->bVRMenuOpen=true;P->Pause();TestTrue(TEXT("Open VR menu cannot resume flight"),P->bPaused);
 P->VRSelection=0;P->SelectVRMenu();TestFalse(TEXT("Explicit selected Fly with readiness resumes"),P->bPaused);
 P->bVRMenuOpen=true;P->bPaused=true;P->KeyboardPause();TestFalse(TEXT("P closes VR menu"),P->bVRMenuOpen);TestFalse(TEXT("P explicitly resumes ready VR flight"),P->bPaused);TestFalse(TEXT("Flying removes entire compositor menu layer"),P->ShouldShowVRPanel());
 P->KeyboardPause();TestTrue(TEXT("P pauses running VR flight"),P->bPaused);TestTrue(TEXT("Paused session shows VR controls"),P->ShouldShowVRPanel());
 P->VR.bReady=false;P->bVRMenuOpen=true;P->KeyboardPause();TestTrue(TEXT("P cannot bypass lost tracking"),P->bPaused);P->VR.bReady=true;
 P->ToggleVRMenu();TestTrue(TEXT("VR menu pauses"),P->bPaused);TestTrue(TEXT("VR menu frees cursor"),P->bMouseReleased);
 FFlightlineJoystickSample J;J.bConnected=J.bSupported=true;J.AgeSeconds=.001;J.Roll=.7f;J.Pitch=-.4f;J.Yaw=.2f;J.Throttle=.1;J.ConnectionId=1;J.POV=-1;
 P->ApplyJoystickSample(J,.01,true,nullptr);TestTrue(TEXT("No flight axes while browsing menu"),P->JoystickAxes.IsNearlyZero());
 P->VRSelection=9;J.POV=9000;P->ApplyJoystickSample(J,.01,true,nullptr);TestEqual(TEXT("Hat adjusts weather through VR menu"),P->WindSpeedKts,1.f);
 P->ApplyJoystickSample(J,.01,true,nullptr);TestEqual(TEXT("Held hat consumes only one edge"),P->WindSpeedKts,1.f);
 J.POV=-1;P->ApplyJoystickSample(J,.01,true,nullptr);J.POV=9000;P->ApplyJoystickSample(J,.01,true,nullptr);TestEqual(TEXT("New hat movement is accepted"),P->WindSpeedKts,2.f);
 P->bVRMenuOpen=false;P->bPaused=false;J.POV=-1;P->ApplyJoystickSample(J,.01,true,nullptr);
 TestTrue(TEXT("Joystick roll/pitch/yaw preserved in VR flight"),P->JoystickAxes.Equals(FVector(1,-.6,.2),.001));TestFalse(TEXT("Throttle does not jump on leaving menu"),P->bJoystickThrottleArmed);
 J.Throttle=.2;P->ApplyJoystickSample(J,.01,true,nullptr);TestTrue(TEXT("Physical lever movement reacquires power"),P->bJoystickThrottleArmed);
 J.bConnected=false;P->ApplyJoystickSample(J,.01,true,nullptr);TestTrue(TEXT("Disconnect still pauses in VR"),P->bPaused);TestTrue(TEXT("Disconnect clears axes"),P->JoystickAxes.IsNearlyZero());
 TestTrue(TEXT("Head/menu/input actions never move aircraft pose"),P->GetActorTransform().Equals(Body));
 P->VRRecenterKey();TestTrue(TEXT("Space recenter never moves aircraft"),P->GetActorTransform().Equals(Body));
 auto* Scale=IConsoleManager::Get().FindConsoleVariable(TEXT("r.ScreenPercentage"));auto* XRScale=IConsoleManager::Get().FindConsoleVariable(TEXT("xr.SecondaryScreenPercentage.HMDRenderTarget"));
 if(TestNotNull(TEXT("Desktop resolution cvar"),Scale)&&TestNotNull(TEXT("XR resolution cvar"),XRScale)){
  const float Before=Scale->GetFloat(),XRBefore=XRScale->GetFloat();const uint32 Flags=Scale->GetFlags()&ECVF_SetByMask,XRFlags=XRScale->GetFlags()&ECVF_SetByMask;
  TestEqual(TEXT("VR starts with the lower-cost Performance tier"),P->VRGraphicsTier,0);P->VRGraphicsTier=1;
  P->ApplyVRQuality(true);TestEqual(TEXT("Balanced profile applied"),Scale->GetFloat(),75.f);TestEqual(TEXT("XR target scale applied even from constructor default"),XRScale->GetFloat(),85.f);
  P->ApplyVRQuality(false);TestEqual(TEXT("Desktop resolution restored"),Scale->GetFloat(),Before);TestEqual(TEXT("XR density restored"),XRScale->GetFloat(),XRBefore);TestEqual(TEXT("Desktop priority restored"),Scale->GetFlags()&ECVF_SetByMask,Flags);TestEqual(TEXT("XR priority restored"),XRScale->GetFlags()&ECVF_SetByMask,XRFlags);
  auto* RT=IConsoleManager::Get().FindConsoleVariable(TEXT("r.RayTracing.Enable"));const int RTBefore=RT?RT->GetInt():-1;
  P->VRGraphicsTier=0;P->ApplyVRQuality(true);TestEqual(TEXT("Performance tier primary scale"),Scale->GetFloat(),65.f);TestEqual(TEXT("Performance tier XR scale"),XRScale->GetFloat(),80.f);if(RT)TestEqual(TEXT("VR does not maintain unused ray tracing scene"),RT->GetInt(),0);P->ApplyVRQuality(false);if(RT)TestEqual(TEXT("Desktop ray tracing setting restored"),RT->GetInt(),RTBefore);

 }
 P->VR.bRequested=false;P->AdjustZoom(-5);TestEqual(TEXT("Desktop zoom still available"),P->Camera->FieldOfView,Fov-5);
 W->DestroyWorld(false);GEngine->DestroyWorldContext(W);return true;
}
#endif
