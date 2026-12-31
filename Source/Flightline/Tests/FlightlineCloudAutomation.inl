#include "FlightlineCloudScenery.h"
#if WITH_DEV_AUTOMATION_TESTS
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FFlightlineCloudRules,TEXT("Flightline.Scenery.CloudCacheContract"),EAutomationTestFlags::EditorContext|EAutomationTestFlags::EngineFilter)
bool FFlightlineCloudRules::RunTest(const FString&){
 FlightlineCloud::FFrameBudget Frames;TestTrue(TEXT("First cloud scene commit admitted"),Frames.Admit(1));TestFalse(TEXT("Second heavy cloud commit deferred in same frame"),Frames.Admit(1));TestTrue(TEXT("Next frame permits progress"),Frames.Admit(2));
 FlightlineCloud::FFrameBudget Lanes;TestTrue(TEXT("Terrain lane progresses on even frame"),Lanes.AdmitLane(2,0));TestFalse(TEXT("City cannot add a second commit"),Lanes.AdmitLane(2,1));TestFalse(TEXT("Terrain cannot starve city on odd frame"),Lanes.AdmitLane(3,0));TestTrue(TEXT("City lane guaranteed progress on odd frame"),Lanes.AdmitLane(3,1));
 TestTrue(TEXT("Entire5GB budget includes core/cache/partial/incoming"),FlightlineCloud::FitsBudget(1500000000LL,2500000000LL,500000000LL,500000000LL));
 TestFalse(TEXT("One byte over budget rejected"),FlightlineCloud::FitsBudget(1500000000LL,2500000000LL,500000000LL,500000001LL));
 TestFalse(TEXT("Negative accounting rejected"),FlightlineCloud::FitsBudget(-1,0,0,0));TestFalse(TEXT("Overflow-sized request rejected"),FlightlineCloud::FitsBudget(MAX_int64,1,1,1));
 FString Out;const FString Root=FPaths::ConvertRelativePathToFull(FPaths::ProjectDir());
 TestTrue(TEXT("Only project scenery paths map to cache"),FlightlineCloud::RelativePath(Root/TEXT("SceneryRuntime/Northeast/test.f32"),Root,Out));TestEqual(TEXT("Normalized request has no absolute prefix"),Out,FString(TEXT("SceneryRuntime/Northeast/test.f32")));
 TestFalse(TEXT("Sibling directory cannot escape root"),FlightlineCloud::RelativePath(Root+TEXT("-other/SceneryRuntime/test.f32"),Root,Out));TestFalse(TEXT("Controls never treated as evictable scenery"),FlightlineCloud::RelativePath(Root/TEXT("Saved/Controls/test.txt"),Root,Out));
 if(!FlightlineCloud::Enabled())TestTrue(TEXT("Offline readiness bypass never waits for cache service"),FlightlineCloud::Ready({TEXT("SceneryRuntime/nonexistent-cloud-file")}));
 return true;
}
#endif
