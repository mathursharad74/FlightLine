#include "Misc/AutomationTest.h"
#include "FlightlinePawn.h"
#include "FlightlineCockpit.h"
#include "Engine/World.h"
#include "Engine/Engine.h"
#include "Camera/CameraComponent.h"
#include "Components/SceneComponent.h"
#include "Dom/JsonObject.h"
#include "Sockets.h"
#include "SocketSubsystem.h"
#include <limits>

#if WITH_DEV_AUTOMATION_TESTS
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FFlightlineGaugeAutomation, "Flightline.Cockpit.GaugeCalibration", EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)
bool FFlightlineGaugeAutomation::RunTest(const FString& Parameters)
{
 const float MPH[]={0,52,58,100,140,160,180};
 const float Degrees[]={0,95.333333f,106.333333f,183.333333f,256.666667f,293.333333f,330};
 for(int32 I=0;I<UE_ARRAY_COUNT(MPH);++I)TestTrue(FString::Printf(TEXT("ASI %g MPH scale angle"),MPH[I]),FMath::IsNearlyEqual(UFlightlineCockpit::GaugeNeedleAngle(0,MPH[I]),Degrees[I],.001f));
 TestEqual(TEXT("ASI negative values stop at zero"),UFlightlineCockpit::GaugeNeedleAngle(0,-20),0.f);
 TestEqual(TEXT("ASI overrange stops at scale end"),UFlightlineCockpit::GaugeNeedleAngle(0,300),330.f);
 TestEqual(TEXT("Altimeter thousand-foot hand wrap"),UFlightlineCockpit::AltimeterHandAngle(1250,1000),90.f);
 TestEqual(TEXT("Altimeter ten-thousand-foot hand"),UFlightlineCockpit::AltimeterHandAngle(1250,10000),45.f);
 TestEqual(TEXT("Altimeter long-period hand"),UFlightlineCockpit::AltimeterHandAngle(25000,100000),90.f);
 TestEqual(TEXT("Altimeter invalid period rejected"),UFlightlineCockpit::AltimeterHandAngle(1000,0),0.f);
 TestEqual(TEXT("Heading north wraps 360 to zero"),UFlightlineCockpit::GaugeNeedleAngle(3,360),0.f);
 TestEqual(TEXT("Heading negative wraps clockwise"),UFlightlineCockpit::GaugeNeedleAngle(3,-10),350.f);
 TestEqual(TEXT("VSI zero points left"),UFlightlineCockpit::GaugeNeedleAngle(4,0),270.f);
 TestEqual(TEXT("VSI climb points to upper half"),UFlightlineCockpit::GaugeNeedleAngle(4,1000),337.5f);
 TestEqual(TEXT("VSI descent points to lower half"),UFlightlineCockpit::GaugeNeedleAngle(4,-1000),202.5f);
 TestEqual(TEXT("VSI positive range clamps"),UFlightlineCockpit::GaugeNeedleAngle(4,4000),405.f);
 TestEqual(TEXT("VSI negative range clamps"),UFlightlineCockpit::GaugeNeedleAngle(4,-4000),135.f);
 TestEqual(TEXT("Tachometer 1500 RPM middle"),UFlightlineCockpit::GaugeNeedleAngle(5,1500),0.f);
 TestTrue(TEXT("Tachometer 2700 RPM rated mark"),FMath::IsNearlyEqual(UFlightlineCockpit::GaugeNeedleAngle(5,2700),108.f,.001f));
 TestEqual(TEXT("Total fuel full 42 gallons"),UFlightlineCockpit::GaugeNeedleAngle(6,42),135.f);
 TestEqual(TEXT("Fuel empty"),UFlightlineCockpit::GaugeNeedleAngle(6,0),-135.f);
 TestEqual(TEXT("Flaps 20 degrees midscale"),UFlightlineCockpit::GaugeNeedleAngle(7,20),0.f);
 TestEqual(TEXT("Flaps 40 degrees endscale"),UFlightlineCockpit::GaugeNeedleAngle(7,40),135.f);
 TestEqual(TEXT("Trim centered"),UFlightlineCockpit::GaugeNeedleAngle(8,0),0.f);
 TestEqual(TEXT("Nonfinite ASI rejected"),UFlightlineCockpit::GaugeNeedleAngle(0,std::numeric_limits<float>::quiet_NaN()),0.f);
 return true;
}
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FFlightlinePawnAutomation, "Flightline.Pawn.TelemetryResetAndIndependentView", EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)
bool FFlightlinePawnAutomation::RunTest(const FString& Parameters)
{
 const UWorld::InitializationValues WorldOptions=UWorld::InitializationValues().AllowAudioPlayback(false).CreatePhysicsScene(false).CreateNavigation(false).CreateAISystem(false);
 UWorld* World=UWorld::CreateWorld(EWorldType::Game,false,NAME_None,nullptr,true,ERHIFeatureLevel::Num,&WorldOptions);
 GEngine->CreateNewWorldContext(EWorldType::Game).SetCurrentWorld(World);
 AFlightlinePawn* Pawn=World->SpawnActor<AFlightlinePawn>();
 if(!TestNotNull(TEXT("Real Unreal Pawn spawned"),Pawn)){World->DestroyWorld(false);GEngine->DestroyWorldContext(World);return false;}
 // No BeginPlay: this tests the real packet application path without a competing solver.
 Pawn->ResetAircraft(false);
 auto Packet=MakeShared<FJsonObject>();
 Packet->SetNumberField(TEXT("last_reset_id"),Pawn->ResetID);
 Packet->SetNumberField(TEXT("x"),12);Packet->SetNumberField(TEXT("y"),600);Packet->SetNumberField(TEXT("z"),-34);
 Packet->SetNumberField(TEXT("pitch"),FMath::DegreesToRadians(5.));Packet->SetNumberField(TEXT("yaw"),FMath::DegreesToRadians(-30.));Packet->SetNumberField(TEXT("roll"),FMath::DegreesToRadians(-15.));
 Packet->SetNumberField(TEXT("ias"),95);Packet->SetNumberField(TEXT("trim"),.17);Packet->SetNumberField(TEXT("throttle"),.61);
 Packet->SetNumberField(TEXT("vertical_speed"),2);Packet->SetNumberField(TEXT("rpm"),2400);Packet->SetNumberField(TEXT("fuel_gal"),37);Packet->SetNumberField(TEXT("flap_degrees"),20);
 Packet->SetStringField(TEXT("error"),TEXT(""));
 Pawn->ApplyTelemetry(Packet);
 TestTrue(TEXT("Matching reset acknowledgement readies flight"),Pawn->bReady);
 TestFalse(TEXT("Acknowledged reset no longer retransmitted"),Pawn->PendingReset.IsValid());
 TestTrue(TEXT("Solver trimmed throttle adopted"),FMath::IsNearlyEqual(Pawn->Throttle,.61f));
 TestTrue(TEXT("Solver pitch trim adopted"),FMath::IsNearlyEqual(Pawn->Trim,.17f));
 TestTrue(TEXT("East/up/south metres convert to Unreal north/east/up cm"),Pawn->GetActorLocation().Equals(FVector(3400,1200,60000),.01));
 TestTrue(TEXT("Right bank and heading conversion"),Pawn->GetActorRotation().Equals(FRotator(5,30,15),.001));
 TestTrue(TEXT("IAS knots converted to MPH"),FMath::IsNearlyEqual(Pawn->AirspeedMPH,109.324f,.01f));
 TestTrue(TEXT("MSL metres converted to feet"),FMath::IsNearlyEqual(Pawn->AltitudeFeet,1968.504f,.01f));
 TestTrue(TEXT("Vertical m/s converted to feet/min"),FMath::IsNearlyEqual(Pawn->VerticalSpeedFPM,393.7008f,.01f));
 const FTransform Aircraft=Pawn->GetActorTransform();
 Pawn->HeadMount->SetRelativeRotation(FRotator(30,90,0));
 TestTrue(TEXT("Moving head cannot change aircraft transform"),Pawn->GetActorTransform().Equals(Aircraft));
 TestFalse(TEXT("Camera avoids controller rotation coupling"),Pawn->Camera->bUsePawnControlRotation);
 Pawn->SetHeadLean(FVector(100,100,100));TestTrue(TEXT("Positive lean limits in centimetres"),Pawn->TargetLean.Equals(FVector(18,22,12)));
 Pawn->SetHeadLean(FVector(-100,-100,-100));TestTrue(TEXT("Negative lean limits in centimetres"),Pawn->TargetLean.Equals(FVector(-18,-22,-12)));
 Pawn->SetHeadLean(FVector(5,7,3));
 Pawn->SetHeadLean(FVector(std::numeric_limits<double>::quiet_NaN(),0,0));TestTrue(TEXT("Nonfinite lean request rejected"),Pawn->TargetLean.Equals(FVector(5,7,3)));
 Pawn->SetHeadLean(FVector(0,std::numeric_limits<double>::infinity(),0));TestTrue(TEXT("Infinite lean request rejected"),Pawn->TargetLean.Equals(FVector(5,7,3)));
 TestTrue(TEXT("Lean target cannot change aircraft transform"),Pawn->GetActorTransform().Equals(Aircraft));
 Pawn->TargetHeadYaw=100;Pawn->TargetHeadPitch=-20;Pawn->Camera->SetFieldOfView(40);Pawn->CenterHead();
 TestEqual(TEXT("Recenter yaw target"),Pawn->TargetHeadYaw,0.f);TestEqual(TEXT("Recenter pitch target"),Pawn->TargetHeadPitch,-10.f);TestEqual(TEXT("Recenter FOV"),Pawn->Camera->FieldOfView,85.f);
 TestTrue(TEXT("Recenter clears lean"),Pawn->TargetLean.IsZero());
 Pawn->AdjustZoom(-5);TestEqual(TEXT("Zoom in reduces FOV"),Pawn->Camera->FieldOfView,80.f);Pawn->AdjustZoom(10);TestEqual(TEXT("Zoom out widens FOV"),Pawn->Camera->FieldOfView,90.f);
 Pawn->AdjustZoom(1000);TestEqual(TEXT("Zoom out limit"),Pawn->Camera->FieldOfView,105.f);Pawn->AdjustZoom(-1000);TestEqual(TEXT("Zoom in limit"),Pawn->Camera->FieldOfView,40.f);
 Pawn->AdjustZoom(std::numeric_limits<float>::quiet_NaN());TestEqual(TEXT("Nonfinite zoom rejected"),Pawn->Camera->FieldOfView,40.f);Pawn->CenterHead();
 Pawn->Pause();TestFalse(TEXT("Ready paused aircraft can resume"),Pawn->bPaused);Pawn->Pause();TestTrue(TEXT("Ready aircraft can pause"),Pawn->bPaused);
 Pawn->bPaused=false;Pawn->bLooking=true;Pawn->Aileron=.5f;
 Pawn->ToggleMouseCapture();TestTrue(TEXT("Escape releases mouse"),Pawn->bMouseReleased);TestTrue(TEXT("Mouse release pauses flight"),Pawn->bPaused);TestFalse(TEXT("Mouse release cancels look"),Pawn->bLooking);TestEqual(TEXT("Mouse release clears aileron"),Pawn->Aileron,0.f);
 Pawn->Pause();TestFalse(TEXT("Free cursor permits keyboard flight resume"),Pawn->bPaused);Pawn->LookOn();TestTrue(TEXT("Right mouse starts look"),Pawn->bLooking);TestFalse(TEXT("Right mouse captures temporarily"),Pawn->bMouseReleased);
 Pawn->LookOff();TestTrue(TEXT("Right mouse release frees cursor"),Pawn->bMouseReleased);TestFalse(TEXT("Right mouse release preserves flying state"),Pawn->bPaused);
 Pawn->ToggleMouseCapture();TestTrue(TEXT("Escape always frees cursor"),Pawn->bMouseReleased);TestTrue(TEXT("Escape pauses flight"),Pawn->bPaused);
 Pawn->ToggleFreeLook();TestTrue(TEXT("Mouse toggle enables button-free look"),Pawn->bLooking);TestFalse(TEXT("Mouse toggle captures movement"),Pawn->bMouseReleased);
 Pawn->ToggleFreeLook();TestFalse(TEXT("Second toggle cancels look"),Pawn->bLooking);TestTrue(TEXT("Second toggle frees cursor"),Pawn->bMouseReleased);TestTrue(TEXT("Mouse mode preserves paused state"),Pawn->bPaused);
 TestTrue(TEXT("Mouse mode cannot alter aircraft transform"),Pawn->GetActorTransform().Equals(Aircraft));
 Pawn->bPaused=false;Pawn->bLooking=true;Pawn->Aileron=.4f;Pawn->Elevator=.3f;Pawn->Rudder=.2f;
 Pawn->ToggleWeatherMenu();
 TestTrue(TEXT("Weather menu opens and pauses flight"),Pawn->bWeatherMenuOpen&&Pawn->bPaused);
 TestTrue(TEXT("Weather editing releases cursor and cancels look"),Pawn->bMouseReleased&&!Pawn->bLooking);
 TestTrue(TEXT("Weather editing clears flight controls"),Pawn->Aileron==0&&Pawn->Elevator==0&&Pawn->Rudder==0);
 Pawn->Pause();Pawn->ToggleFreeLook();
 TestTrue(TEXT("Weather menu blocks flight resume and mouse recapture"),Pawn->bPaused&&Pawn->bMouseReleased&&!Pawn->bLooking);
 Pawn->ToggleWeatherMenu();
 TestTrue(TEXT("Closing weather menu keeps flight paused with free cursor"),!Pawn->bWeatherMenuOpen&&Pawn->bPaused&&Pawn->bMouseReleased);
 Pawn->Pause();TestFalse(TEXT("Flight can resume after weather menu closes"),Pawn->bPaused);Pawn->Pause();
 Pawn->ToggleCredits();Pawn->Pause();Pawn->LookOn();Pawn->ToggleWeatherMenu();
 TestTrue(TEXT("Credits pauses flight and blocks look or overlapping menus"),Pawn->bCreditsOpen&&Pawn->bPaused&&Pawn->bMouseReleased&&!Pawn->bLooking&&!Pawn->bWeatherMenuOpen);
 Pawn->EscapeOrPause();TestTrue(TEXT("Escape closes credits and leaves flight paused"),!Pawn->bCreditsOpen&&Pawn->bPaused);
 Packet->SetNumberField(TEXT("last_reset_id"),Pawn->ResetID-1);Packet->SetNumberField(TEXT("x"),900);Pawn->ApplyTelemetry(Packet);
 TestTrue(TEXT("Stale reset packet cannot teleport aircraft"),Pawn->GetActorTransform().Equals(Aircraft));
 Packet->SetNumberField(TEXT("last_reset_id"),Pawn->ResetID);Packet->SetNumberField(TEXT("x"),std::numeric_limits<double>::quiet_NaN());Pawn->ApplyTelemetry(Packet);
 TestFalse(TEXT("Nonfinite telemetry disables readiness"),Pawn->bReady);TestTrue(TEXT("Nonfinite telemetry pauses aircraft"),Pawn->bPaused);
 TestTrue(TEXT("Invalid telemetry preserves finite aircraft transform"),Pawn->GetActorTransform().Equals(Aircraft));
 Pawn->Pause();TestTrue(TEXT("Cannot resume when solver invalid"),Pawn->bPaused);
 Pawn->ResetAircraft(true);TestTrue(TEXT("Runway reset pauses before acknowledgement"),Pawn->bPaused);TestFalse(TEXT("Runway reset waits for solver"),Pawn->bReady);
 TestEqual(TEXT("Runway reset mode"),Pawn->PendingReset->GetStringField(TEXT("mode")),FString(TEXT("runway")));
 // Exercise the shipped portable child and real UDP from the actual Unreal Pawn.
 // Tick manually without a controller: user foreground/focus policy is tested separately.
 Pawn->StartDynamics();Pawn->ResetAircraft(false);
 const double Deadline=FPlatformTime::Seconds()+8;
 while(!Pawn->bReady && FPlatformTime::Seconds()<Deadline){Pawn->Tick(.01f);FPlatformProcess::Sleep(.01f);}
 TestTrue(TEXT("Actual Unreal Pawn receives live portable solver reset acknowledgement"),Pawn->bReady);
 if(Pawn->bReady){
  const FVector Start=Pawn->GetActorLocation();Pawn->Pause();
  for(int32 I=0;I<120;++I){Pawn->Tick(.01f);FPlatformProcess::Sleep(.01f);}
  TestTrue(TEXT("Actual Unreal Pawn remains ready during live flight"),Pawn->bReady);
  TestTrue(TEXT("Live solver moves aircraft after resume"),FVector::Distance(Start,Pawn->GetActorLocation())>2000);
  Pawn->Pause();
  for(int32 I=0;I<30;++I){Pawn->Tick(.01f);FPlatformProcess::Sleep(.01f);}
  const FVector PausedPosition=Pawn->GetActorLocation();
  for(int32 I=0;I<30;++I){Pawn->Tick(.01f);FPlatformProcess::Sleep(.01f);}
  TestTrue(TEXT("Live solver pause freezes position after queued packets drain"),Pawn->GetActorLocation().Equals(PausedPosition,.01));
 }
 auto Shutdown=MakeShared<FJsonObject>();Shutdown->SetStringField(TEXT("action"),TEXT("shutdown"));Pawn->Send(Shutdown);
 if(Pawn->Backend.IsValid()){
  const double ExitDeadline=FPlatformTime::Seconds()+2;
  while(FPlatformProcess::IsProcRunning(Pawn->Backend)&&FPlatformTime::Seconds()<ExitDeadline)FPlatformProcess::Sleep(.01f);
  TestFalse(TEXT("Actual Unreal child shuts down gracefully"),FPlatformProcess::IsProcRunning(Pawn->Backend));
  FPlatformProcess::CloseProc(Pawn->Backend);
 }
 if(Pawn->Socket){Pawn->Socket->Close();ISocketSubsystem::Get(PLATFORM_SOCKETSUBSYSTEM)->DestroySocket(Pawn->Socket);Pawn->Socket=nullptr;}
 Pawn->Destroy();World->DestroyWorld(false);GEngine->DestroyWorldContext(World);
 return true;
}
#endif





