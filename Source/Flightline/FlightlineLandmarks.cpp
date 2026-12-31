#include "FlightlineLandmarks.h"
#include <limits>
#include "FlightlineGeodesy.h"
#include "FlightlineRegionalTerrain.h"
#include "FlightlineTerrainScenery.h"
#include "Components/TextRenderComponent.h"
#include "Engine/Font.h"
#include "GameFramework/PlayerController.h"
#include "Camera/PlayerCameraManager.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Serialization/JsonSerializer.h"
#include "Misc/AutomationTest.h"
UFlightlineLandmarks::UFlightlineLandmarks(){PrimaryComponentTick.bCanEverTick=true;}
bool UFlightlineLandmarks::ValidCoordinate(double A,double B,double H){return FMath::IsFinite(A)&&FMath::IsFinite(B)&&FMath::IsFinite(H)&&A>=40&&A<=46&&B>=-80&&B<=-69&&H>=-100&&H<=2500;}
void UFlightlineLandmarks::Toggle(){Enabled=!Enabled;for(auto* T:Labels)T->SetVisibility(false);Age=1;}
void UFlightlineLandmarks::BeginPlay(){
 Super::BeginPlay();auto* Regional=GetOwner()->FindComponentByClass<UFlightlineRegionalTerrain>();if(!Regional||!Regional->IsReady())return;
 FString S;TSharedPtr<FJsonObject> J;const TArray<TSharedPtr<FJsonValue>>* Rows=nullptr;
 if(!FFileHelper::LoadFileToString(S,*(FPaths::ProjectDir()/TEXT("SceneryRuntime/Northeast/landmarks.json")))||!FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(S),J)||!J.IsValid()||!J->TryGetArrayField(TEXT("features"),Rows)||!Rows)return;
 for(auto V:*Rows){auto O=V->AsObject();FString Name,Kind;double A,B,H;FVector2D P;if(!O.IsValid()||!O->TryGetStringField(TEXT("name"),Name)||Name.IsEmpty()||Name.Len()>100||!O->TryGetStringField(TEXT("kind"),Kind)||!O->TryGetNumberField(TEXT("lat"),A)||!O->TryGetNumberField(TEXT("lon"),B)||!O->TryGetNumberField(TEXT("height_m_navd88"),H)||!ValidCoordinate(A,B,H)||!FlightlineGeo::Project(A,B,P))continue;Places.Add({Name,FVector(P.Y*100,P.X*100,H*100),Kind==TEXT("stadium")});}
 auto* Font=LoadObject<UFont>(nullptr,TEXT("/Engine/EngineFonts/RobotoDistanceField.RobotoDistanceField"));
 for(int I=0;I<10;++I){auto* T=NewObject<UTextRenderComponent>(GetOwner());T->SetAbsolute(true,true,true);T->SetMobility(EComponentMobility::Movable);T->SetFont(Font);T->SetHorizontalAlignment(EHTA_Center);T->SetVerticalAlignment(EVRTA_TextCenter);T->SetCollisionEnabled(ECollisionEnabled::NoCollision);T->SetCastShadow(false);T->SetVisibility(false);GetOwner()->AddInstanceComponent(T);T->RegisterComponent();Labels.Add(T);}
 UE_LOG(LogTemp,Log,TEXT("LANDMARK_LABELS loaded=%d depth_tested=1 F8=toggle"),Places.Num());
}
void UFlightlineLandmarks::TickComponent(float Dt,ELevelTick Type,FActorComponentTickFunction* F){
 Super::TickComponent(Dt,Type,F);if(!Enabled||Labels.IsEmpty())return;auto* PC=GetWorld()->GetFirstPlayerController();if(!PC||!PC->PlayerCameraManager)return;
 FVector Eye;FRotator View;PC->GetPlayerViewPoint(Eye,View);Age+=Dt;
 if(Age>=.25f){Age=0;for(auto* T:Labels)T->SetVisibility(false);
 TArray<int32> Candidates;const FVector Forward=View.Vector();for(int I=0;I<Places.Num();++I){const auto& P=Places[I];const FVector D=P.Base-Eye;const double L=D.Size();if(L>30000&&L<(P.Stadium?2000000.:4000000.)&&FVector::DotProduct(D.GetSafeNormal(),Forward)>.45)Candidates.Add(I);}
 Candidates.Sort([&](int A,int B){const auto& PA=Places[A];const auto& PB=Places[B];return FVector::DistSquared(PA.Base,Eye)*(PA.Stadium?.3:1.)<FVector::DistSquared(PB.Base,Eye)*(PB.Stadium?.3:1.);});
 int W,H;PC->GetViewportSize(W,H);TArray<FBox2D> Occupied;auto* Terrain=GetOwner()->FindComponentByClass<UFlightlineTerrainScenery>();int Slot=0;
 for(int I:Candidates){if(Slot>=Labels.Num())break;const auto& P=Places[I];const double Distance=FVector::Distance(Eye,P.Base);const float Size=FMath::Clamp(Distance*.014,500.f,40000.f);const FVector Anchor=P.Base+FVector(0,0,FMath::Max(P.Stadium?6000.f:9000.f,Size*1.3f));
 FVector2D Screen;if(!PC->ProjectWorldLocationToScreen(Anchor,Screen)||Screen.X<30||Screen.X>W-30||Screen.Y<30||Screen.Y>H-30)continue;
 const FVector2D Half(FMath::Clamp(P.Name.Len()*4.8f,35.f,220.f),15);FBox2D Box(Screen-Half,Screen+Half);bool Blocked=false;for(const auto& B:Occupied)if(B.Intersect(Box)){Blocked=true;break;}if(Blocked)continue;
 // Active rendered terrain only. Unknown coverage is never invented as an occluder.
 if(Terrain)for(int K=1;K<24;++K){FVector Q=FMath::Lerp(Eye,Anchor,K/24.);float Z;if(Terrain->TryRenderedHeight(Q.Y/100,Q.X/100,Z)&&Z*100>Q.Z+300){Blocked=true;break;}}if(Blocked)continue;
 auto* T=Labels[Slot++];T->SetText(FText::FromString(P.Name));T->SetTextRenderColor(P.Stadium?FColor(130,235,255):FColor(255,235,160));T->SetWorldSize(Size);T->SetWorldLocation(Anchor);T->SetVisibility(true);Occupied.Add(Box);
 }
 }
 for(auto* T:Labels)if(T->IsVisible())T->SetWorldRotation(FRotationMatrix::MakeFromXZ((Eye-T->GetComponentLocation()).GetSafeNormal(),View.RotateVector(FVector::UpVector)).Rotator());
}
#if WITH_DEV_AUTOMATION_TESTS
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FFlightlineLandmarkTest,"Flightline.Scenery.LandmarkCoordinates",EAutomationTestFlags::EditorContext|EAutomationTestFlags::EngineFilter)
bool FFlightlineLandmarkTest::RunTest(const FString&){TestTrue(TEXT("Fenway accepted"),UFlightlineLandmarks::ValidCoordinate(42.3467,-71.0972,10));TestFalse(TEXT("invalid latitude"),UFlightlineLandmarks::ValidCoordinate(0,-71,10));TestFalse(TEXT("infinite elevation"),UFlightlineLandmarks::ValidCoordinate(42,-71,std::numeric_limits<double>::infinity()));return true;}
#endif


