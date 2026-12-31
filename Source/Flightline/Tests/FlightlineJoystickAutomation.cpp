#include "FlightlineJoystick.h"
#include "Misc/AutomationTest.h"
#include <limits>
#if WITH_DEV_AUTOMATION_TESTS
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FFlightlineJoystickAutomation,"Flightline.Controls.JoystickMapping",EAutomationTestFlags::EditorContext|EAutomationTestFlags::EngineFilter)
bool FFlightlineJoystickAutomation::RunTest(const FString& Parameters)
{
 using M=FFlightlineJoystickMapping;
 for(int Mask=0;Mask<8;++Mask)TestEqual(TEXT("Automated pilot requires live benchmark AND unattended AND explicit opt-in"),M::UseAutomationPilot((Mask&1)!=0,(Mask&2)!=0,(Mask&4)!=0),Mask==7);
 TestEqual(TEXT("Factory midpoint is neutral"),M::Centered(32767.5,0,65535,32767.5),0.f);
 TestEqual(TEXT("Roll right positive"),M::Centered(65535,0,65535,32767.5),1.f);
 TestEqual(TEXT("Pitch back positive"),M::Centered(65535,0,65535,32767.5),1.f);
 TestEqual(TEXT("Twist left negative"),M::Centered(0,0,65535,32767.5),-1.f);
 TestEqual(TEXT("Asymmetric explicit center neutral"),M::Centered(35000,0,65535,35000),0.f);
 TestEqual(TEXT("Deadzone absorbs resting jitter"),M::Centered(.52,0,1,.5),0.f);
 TestTrue(TEXT("Deadzone rescaled continuously"),FMath::IsNearlyEqual(M::Centered(.75,0,1,.5),(.5f-.07f)/.93f,.00001f));
 TestEqual(TEXT("Raw bounded above"),M::Unit(80000,0,65535),1.f);
 TestEqual(TEXT("Raw bounded below"),M::Unit(-5,0,65535),0.f);
 TestEqual(TEXT("Invalid range safe"),M::Centered(0,1,1,1),0.f);
 TestEqual(TEXT("Nonfinite axis safe"),M::Centered(std::numeric_limits<double>::quiet_NaN(),0,1,.5),0.f);
 TestEqual(TEXT("Z low means full throttle"),1-M::Unit(0,0,65535),1.f);
 TestEqual(TEXT("Z high means idle"),1-M::Unit(65535,0,65535),0.f);
 FFlightlineJoystickSample S;S.bConnected=S.bSupported=true;S.AgeSeconds=.249;S.Roll=.7;S.Throttle=.8;S.Buttons=3;S.POV=9000;
 M::MakeSafe(S);TestTrue(TEXT("Fresh sample remains connected"),S.bConnected);TestEqual(TEXT("Fresh buttons retained"),S.Buttons,3u);
 S.AgeSeconds=.251;M::MakeSafe(S);TestFalse(TEXT("Stale disconnected"),S.bConnected);TestEqual(TEXT("Stale throttle cleared"),S.Throttle,0.f);TestEqual(TEXT("Stale buttons cleared"),S.Buttons,0u);TestEqual(TEXT("Stale hat cleared"),S.POV,-1);
 S.bConnected=true;S.bSupported=false;S.AgeSeconds=0;S.Yaw=1;M::MakeSafe(S);TestEqual(TEXT("Unsupported input cannot steer"),S.Yaw,0.f);
 return true;
}
#endif
