#include "Engine/Canvas.h"
#include "CanvasItem.h"
#include "FlightlineRouteGuides.h"
#include "FlightlineGeodesy.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/TextRenderComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/Font.h"
#include "Engine/Engine.h"
#include "Materials/MaterialInterface.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "GameFramework/PlayerController.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "HAL/FileManager.h"
#include "UnrealClient.h"
UFlightlineRouteGuides::UFlightlineRouteGuides(){PrimaryComponentTick.bCanEverTick=true;}
const TCHAR* UFlightlineRouteGuides::DestinationName(int32 D){return D==0?TEXT("MT WASHINGTON, NH"):D==1?TEXT("JFK / KJFK"):TEXT("MONTREAL / CYUL");}
FVector2D UFlightlineRouteGuides::Endpoint(int32 D){return D==0?FVector2D(44.2706,-71.3033):D==1?FVector2D(40.6399281,-73.7786922):FVector2D(45.+28./60+14./3600,-(73.+44./60+27./3600));}
double UFlightlineRouteGuides::DestinationRangeNM(int32 D,FVector P,double* Bearing){double Lat,Lon,Distance,Azimuth;const auto End=Endpoint(D);if(P.ContainsNaN()||!FlightlineGeo::Unproject(P.Y/100,P.X/100,Lat,Lon)||!FlightlineGeo::Inverse(Lat,Lon,End.X,End.Y,Distance,Azimuth))return -1;if(Bearing)*Bearing=FMath::Fmod(FMath::RadiansToDegrees(Azimuth)+360,360);return Distance/1852.;}
void UFlightlineRouteGuides::CycleDestination(){Destination=(Destination+1)%3;Gates=BuildRoute(Destination);Enabled=true;Shown=-1;Age=1;LastLabel.Empty();if(Beams)Beams->SetVisibility(true);if(Label)Label->SetVisibility(true);if(GetOwner())Show(NextGate(Gates,GetOwner()->GetActorLocation()));}
void UFlightlineRouteGuides::DrawGuideHUD(UCanvas* C){
 if(!Enabled||!C)return;const float Size=FMath::Clamp(C->ClipX*.17f,170.f,250.f),X=FMath::Max(18.f,C->ClipX-355),Y=FMath::Min(Size+138,C->ClipY-110);FCanvasTileItem Back(FVector2D(X-9,Y-6),FVector2D(340,91),FLinearColor(0,0,0,.78));Back.BlendMode=SE_BLEND_Translucent;C->DrawItem(Back);
 auto Text=[&](FString T,float DY,float Scale){C->K2_DrawText(GEngine->GetSmallFont(),T,FVector2D(X,Y+DY),FVector2D(Scale,Scale),FLinearColor(.25,1,1),0,FLinearColor::Black,FVector2D(1,1),false,false,true,FLinearColor::Black);};
 Text(DestinationName(Destination),0,1.2);Text(FString::Printf(TEXT("TARGET %.1f NM | NEXT %.1f NM"),TargetNM,NextNM),22,1.1);Text(FString::Printf(TEXT("BRG %03d T | CRUISE 5,000 FT MSL"),FMath::RoundToInt(BearingTrue)%360),44,1.03);Text(TEXT("N change destination | H hide guides"),66,.96);
}
TArray<UFlightlineRouteGuides::FGate> UFlightlineRouteGuides::BuildRoute(int32 Destination){
 constexpr double StartLat=42.+21./60+46.6/3600,StartLon=-(71.+23./3600);const auto End=Endpoint(Destination);const double EndLat=End.X,EndLon=End.Y;
 double Distance,Bearing;TArray<FGate> Result;if(!FlightlineGeo::Inverse(StartLat,StartLon,EndLat,EndLon,Distance,Bearing))return Result;
 const int32 Intervals=FMath::CeilToInt(Distance/SpacingM);
 for(int32 I=0;I<=Intervals;++I){double Lat,Lon;FVector2D P;if(!FlightlineGeo::Direct(StartLat,StartLon,Distance*I/Intervals,Bearing,Lat,Lon)||!FlightlineGeo::Project(Lat,Lon,P))return {};Result.Add({FVector(P.Y*100,P.X*100,AltitudeM*100),FVector::ZeroVector});}
 for(int32 I=0;I<Result.Num();++I)Result[I].Forward=(Result[FMath::Min(I+1,Result.Num()-1)].Center-Result[FMath::Max(0,I-1)].Center).GetSafeNormal();
 return Result;
}
int32 UFlightlineRouteGuides::NextGate(const TArray<FGate>& Route,FVector P){
 if(Route.Num()<2||P.ContainsNaN())return 0;double Best=MAX_dbl;int32 Next=0;
 for(int32 I=0;I<Route.Num()-1;++I){FVector A=Route[I].Center,D=Route[I+1].Center-A;P.Z=A.Z;const double T=FMath::Clamp(FVector::DotProduct(P-A,D)/D.SizeSquared(),0.,1.);const double Error=FVector::DistSquared(P,A+D*T);if(Error<Best){Best=Error;Next=T<.001?I:I+1;}}
 return Next;
}
void UFlightlineRouteGuides::Toggle(){Enabled=!Enabled;if(Beams)Beams->SetVisibility(Enabled);if(Label)Label->SetVisibility(Enabled);Age=1;Shown=-1;}
void UFlightlineRouteGuides::BeginPlay(){
 Super::BeginPlay();FString Selected;FParse::Value(FCommandLine::Get(),TEXT("FlightlineGuideDestination="),Selected);if(Selected.Equals(TEXT("JFK"),ESearchCase::IgnoreCase))Destination=1;else if(Selected.Equals(TEXT("Montreal"),ESearchCase::IgnoreCase))Destination=2;Gates=BuildRoute(Destination);if(Gates.IsEmpty())return;
 Beams=NewObject<UInstancedStaticMeshComponent>(GetOwner());Beams->SetAbsolute(true,true,true);Beams->SetWorldTransform(FTransform::Identity);Beams->SetMobility(EComponentMobility::Movable);Beams->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Cube.Cube")));Beams->SetMaterial(0,LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Flightline/Materials/M_RunwayLamp.M_RunwayLamp")));Beams->SetNumCustomDataFloats(3);Beams->SetCollisionEnabled(ECollisionEnabled::NoCollision);Beams->SetCastShadow(false);Beams->SetVisibleInRayTracing(false);GetOwner()->AddInstanceComponent(Beams);Beams->RegisterComponent();
 Label=NewObject<UTextRenderComponent>(GetOwner());Label->SetAbsolute(true,true,true);Label->SetMobility(EComponentMobility::Movable);Label->SetFont(LoadObject<UFont>(nullptr,TEXT("/Engine/EngineFonts/RobotoDistanceField.RobotoDistanceField")));Label->SetHorizontalAlignment(EHTA_Center);Label->SetVerticalAlignment(EVRTA_TextCenter);Label->SetWorldSize(1000);Label->SetTextRenderColor(FColor(255,220,110));Label->SetCollisionEnabled(ECollisionEnabled::NoCollision);Label->SetCastShadow(false);GetOwner()->AddInstanceComponent(Label);Label->RegisterComponent();Show(0);
 UE_LOG(LogTemp,Log,TEXT("ROUTE_GUIDES selected=%s gates=%d altitude_m=1524 preview=12 offline=1 N=destination H=toggle"),DestinationName(Destination),Gates.Num());
}
void UFlightlineRouteGuides::Show(int32 Index){
 if(!Beams||!Gates.IsValidIndex(Index))return;Shown=Index;Beams->ClearInstances();
 for(int32 I=Index;I<FMath::Min(Index+12,Gates.Num());++I){const auto& G=Gates[I];const FVector Right=FVector::CrossProduct(FVector::UpVector,G.Forward).GetSafeNormal();const FQuat Rotation=FRotationMatrix::MakeFromXZ(G.Forward,FVector::UpVector).ToQuat();
  auto Beam=[&](FVector P,FVector Scale){const int32 J=Beams->AddInstance(FTransform(Rotation,P,Scale),true);const FVector Color=I==Index?FVector(1.,.55,.06):FVector(.04,.65,.85);for(int32 C=0;C<3;++C)Beams->SetCustomDataValue(J,C,Color[C]/48.f,false);};
  const double Thickness=FMath::Max(4.,FVector::Distance(G.Center,Gates[Index].Center)*.000008);
  for(int32 Side:{-1,1}){Beam(G.Center+FVector(0,0,Side*HeightM*50),FVector(Thickness,WidthM+Thickness,Thickness));Beam(G.Center+Right*(Side*WidthM*50),FVector(Thickness,Thickness,HeightM));}
 }
 Beams->MarkRenderStateDirty();Label->SetWorldLocation(Gates[Index].Center+FVector(0,0,HeightM*50+2500));LastLabel.Empty();
}
void UFlightlineRouteGuides::TickComponent(float Dt,ELevelTick Type,FActorComponentTickFunction* F){
 Super::TickComponent(Dt,Type,F);if(Gates.IsEmpty()||!Beams)return;
 const bool Review=FParse::Param(FCommandLine::Get(),TEXT("FlightlineRouteReview"));int32 Next=NextGate(Gates,GetOwner()->GetActorLocation());
 if(Review){if(!Started)Started=FPlatformTime::Seconds();const double Seconds=FPlatformTime::Seconds()-Started;const int32 View=FMath::Clamp(int32(Seconds/12),0,2);Next=View==0?0:View==1?Gates.Num()/2:Gates.Num()-1;
  if(!ReviewCamera){ReviewCamera=GetWorld()->SpawnActor<ACameraActor>();ReviewCamera->GetCameraComponent()->SetFieldOfView(75);if(auto* PC=GetWorld()->GetFirstPlayerController())PC->SetViewTarget(ReviewCamera);}
  ReviewCamera->SetActorLocation(Gates[Next].Center-Gates[Next].Forward*100000);ReviewCamera->SetActorRotation(Gates[Next].Forward.Rotation());
  if(Seconds>=10+ReviewShot*12&&ReviewShot<3){IFileManager::Get().MakeDirectory(*(FPaths::ProjectSavedDir()/TEXT("Validation")),true);FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir()/FString::Printf(TEXT("Validation/route-guide-%d.png"),ReviewShot++),false,false);}
  if(Seconds>36){FFileHelper::SaveStringToFile(FString::Printf(TEXT("{\"destination\":\"%s\",\"target_nm\":%.3f,\"next_nm\":%.3f,\"gates\":%d,\"altitude_m\":1524,\"rendered_beams\":%d,\"views_requested\":%d}"),DestinationName(Destination),TargetNM,NextNM,Gates.Num(),Beams->GetInstanceCount(),ReviewShot),*(FPaths::ProjectSavedDir()/TEXT("Validation/route-guides.json")));FPlatformMisc::RequestExit(false);}
 }
 if(!Enabled)return;Age+=Dt;if(Age>.25f){Age=0;const FVector Position=Review?ReviewCamera->GetActorLocation():GetOwner()->GetActorLocation();TargetNM=DestinationRangeNM(Destination,Position,&BearingTrue);NextNM=(Gates[Next].Center-Position).Size2D()/185200.;if(Next!=Shown)Show(Next);const FString Text=FString::Printf(TEXT("%s | TARGET %.1f NM\n5,000 FT MSL | NEXT %.1f NM | %d/%d"),DestinationName(Destination),TargetNM,NextNM,Next+1,Gates.Num());if(Text!=LastLabel){LastLabel=Text;Label->SetText(FText::FromString(Text));}}
 if(auto* PC=GetWorld()->GetFirstPlayerController()){FVector Eye;FRotator Rotation;PC->GetPlayerViewPoint(Eye,Rotation);Label->SetWorldRotation(FRotationMatrix::MakeFromXZ((Eye-Label->GetComponentLocation()).GetSafeNormal(),FVector::UpVector).Rotator());}
}
#if WITH_DEV_AUTOMATION_TESTS
#include "Misc/AutomationTest.h"
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FFlightlineRouteGuideTest,"Flightline.Navigation.MontrealGates",EAutomationTestFlags::EditorContext|EAutomationTestFlags::EngineFilter)
bool FFlightlineRouteGuideTest::RunTest(const FString&){auto R=UFlightlineRouteGuides::BuildRoute();TestTrue(TEXT("Bounded offline route has100to150gates"),R.Num()>100&&R.Num()<150);if(R.Num()<2)return false;double Lat,Lon;FlightlineGeo::Unproject(R[0].Center.Y/100,R[0].Center.X/100,Lat,Lon);TestTrue(TEXT("Logan endpoint matches FAA reference"),FMath::Abs(Lat-42.3629444444)<1e-7&&FMath::Abs(Lon+71.0063888889)<1e-7);FlightlineGeo::Unproject(R.Last().Center.Y/100,R.Last().Center.X/100,Lat,Lon);TestTrue(TEXT("Arrival matches CYUL reference"),FMath::Abs(Lat-45.4705555556)<1e-7&&FMath::Abs(Lon+73.7408333333)<1e-7);for(int I=0;I<R.Num();++I){TestEqual(TEXT("Every gate center5,000ft MSL"),R[I].Center.Z,152400.);TestTrue(TEXT("Finite unit direction"),!R[I].Forward.ContainsNaN()&&FMath::Abs(R[I].Forward.Size()-1)<1e-6);if(I)TestTrue(TEXT("No spacing over2NM"),(R[I].Center-R[I-1].Center).Size()<370500.);}const int Mid=R.Num()/2;TestEqual(TEXT("Nearest upcoming gate selected at altitude offset"),UFlightlineRouteGuides::NextGate(R,R[Mid].Center-R[Mid].Forward*10000+FVector(0,0,-150000)),Mid);TestEqual(TEXT("Arrival clamps final guide"),UFlightlineRouteGuides::NextGate(R,R.Last().Center+R.Last().Forward*100000),R.Num()-1);return true;}
#endif
