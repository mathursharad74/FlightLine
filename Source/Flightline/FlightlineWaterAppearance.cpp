#include "FlightlineWaterAppearance.h"
#include "FlightlinePawn.h"
#include "Materials/MaterialParameterCollection.h"
#include "Materials/MaterialParameterCollectionInstance.h"
#include "Components/DirectionalLightComponent.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"

UFlightlineWaterAppearance::UFlightlineWaterAppearance(){PrimaryComponentTick.bCanEverTick=true;PrimaryComponentTick.TickGroup=TG_PostUpdateWork;}
FLinearColor UFlightlineWaterAppearance::WindVector(float Knots,float From,float Clouds){
 Knots=FMath::IsFinite(Knots)?FMath::Clamp(Knots,0.f,100.f):0;
 From=FMath::IsFinite(From)?FMath::Fmod(From,360.f):0;
 Clouds=FMath::IsFinite(Clouds)?FMath::Clamp(Clouds,0.f,1.f):0;
 const float Angle=FMath::DegreesToRadians(From);
 return FLinearColor(Knots*.514444f,-FMath::Cos(Angle),-FMath::Sin(Angle),Clouds);
}
double UFlightlineWaterAppearance::AdvanceClock(double C,float Dt,bool Paused){return (FMath::IsFinite(C)?C:0)+(!Paused&&FMath::IsFinite(Dt)?FMath::Clamp(Dt,0.f,.1f):0);}
void UFlightlineWaterAppearance::BeginPlay(){
 Super::BeginPlay();AddTickPrerequisiteActor(GetOwner());
 Collection=LoadObject<UMaterialParameterCollection>(nullptr,TEXT("/Game/Flightline/Materials/MPC_Water.MPC_Water"),nullptr,LOAD_NoWarn);
 AllowDiagnostic=FParse::Param(FCommandLine::Get(),TEXT("unattended"))&&FParse::Param(FCommandLine::Get(),TEXT("FlightlineWaterQA"));
 for(TActorIterator<AActor> It(GetWorld());It&&!Sun;++It){TArray<UDirectionalLightComponent*> Found;It->GetComponents(Found);if(Found.Num())Sun=Found[0];}
 UE_LOG(LogTemp,Log,TEXT("WATER_APPEARANCE ready=%d reflection=filtered_HDR_sky_and_scene_sun dynamic_object_reflections=0 paused_freeze=1"),Collection!=nullptr);
}
void UFlightlineWaterAppearance::TickComponent(float Dt,ELevelTick Type,FActorComponentTickFunction* F){
 Super::TickComponent(Dt,Type,F);auto* P=Cast<AFlightlinePawn>(GetOwner());if(!P||!Collection)return;
 auto* Instance=GetWorld()->GetParameterCollectionInstance(Collection);if(!Instance)return;
 Clock=AdvanceClock(Clock,Dt,P->bPaused&&!DiagnosticAnimation);
 const auto Wind=WindVector(P->WindSpeedKts,P->WindFromDegrees,P->CloudLevel);
 // Subtract an exactly representable1km anchor in LWC material math before
 // demoting to float. CPU double phase offsets keep distant regions coherent.
 const FVector Pos=P->GetActorLocation();const FVector Anchor(FMath::FloorToDouble(Pos.X/100000)*100000,FMath::FloorToDouble(Pos.Y/100000)*100000,0);
 const FVector2D D(Wind.G,Wind.B),Directions[]={D,FVector2D(D.X*.342020143-D.Y*.939692621,D.X*.939692621+D.Y*.342020143),FVector2D(-D.Y,D.X),FVector2D(D.X*.819152044+D.Y*.573576436,-D.X*.573576436+D.Y*.819152044)};
 const double Lengths[]={34,11,3.2,.8};FLinearColor Phases;
 for(int I=0;I<4;++I){const double K=2*PI/Lengths[I],Phase=(Anchor.X*.01*Directions[I].X+Anchor.Y*.01*Directions[I].Y)*K-FMath::Sqrt(9.81*K)*Clock;Phases.Component(I)=float(FMath::Fmod(Phase,2*PI));}
 FVector SunDirection(0,0,1);float Day=1;
 if(Sun){SunDirection=-Sun->GetForwardVector();Day=FMath::Clamp(Sun->Intensity/60000.f,0.f,2.f)*FMath::Clamp(float(SunDirection.Z*4),0.f,1.f);}
 Instance->SetVectorParameterValue(TEXT("WaterWind"),Wind);
 Instance->SetVectorParameterValue(TEXT("WaterPhase"),Phases);
 Instance->SetVectorParameterValue(TEXT("WaterAnchor"),FLinearColor(Anchor.X,Anchor.Y,0,0));
 Instance->SetVectorParameterValue(TEXT("WaterSun"),FLinearColor(SunDirection.X,SunDirection.Y,SunDirection.Z,Day));
}

#if WITH_DEV_AUTOMATION_TESTS && WITH_EDITOR
#include "Misc/AutomationTest.h"
#include "Materials/Material.h"
#include <limits>
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FFlightlineWaterState,"Flightline.Scenery.WaterState",EAutomationTestFlags::EditorContext|EAutomationTestFlags::EngineFilter)
bool FFlightlineWaterState::RunTest(const FString&){
 auto W=UFlightlineWaterAppearance::WindVector(20,0,.5);TestTrue(TEXT("Wind from north travels south along UnrealX"),FMath::IsNearlyEqual(W.G,-1.f)&&FMath::Abs(W.B)<.0001);
 W=UFlightlineWaterAppearance::WindVector(20,90,2);TestTrue(TEXT("Wind from east travels west along UnrealY"),FMath::Abs(W.G)<.0001&&FMath::IsNearlyEqual(W.B,-1.f));TestEqual(TEXT("Clouds bounded"),W.A,1.f);
 W=UFlightlineWaterAppearance::WindVector(std::numeric_limits<float>::quiet_NaN(),0,0);TestEqual(TEXT("Nonfinite speed neutral"),W.R,0.f);
 TestEqual(TEXT("Paused water clock frozen"),UFlightlineWaterAppearance::AdvanceClock(10,.02,true),10.);
 TestTrue(TEXT("Running water advances"),FMath::IsNearlyEqual(UFlightlineWaterAppearance::AdvanceClock(10,.02,false),10.02,.00001));
 TestEqual(TEXT("Bad time never poisons shader"),UFlightlineWaterAppearance::AdvanceClock(10,std::numeric_limits<float>::quiet_NaN(),false),10.);
 auto* C=LoadObject<UMaterialParameterCollection>(nullptr,TEXT("/Game/Flightline/Materials/MPC_Water.MPC_Water"));TestNotNull(TEXT("Shared water collection exists"),C);
 return true;
}
#endif
