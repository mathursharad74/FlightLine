#if WITH_DEV_AUTOMATION_TESTS
#include "Misc/AutomationTest.h"
#include "FlightlineMountainNavigation.h"
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FFlightlineMountainNavigationTest,TEXT("Flightline.Navigation.MountWashington"),EAutomationTestFlags::EditorContext|EAutomationTestFlags::EngineFilter)
bool FFlightlineMountainNavigationTest::RunTest(const FString&){
 FVector2D P;FlightlineGeo::Project(FlightlineGeo::Lat0,FlightlineGeo::Lon0,P);const FVector Boston(P.Y*100,P.X*100,152400);
 const auto S=FlightlineMountainNavigation::Evaluate(Boston,20);TestTrue(TEXT("Boston reference valid"),S.Valid);TestTrue(TEXT("Independent PROJ WGS84 distance agrees within0.02NM"),FMath::Abs(S.RangeNM-115.8561872)<.02);TestTrue(TEXT("Northbound summit bearing near354true"),S.Bearing>353&&S.Bearing<355);TestTrue(TEXT("Heading020 turns left across north"),S.Turn< -25&&S.Turn> -28);TestTrue(TEXT("On-course instruction"),FlightlineMountainNavigation::Instruction(FlightlineMountainNavigation::Evaluate(Boston,S.Bearing))==TEXT("ON COURSE"));
 const auto Right=FlightlineMountainNavigation::Evaluate(Boston,330);TestTrue(TEXT("Heading330 turns right across north"),Right.Turn>20&&Right.Turn<30);
 FVector2D Summit;FlightlineGeo::Project(FlightlineMountainNavigation::Latitude,FlightlineMountainNavigation::Longitude,Summit);const auto Near=FlightlineMountainNavigation::Evaluate(FVector(Summit.Y*100,Summit.X*100,220000),0);TestTrue(TEXT("Summit proximity"),Near.Valid&&Near.Near&&Near.RangeNM<.001);
 TestFalse(TEXT("Nonfinite heading rejected"),FlightlineMountainNavigation::Evaluate(Boston,NAN).Valid);TestFalse(TEXT("Nonfinite position rejected"),FlightlineMountainNavigation::Evaluate(FVector(NAN,0,0),0).Valid);
 TestTrue(TEXT("Behind-right cue stays right"),FlightlineMountainNavigation::EdgeDirection(FVector(-10,4,0)).X>0);TestTrue(TEXT("Behind-left cue stays left"),FlightlineMountainNavigation::EdgeDirection(FVector(-10,-4,0)).X<0);TestTrue(TEXT("Nearly centered behind and above still commands horizontal turn"),FlightlineMountainNavigation::EdgeDirection(FVector(-10000,0,50)).X>.99);TestTrue(TEXT("Above cue points up"),FlightlineMountainNavigation::EdgeDirection(FVector(1,0,10)).Y<0);TestTrue(TEXT("Directly behind has deterministic turn cue"),FlightlineMountainNavigation::EdgeDirection(FVector(-10,0,0)).Equals(FVector2D(1,0)));
 return true;
}
#endif

// Aggregate new route fixtures through the established test translation unit.
#include "FlightlineDestinationGuideAutomation.inl"

#include "FlightlineCloudAutomation.inl"
