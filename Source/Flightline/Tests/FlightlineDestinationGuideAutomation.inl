#if WITH_DEV_AUTOMATION_TESTS
#include "Misc/AutomationTest.h"
#include "FlightlineRouteGuides.h"
#include "FlightlineGeodesy.h"
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FFlightlineDestinationGuideTest,TEXT("Flightline.Navigation.DestinationGuides"),EAutomationTestFlags::EditorContext|EAutomationTestFlags::EngineFilter)
bool FFlightlineDestinationGuideTest::RunTest(const FString&){
 for(int D=0;D<3;++D){auto R=UFlightlineRouteGuides::BuildRoute(D);TestTrue(TEXT("Finite bounded route"),R.Num()>2&&R.Num()<160);if(R.Num()<2)continue;double Lat,Lon;FlightlineGeo::Unproject(R.Last().Center.Y/100,R.Last().Center.X/100,Lat,Lon);const auto End=UFlightlineRouteGuides::Endpoint(D);TestTrue(TEXT("Correct destination endpoint"),FMath::Abs(Lat-End.X)<1e-7&&FMath::Abs(Lon-End.Y)<1e-7);for(int I=0;I<R.Num();++I){TestEqual(TEXT("Cruise gates stay5000ftMSL"),R[I].Center.Z,152400.);if(I)TestTrue(TEXT("At most2NMbetween gates"),FVector::Dist(R[I].Center,R[I-1].Center)<=370401.);}TestTrue(TEXT("Arrival ground distance zero independent of altitude"),UFlightlineRouteGuides::DestinationRangeNM(D,R.Last().Center+FVector(0,0,100000))<.0001);TestTrue(TEXT("Destination differs from next gate distance at origin"),UFlightlineRouteGuides::DestinationRangeNM(D,R[0].Center)>100);}
 auto JFK=UFlightlineRouteGuides::BuildRoute(1);double Bearing=0;const double Range=UFlightlineRouteGuides::DestinationRangeNM(1,JFK[0].Center,&Bearing);TestTrue(TEXT("Logan toJFK about162NM"),Range>160&&Range<165);TestTrue(TEXT("True bearing southwest"),Bearing>225&&Bearing<235);TestEqual(TEXT("JFK label distinct"),FString(UFlightlineRouteGuides::DestinationName(1)),FString(TEXT("JFK / KJFK")));TestTrue(TEXT("Nonfinite positions rejected"),UFlightlineRouteGuides::DestinationRangeNM(0,FVector(NAN,0,0))<0);return true;
}
#endif
