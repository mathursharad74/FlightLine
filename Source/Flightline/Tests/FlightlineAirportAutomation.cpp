#if WITH_DEV_AUTOMATION_TESTS
#include "Misc/AutomationTest.h"
#include "FlightlineAirports.h"
#include "FlightlineCityScenery.h"
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FFlightlineAirportRules,"Flightline.World.RegionalAirports",EAutomationTestFlags::EditorContext|EAutomationTestFlags::EngineFilter)
bool FFlightlineAirportRules::RunTest(const FString&){
 auto* A=NewObject<UFlightlineAirports>();
 TestTrue(TEXT("Airport catalogue loads complete source dataset"),A->IsReady());
 TestTrue(TEXT("Expanded catalogue contains thousands of active facilities"),A->Airports.Num()>2900);
 TSet<FString> Ids,Regions;int32 Runways=0,SourceLit=0;
 for(const auto& P:A->Airports){TestFalse(TEXT("Closed facilities excluded"),P.Type==TEXT("closed")||P.Type==TEXT("closed_airport"));TestFalse(TEXT("Unique airport identifiers"),Ids.Contains(P.Ident));Ids.Add(P.Ident);Regions.Add(P.Region);TestTrue(TEXT("Every locator has finite source or measured elevation"),P.HaveZ&&FMath::IsFinite(P.Z));for(const auto& R:P.Runways){++Runways;SourceLit+=R.Lighted;TestTrue(TEXT("Runway endpoints separated"),(R.B-R.A).Size()>=5);}}
 for(const TCHAR* Region:{TEXT("US-MA"),TEXT("US-NY"),TEXT("US-VT"),TEXT("US-CT"),TEXT("US-RI"),TEXT("US-NH"),TEXT("US-MI"),TEXT("CA-QC"),TEXT("CA-ON")})TestTrue(Region,Regions.Contains(Region));
 TestTrue(TEXT("Source lighting is represented but not applied to every strip"),SourceLit>0&&SourceLit<Runways);
 TestTrue(TEXT("20-mile locator has a bounded visible angular size"),FMath::IsNearlyEqual(UFlightlineAirports::LocatorDiameterM(32186.88f),112.65408f,.01f));
 A->ToggleLocators();TestFalse(TEXT("F4 can disable artificial locator assistance"),A->LocatorsEnabled());
 A->ToggleLocators();TestTrue(TEXT("F4 can restore assistance"),A->LocatorsEnabled());
 return true;
}
#endif
