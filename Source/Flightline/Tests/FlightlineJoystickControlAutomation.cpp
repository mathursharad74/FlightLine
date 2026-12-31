#include "FlightlinePawn.h"
#include "FlightlineJoystick.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "Misc/AutomationTest.h"
#include "Components/InputComponent.h"
#include <limits>
#if WITH_DEV_AUTOMATION_TESTS
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FFlightlineJoystickControlAutomation,TEXT("Flightline.Input.JoystickControlSafety"),EAutomationTestFlags::EditorContext|EAutomationTestFlags::EngineFilter)
bool FFlightlineJoystickControlAutomation::RunTest(const FString&){
 TestEqual(TEXT("Released stick remains neutral with full throw gain"),FFlightlineJoystickMapping::FullThrowCommand(0),0.f);
 for(float Key:{-1.f,0.f,1.f}){TestEqual(TEXT("Keyboard cannot override a centered connected joystick"),FFlightlineJoystickMapping::PrimaryAxis(true,true,0,Key),0.f);TestEqual(TEXT("Stick owns axis even with opposite key held"),FFlightlineJoystickMapping::PrimaryAxis(true,true,.6f,Key),.6f);TestEqual(TEXT("Keyboard fallback retained when disconnected"),FFlightlineJoystickMapping::PrimaryAxis(false,true,.6f,Key),Key);TestEqual(TEXT("Menu/focus gating produces neutral command"),FFlightlineJoystickMapping::PrimaryAxis(true,false,.6f,Key),0.f);}
 TestEqual(TEXT("Two-thirds positive travel commands maximum"),FFlightlineJoystickMapping::FullThrowCommand(.67f),1.f);
 TestEqual(TEXT("Two-thirds negative travel commands maximum"),FFlightlineJoystickMapping::FullThrowCommand(-.67f),-1.f);

 const auto Options=UWorld::InitializationValues().AllowAudioPlayback(false).CreatePhysicsScene(false).CreateNavigation(false).CreateAISystem(false);
 auto* World=UWorld::CreateWorld(EWorldType::Game,false,NAME_None,nullptr,true,ERHIFeatureLevel::Num,&Options);if(!World)return false;
 GEngine->CreateNewWorldContext(EWorldType::Game).SetCurrentWorld(World);auto* P=World->SpawnActor<AFlightlinePawn>();
 FFlightlineJoystickSample S;S.bConnected=S.bSupported=true;S.AgeSeconds=0;S.ConnectionId=1;S.DeviceId=0;S.VendorId=0x046d;S.ProductId=0xc215;S.Name=TEXT("Test Extreme 3D Pro");S.Throttle=.15f;S.Buttons=2;
 P->bReady=true;P->bPaused=true;P->Throttle=.65f;P->ApplyJoystickSample(S,.05f,true,nullptr);
 TestTrue(TEXT("Held connection button does not unexpectedly unpause"),P->bPaused);
 S.Buttons=0;P->bPaused=false;P->ApplyJoystickSample(S,.05f,true,nullptr);
 TestEqual(TEXT("Connecting idle lever cannot cut trimmed cruise power"),P->Throttle,.65f);
 S.Throttle=.5f;P->ApplyJoystickSample(S,.05f,true,nullptr);TestTrue(TEXT("Moving lever explicitly takes throttle control"),P->bJoystickThrottleArmed);TestEqual(TEXT("Lever drives power"),P->Throttle,.5f);
 S.Roll=.6f;S.Pitch=.4f;S.Yaw=-.7f;S.Buttons=1;S.POV=9000;P->ApplyJoystickSample(S,.05f,true,nullptr);
 TestTrue(TEXT("Actual input mixing preserves axis signs"),P->JoystickAxes.Equals(FVector(.9,.6,-.7),.001));TestTrue(TEXT("Trigger applies brakes"),P->bJoystickBrakes);TestTrue(TEXT("Right hat looks right"),P->TargetHeadYaw>0);
 P->ApplyJoystickSample(S,.05f,false,nullptr);TestTrue(TEXT("Unfocused stick cannot inject axes or brakes"),P->JoystickAxes.IsZero()&&!P->bJoystickBrakes);
 P->bWeatherMenuOpen=true;S.Buttons=4;P->ApplyJoystickSample(S,.05f,true,nullptr);TestEqual(TEXT("Weather menu blocks joystick flaps"),P->Flaps,0.f);
 P->bWeatherMenuOpen=false;P->ApplyJoystickSample(S,.05f,true,nullptr);TestEqual(TEXT("Menu button press is not replayed after close"),P->Flaps,0.f);
 S.Buttons=0;P->ApplyJoystickSample(S,.05f,true,nullptr);S.Buttons=4;P->ApplyJoystickSample(S,.05f,true,nullptr);TestEqual(TEXT("Button3 extends one flap detent"),P->Flaps,.25f);
 P->ApplyJoystickSample(S,.05f,true,nullptr);TestEqual(TEXT("Held flap button does not repeat"),P->Flaps,.25f);
 S.Buttons=8;P->ApplyJoystickSample(S,.05f,true,nullptr);TestEqual(TEXT("Button4 retracts one detent"),P->Flaps,0.f);
 S.bConnected=false;P->ApplyJoystickSample(S,.05f,true,nullptr);TestTrue(TEXT("Unplugging pauses flight and clears controls"),P->bPaused&&P->JoystickAxes.IsZero()&&!P->bJoystickBrakes);
 S.bConnected=true;S.ConnectionId=2;S.Buttons=4;P->ApplyJoystickSample(S,.05f,true,nullptr);TestEqual(TEXT("Reconnect cannot replay held buttons"),P->Flaps,0.f);TestFalse(TEXT("Reconnect disarms throttle"),P->bJoystickThrottleArmed);
 S.AgeSeconds=.5;P->ApplyJoystickSample(S,.05f,true,nullptr);TestFalse(TEXT("Stale USB sample is rejected"),P->bJoystickConnected);
 S.AgeSeconds=0;S.Roll=std::numeric_limits<float>::quiet_NaN();P->ApplyJoystickSample(S,.05f,true,nullptr);TestFalse(TEXT("Nonfinite sample is rejected"),P->bJoystickConnected);
 P->Destroy();World->DestroyWorld(false);GEngine->DestroyWorldContext(World);return true;
}
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FFlightlineGearFlapAutomation,TEXT("Flightline.Input.GearFlapBindings"),EAutomationTestFlags::EditorContext|EAutomationTestFlags::EngineFilter)
bool FFlightlineGearFlapAutomation::RunTest(const FString&){
 const auto Options=UWorld::InitializationValues().AllowAudioPlayback(false).CreatePhysicsScene(false).CreateNavigation(false).CreateAISystem(false);
 auto* World=UWorld::CreateWorld(EWorldType::Game,false,NAME_None,nullptr,true,ERHIFeatureLevel::Num,&Options);if(!World)return false;
 GEngine->CreateNewWorldContext(EWorldType::Game).SetCurrentWorld(World);auto* P=World->SpawnActor<AFlightlinePawn>();auto* Input=NewObject<UInputComponent>(P);P->SetupPlayerInputComponent(Input);
 auto Press=[&](FKey Key,bool Shift=false){int Count=0;for(const auto& B:Input->KeyBindings)if(B.Chord.Key==Key&&B.Chord.bShift==Shift&&B.KeyEvent==IE_Pressed){B.KeyDelegate.Execute(Key);++Count;}TestEqual(TEXT("Exactly one pressed binding"),Count,1);};
 P->Gear=0;P->SpeedBrake=.5f;Press(EKeys::G);TestEqual(TEXT("G lowers gear"),P->Gear,1.f);Press(EKeys::G);TestEqual(TEXT("G raises gear"),P->Gear,0.f);
 for(float Expected:{.25f,.5f,.75f,1.f,0.f}){Press(EKeys::F);TestEqual(TEXT("F cycles actual flap command detents and wraps"),P->Flaps,Expected);TestEqual(TEXT("Flaps do not change speed brake"),P->SpeedBrake,.5f);}
 TestTrue(TEXT("Explicit flap action enables manual TEF assistance"),P->bManualFlaps);Press(EKeys::F,true);TestEqual(TEXT("Shift+F does not extend from retracted"),P->Flaps,0.f);Press(EKeys::F);Press(EKeys::F,true);TestEqual(TEXT("Explicit Shift+F binding retracts one detent"),P->Flaps,0.f);P->AdjustFlaps(1);const float Flaps=P->Flaps;Press(EKeys::B);TestEqual(TEXT("B does not change flaps"),P->Flaps,Flaps);
 int Repeats=0;for(const auto& B:Input->KeyBindings)if((B.Chord.Key==EKeys::F||B.Chord.Key==EKeys::G)&&B.KeyEvent==IE_Repeat)++Repeats;TestEqual(TEXT("Held key repeat cannot cycle gear/flaps"),Repeats,0);
 P->bWeatherMenuOpen=true;const float Gear=P->Gear;Press(EKeys::G);Press(EKeys::F);TestEqual(TEXT("Menu blocks gear"),P->Gear,Gear);TestEqual(TEXT("Menu blocks flap command"),P->Flaps,Flaps);P->bWeatherMenuOpen=false;
 P->AdjustFlaps(-1);TestEqual(TEXT("One retract step"),P->Flaps,0.f);P->AdjustFlaps(-1);TestEqual(TEXT("Joystick retract clamps at zero"),P->Flaps,0.f);
 P->ResetAircraft(false);TestFalse(TEXT("Reset restores automatic trailing-edge schedule"),P->bManualFlaps);TestEqual(TEXT("Reset clears manual flap target"),P->Flaps,0.f);
 P->Destroy();World->DestroyWorld(false);GEngine->DestroyWorldContext(World);return true;
}
#endif
