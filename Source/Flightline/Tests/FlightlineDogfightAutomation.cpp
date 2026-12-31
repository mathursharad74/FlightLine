#include "FlightlineDogfight.h"
#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FFlightlineDuelTest,"Flightline.Combat.DogfightRules",EAutomationTestFlags::EditorContext|EAutomationTestFlags::EngineFilter)
bool FFlightlineDuelTest::RunTest(const FString&){
 using E=FFlightlineDuel::EPhase;
 TestTrue(TEXT("Fast round intersects moving opponent between frames"),FFlightlineDuel::SweptHit(FVector(0,0,0),FVector(10000,0,0),FVector(5000,-600,0),FVector(5000,600,0),200));
 TestFalse(TEXT("Off-axis shot misses"),FFlightlineDuel::SweptHit(FVector(0,0,0),FVector(10000,0,0),FVector(5000,800,0),FVector(5000,900,0),200));
 float Az=0,Range=0;
 TestTrue(TEXT("Nearby forward contact is detected at expected range and azimuth"),FFlightlineDuel::RadarDetects(FVector(86000,3400,2300),Az,Range)&&Range>.85f&&Range<.88f&&Az>2&&Az<3);
 TestFalse(TEXT("Radar cannot see behind the pilot"),FFlightlineDuel::RadarDetects(FVector(-20000,0,0),Az,Range));
 TestTrue(TEXT("Radar scope still shows an enemy behind, without making it lockable"),FFlightlineDuel::RadarScope(FVector(-86000,0,0),0,Az,Range)&&FMath::Abs(Az)>179&&Range>.85f);
 FVector Tail;FFlightlineDuel::FShot Fresh{FVector(700,0,0),FVector(103000,0,0),1.8f,false,50};
 TestFalse(TEXT("A freshly launched round has no backward tracer through the cockpit"),FFlightlineDuel::TracerSegment(Fresh,Tail));
 Fresh.Position.X=1650;Fresh.Distance=1000;TestTrue(TEXT("World tracer stays in front of the muzzle"),FFlightlineDuel::TracerSegment(Fresh,Tail)&&Tail.X>=950);
 TestEqual(TEXT("Radar zooms through the mid range"),FFlightlineDuel::SelectRadarScale(5,1.4f,true),2);
 TestEqual(TEXT("Radar zooms again for a close target"),FFlightlineDuel::SelectRadarScale(2,.78f,true),1);
 TestEqual(TEXT("Near threshold the scope holds its zoom"),FFlightlineDuel::SelectRadarScale(1,.9f,true),1);
 TestEqual(TEXT("The scope widens before a tracked target goes off scale"),FFlightlineDuel::SelectRadarScale(1,.99f,true),2);
 TestEqual(TEXT("A lost contact restores the wide scope"),FFlightlineDuel::SelectRadarScale(1,.6f,false),5);
 TestFalse(TEXT("Radar range is bounded"),FFlightlineDuel::RadarDetects(FVector(500001,0,0),Az,Range));
 TestFalse(TEXT("Radar elevation sector is bounded"),FFlightlineDuel::RadarDetects(FVector(40000,0,42000),Az,Range));
 FFlightlineDuel S;const FVector Pilot(0,0,150000),Forward=FVector::ForwardVector;
 S.Step(.02f,Pilot,Forward,true,15000);TestEqual(TEXT("Free flight cannot fire"),S.Ammo,240);
 S.StartWave(Pilot,Forward,1);const FVector Start=S.Enemy;S.Step(.02f,Pilot,Forward,false,15000);
 TestTrue(TEXT("Enemy advances without teleport"),FVector::Distance(Start,S.Enemy)>200&&FVector::Distance(Start,S.Enemy)<500);
 S.Enemy=Pilot+FVector(50000,0,40);S.Direction=-Forward;
 for(int I=0;I<120&&S.Phase==E::Engaged;++I)S.Step(.01f,Pilot,Forward,true,15000,FVector(15000,0,0));
 TestTrue(TEXT("Gun hits destroy the single opponent and win"),S.PlayerHits>=4&&S.Phase==E::Won);
 TestEqual(TEXT("Muzzle velocity is relative to the moving aircraft"),S.LastMuzzleSpeed,FFlightlineDuel::MuzzleSpeed);
 TestEqual(TEXT("Projectile inherits shooter velocity"),S.LastInheritedVelocity,FVector(15000,0,0));
 FFlightlineDuel::FShot Round{Pilot,Forward*FFlightlineDuel::MuzzleSpeed,1.8f,false};
 for(int I=0;I<120;++I)FFlightlineDuel::AdvanceRound(Round,1./120,FVector(0,2800,0),1.225);
 TestTrue(TEXT("One second of gravity drops the round"),Pilot.Z-Round.Position.Z>390&&Pilot.Z-Round.Position.Z<510);
 TestTrue(TEXT("Drag slows the round and wind drifts it sideways"),Round.Velocity.X<90000&&Round.Position.Y>150);
 const FVector Target=Pilot+FVector(80000,2500,1000),OwnV(16600,500,0),TargetV(14400,2200,0),Accel(0,1250,120),Wind(0,-800,0);
 const FVector Lead=FFlightlineDuel::LeadAim(Pilot,OwnV,Target,TargetV,Wind,1.06,Accel);
 FFlightlineDuel::FShot Aimed{FFlightlineDuel::Muzzle(Pilot,Lead),OwnV+Lead*FFlightlineDuel::MuzzleSpeed,1.8f,false};
 bool AimedHit=false;
 auto PositionAt=[&](double T){return Target+TargetV*T+Accel*(.5*T*T);};
 for(int I=0;I<216&&!AimedHit;++I){const FVector Old=Aimed.Position;FFlightlineDuel::AdvanceRound(Aimed,1./120,Wind,1.06);AimedHit=FFlightlineDuel::SweptHit(Old,Aimed.Position,PositionAt(I/120.),PositionAt((I+1)/120.),120);}
 TestTrue(TEXT("Lead cue solves intercept with target acceleration and crosswind"),AimedHit);
 S.StartWave(Pilot,Forward,1);S.Time=12;S.Enemy=Pilot+FVector(50000,0,0);S.Direction=-Forward;S.EnemyCooldown=0;
 S.Step(.02f,Pilot,Forward,false,15000);
 TestTrue(TEXT("An opponent in firing position actually fires back"),S.Shots.ContainsByPredicate([](const auto& Shot){return Shot.bHostile;}));
 S.StartWave(Pilot,Forward,1);S.PlayerHP=5;S.Shots.Add({Pilot-FVector(600,0,0),Forward*97000,.2f,true});S.Step(.02f,Pilot,Forward,false,15000);
 TestTrue(TEXT("Enemy fire can defeat the player"),S.Phase==E::Lost&&S.PlayerHP==0);
 return true;
}
#endif
