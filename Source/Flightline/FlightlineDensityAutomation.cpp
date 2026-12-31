#include "FlightlineCityScenery.h"
#include "Misc/AutomationTest.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#if WITH_DEV_AUTOMATION_TESTS
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FFlightlineDensityBudgetTest,"Flightline.Scenery.DensityBudget",EAutomationTestFlags::EditorContext|EAutomationTestFlags::EngineFilter)
bool FFlightlineDensityBudgetTest::RunTest(const FString&){
 FFlightlineDensityBudget B;B.Reset(false,0);
 B.Observe(20,16,0,false);TestEqual(TEXT("20ms workload cannot grow desktop density"),B.Level,0);TestTrue(TEXT("Desktop work reserves60Hz headroom"),B.BudgetMs<=13.5);B.Reset(false,0);
 B.Observe(20,10,0,false);TestEqual(TEXT("Initial calibration retains baseline"),B.Level,0);
 B.Observe(20,16,100,false);TestEqual(TEXT("Loading cannot trigger optional growth"),B.Level,0);
 B.Observe(10,20,0,false);TestEqual(TEXT("Measured headroom permits one step"),B.Level,1);
 B.Observe(9.5,21,0,false);TestEqual(TEXT("Growth hysteresis prevents rapid rebuilds"),B.Level,1);
 B.Observe(30,22,0,false);TestEqual(TEXT("Load immediately retreats during growth cooldown"),B.Level,0);
 B.Observe(10,100,0,false);TestEqual(TEXT("Rejected density is not repeatedly retried in same region"),B.Level,0);
 B.Observe(8.5,130,0,false);TestEqual(TEXT("Substantial sustained spare capacity allows recovery"),B.Level,1);
 B.Observe(8.5,131,0,false);TestEqual(TEXT("Recovery retains growth cooldown"),B.Level,1);
 B.Reset(false,0);for(int I=0;I<10;++I)B.Observe(10,16+I*17,0,false);TestEqual(TEXT("Four-step density ceiling"),B.Level,4);
 B.Observe(20,200,0,true);TestEqual(TEXT("Stereo switch resets desktop density"),B.Level,0);
 B.Observe(14,220,0,true);TestEqual(TEXT("Missed VR cadence never increases optional work"),B.Level,0);
 TestTrue(TEXT("Stereo budget capped conservatively"),B.BudgetMs<=10.5);
 TestEqual(TEXT("Baseline radius unchanged"),FFlightlineDensityBudget::Radius(0),5000.);
 TestEqual(TEXT("Maximum optional ring bounded"),FFlightlineDensityBudget::Radius(99),14000.);
 return true;
}
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FFlightlineDensityRules,"Flightline.Scenery.DensityMappedProxy",EAutomationTestFlags::EditorContext|EAutomationTestFlags::EngineFilter)
bool FFlightlineDensityRules::RunTest(const FString&){
 // Original synthetic L-shaped source fixture, never shipped as scenery.
 TArray<uint8> Bytes;Bytes.Append(reinterpret_cast<const uint8*>("FLCITY2\0"),8);
 auto Put=[&](auto V){Bytes.Append(reinterpret_cast<const uint8*>(&V),sizeof(V));};Put(uint32(1));Put(uint64(1));
 const float Fields[]={500,500,20,7,0,39,8,8,0,.5f,0};for(float V:Fields)Put(V);
 for(int I=0;I<4;++I)Put(uint8(0));Put(uint32(6));Put(uint32(1));Put(uint32(12));
 const FVector2D Points[]={{0,0},{8,0},{8,3},{3,3},{3,8},{0,8}};for(auto P:Points){Put(float(P.X));Put(float(P.Y));}Put(uint32(6));for(uint32 I:{0,1,3,1,2,3,0,3,5,3,4,5})Put(I);
 const FString File=FPaths::ProjectSavedDir()/TEXT("Validation/density-L-fixture.bin");FFileHelper::SaveArrayToFile(Bytes,*File);
 UFlightlineCityScenery::FEntry E;E.Key={0,0};E.File=File;E.Count=1;
 auto Near=UFlightlineCityScenery::Prepare(E,0,{}),Old=UFlightlineCityScenery::Prepare(E,1,{}),Extra=UFlightlineCityScenery::Prepare(E,4,{});
 TestTrue(TEXT("Fixture parses at every LOD"),Near->Valid&&Old->Valid&&Extra->Valid);
 TestTrue(TEXT("Nearby L footprint remains polygonal"),Near->Meshes.Num()>0&&Near->Instances.IsEmpty());
 TestEqual(TEXT("Baseline distant small house absent"),Old->Buildings,0);
 TestEqual(TEXT("Optional ring adds mapped record"),Extra->ExtraBuildings,1);
 TestTrue(TEXT("Distant record uses instances, not extra polygon components"),Extra->Instances.Num()>0&&Extra->Meshes.IsEmpty());
 const auto& T=Extra->Instances[0].Poses[0];TestTrue(TEXT("Proxy bounds and mapped placement remain finite"),T.GetLocation().Equals(FVector(50400,50400,2325),.1)&&T.GetScale3D().Equals(FVector(8,8,7.5),.01));
 Bytes.Reset();Bytes.Append(reinterpret_cast<const uint8*>("FLCITY2\0"),8);Put(uint32(1));Put(uint64(2));for(int I=0;I<11;++I)Put(I==5?84.f:Fields[I]);for(int I=0;I<4;++I)Put(uint8(0));Put(uint32(8));Put(uint32(2));Put(uint32(24));
 const FVector2D Hole[]={{-5,-5},{5,-5},{5,5},{-5,5},{-2,-2},{-2,2},{2,2},{2,-2}};for(auto P:Hole){Put(float(P.X));Put(float(P.Y));}Put(uint32(4));Put(uint32(8));for(uint32 I:{0,1,7,0,7,4,1,2,6,1,6,7,2,3,5,2,5,6,3,0,4,3,4,5})Put(I);FFileHelper::SaveArrayToFile(Bytes,*File);
 auto NearHole=UFlightlineCityScenery::Prepare(E,0,{}),DistantHole=UFlightlineCityScenery::Prepare(E,4,{});
 TestTrue(TEXT("Courtyard fixtures valid"),NearHole->Valid&&DistantHole->Valid);
 TestTrue(TEXT("Nearby courtyard stays polygonal"),NearHole->Buildings==1&&NearHole->Instances.IsEmpty()&&NearHole->Meshes.Num()>0);
 TestEqual(TEXT("Distant optional proxy never fills a courtyard"),DistantHole->Buildings,0);
 return true;
}
#endif
