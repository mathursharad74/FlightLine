#include "FlightlinePawn.h"
#include "Misc/AutomationTest.h"
#if WITH_DEV_AUTOMATION_TESTS
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FFlightlineTownSearch,"Flightline.Scenery.TownSearch",EAutomationTestFlags::EditorContext|EAutomationTestFlags::EngineFilter)
bool FFlightlineTownSearch::RunTest(const FString&)
{
 auto* Pawn=GetMutableDefault<AFlightlinePawn>();const auto Saved=Pawn->CityChoices;const auto SavedFiltered=Pawn->FilteredCityChoices;const auto Selected=Pawn->SelectedCityChoice;
 Pawn->CityChoices.Reset();
 for(const TCHAR* Text:{TEXT("MA / East Lexington"),TEXT("MA / Lexington"),TEXT("NY / Lexington"),TEXT("NY / Lexington Manor"),TEXT("QC / Gaspe"),TEXT("ON / Toronto"),TEXT("MI / Detroit"),TEXT("ON / CYYZ Toronto Pearson")}){auto Choice=MakeShared<FFlightlineCityChoice>();Choice->Label=Choice->Search=Text;Pawn->CityChoices.Add(Choice);}
 Pawn->FilterCityChoices(TEXT("lexington ma"));TestEqual(TEXT("State and name terms filter independently of case/order"),Pawn->FilteredCityChoices.Num(),2);TestEqual(TEXT("Correct jurisdiction selected"),Pawn->SelectedCityChoice->Label,FString(TEXT("MA / Lexington")));
 Pawn->FilterCityChoices(TEXT("ON"));TestEqual(TEXT("Ontario code does not match letters within names"),Pawn->FilteredCityChoices.Num(),2);
 Pawn->FilterCityChoices(TEXT("MI Detroit"));TestEqual(TEXT("Michigan state filter"),Pawn->FilteredCityChoices.Num(),1);
 Pawn->FilterCityChoices(TEXT("CYYZ"));TestEqual(TEXT("Airport identifier searchable"),Pawn->FilteredCityChoices.Num(),1);
 Pawn->FilterCityChoices(TEXT("nonexistent settlement"));TestEqual(TEXT("No stale matching option"),Pawn->FilteredCityChoices.Num(),0);TestFalse(TEXT("Empty search cannot travel to stale selection"),Pawn->SelectedCityChoice.IsValid());
 Pawn->FilterCityChoices(TEXT("  "));TestEqual(TEXT("Clearing search restores inventory"),Pawn->FilteredCityChoices.Num(),8);
 Pawn->CityChoices=Saved;Pawn->FilteredCityChoices=SavedFiltered;Pawn->SelectedCityChoice=Selected;return true;
}
#endif
