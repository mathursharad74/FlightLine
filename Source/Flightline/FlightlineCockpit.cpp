#include "FlightlineMountainNavigation.h"
#include "FlightlineCockpit.h"
#include "Components/SceneComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/Canvas.h"
#include "Engine/CanvasRenderTarget2D.h"
#include "Engine/Engine.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "GameFramework/Actor.h"

UFlightlineCockpit::UFlightlineCockpit(){PrimaryComponentTick.bCanEverTick=true;}
float UFlightlineCockpit::AltimeterHandAngle(float Feet,float FeetPerTurn){if(!FMath::IsFinite(FeetPerTurn)||FeetPerTurn<=0)return 0;return FMath::Fmod(FMath::Max(0.f,FMath::IsFinite(Feet)?Feet:0.f),FeetPerTurn)/FeetPerTurn*360;}
float UFlightlineCockpit::GaugeNeedleAngle(int32 I,float V){
 if(!FMath::IsFinite(V))V=0;
 switch(I){case 0:return FMath::Clamp(V,0.f,180.f)/180*330;case 2:return AltimeterHandAngle(V,1000);case 3:return FMath::Fmod(FMath::Fmod(V,360.f)+360,360.f);case 4:return 270+FMath::Clamp(V,-2000.f,2000.f)/2000*135;case 5:return FMath::Clamp(V,0.f,3000.f)/3000*270-135;case 6:return FMath::Clamp(V,0.f,42.f)/42*270-135;case 7:return FMath::Clamp(V,0.f,40.f)/40*270-135;case 8:return FMath::Clamp(V,-1.f,1.f)*135;default:return 0;}
}
void UFlightlineCockpit::Update(float MPH,float AltFt,float VSI,float RPM,float FuelGal,float Flaps,float Trim,float PitchDeg,float RollDeg,float HeadingDeg,float Elevator,float Aileron,float SimTimeSeconds){
 float Incoming[10]={MPH,AltFt,VSI,RPM,FuelGal,Flaps,Trim,PitchDeg,RollDeg,HeadingDeg};for(int32 I=0;I<10;++I)if(FMath::IsFinite(Incoming[I])){if(Values[I]!=Incoming[I]){bFacesDirty=true;if(I==0||I==1||I==7||I==8||I==9)bHUDDirty=true;}Values[I]=Incoming[I];}
 if(FMath::IsFinite(SimTimeSeconds)){const float Next=FMath::Max(0.f,SimTimeSeconds);if(FMath::FloorToInt(Next)!=FMath::FloorToInt(SimTime))bFacesDirty=true;SimTime=Next;} Pitch=Values[7];Roll=Values[8];ElevatorValue=FMath::Clamp(FMath::IsFinite(Elevator)?Elevator:0.f,-1.f,1.f);AileronValue=FMath::Clamp(FMath::IsFinite(Aileron)?Aileron:0.f,-1.f,1.f);
}
void UFlightlineCockpit::TickComponent(float Dt,ELevelTick Type,FActorComponentTickFunction* Fn){Super::TickComponent(Dt,Type,Fn);DrawAge+=Dt;MountainAge+=Dt;if(MountainHUD&&GetOwner()&&MountainAge>=1.f){MountainAge=0;const auto Nav=FlightlineMountainNavigation::Evaluate(GetOwner()->GetActorLocation(),Values[9]);const FString Key=Nav.Valid?FString::Printf(TEXT("%03d/%.1f"),FMath::RoundToInt(Nav.Bearing)%360,Nav.RangeNM):TEXT("INVALID");if(Key!=MountainTextKey){MountainTextKey=Key;MountainHUD->FastUpdateResource();bHUDDirty=true;}}if(Faces&&bFacesDirty&&DrawAge>=.05f){DrawAge=0;bFacesDirty=false;Faces->FastUpdateResource();}if(JetHUD&&bHUDDirty&&bHUDUpdatesEnabled){JetHUD->FastUpdateResource();bHUDDirty=false;}if(FighterStickPivot)FighterStickPivot->SetRelativeRotation(FRotator(ElevatorValue*12,0,AileronValue*12));for(auto* Y:Yokes){Y->SetRelativeRotation(FRotator(0,0,AileronValue*45));auto Pos=Y->GetRelativeLocation();Pos.X=49-ElevatorValue*4;Y->SetRelativeLocation(Pos);}}
