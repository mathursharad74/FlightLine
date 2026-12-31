#include "FlightlineAirports.h"
#include "FlightlineRunwayLights.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/TextRenderComponent.h"
#include "ProceduralMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "Materials/MaterialInterface.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/Paths.h"
#include "Misc/FileHelper.h"
#include "Serialization/JsonSerializer.h"
#include "FlightlineGeodesy.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/SkyLightComponent.h"
#include "EngineUtils.h"
#include "UnrealClient.h"
namespace {
bool Number(const TSharedPtr<FJsonObject>& O,const TCHAR* K,float& V){double D;if(!O->TryGetNumberField(K,D)||!FMath::IsFinite(D)||D<-450||D>9000)return false;V=D;return true;}
bool Paved(const FString& S){const FString U=S.ToUpper();return U.Contains(TEXT("ASP"))||U.Contains(TEXT("CON"))||U.Contains(TEXT("BIT"))||U==TEXT("PAVED");}
}
UFlightlineAirports::UFlightlineAirports(){PrimaryComponentTick.bCanEverTick=true;}
bool UFlightlineAirports::IsReady(){
 if(Attempted)return Ready;Attempted=true;FString S;TSharedPtr<FJsonObject> J;
 if(!FFileHelper::LoadFileToString(S,*(FPaths::ProjectDir()/TEXT("SceneryRuntime/Airports/index.json")))||!FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(S),J)||!J.IsValid())return false;
 bool Complete=false;if(J->GetIntegerField(TEXT("schema"))!=1||!J->TryGetBoolField(TEXT("complete"),Complete)||!Complete)return false;
 for(auto V:J->GetArrayField(TEXT("airports"))){auto O=V->AsObject();if(!O.IsValid())continue;FAirport A;A.Id=O->GetIntegerField(TEXT("id"));A.Ident=O->GetStringField(TEXT("ident"));A.Name=O->GetStringField(TEXT("name"));A.Region=O->GetStringField(TEXT("region"));A.Type=O->GetStringField(TEXT("type"));if(A.Type==TEXT("closed")||A.Type==TEXT("closed_airport"))continue;
  double E=O->GetNumberField(TEXT("east_m")),N=O->GetNumberField(TEXT("north_m")),Lat,Lon;if(A.Id<=0||!FlightlineGeo::Unproject(E,N,Lat,Lon))continue;A.P={E,N};A.HaveZ=Number(O,TEXT("published_elevation_m"),A.Z)||Number(O,TEXT("terrain_elevation_m"),A.Z);
  for(auto Value:O->GetArrayField(TEXT("runways"))){auto R=Value->AsObject();FRunway W;W.Name=R->GetStringField(TEXT("name"));FString SourceId;auto IdValue=R->TryGetField(TEXT("id"));double NumericId=0;if(IdValue.IsValid()){if(!IdValue->TryGetString(SourceId)&&IdValue->TryGetNumber(NumericId))SourceId=FString::Printf(TEXT("%.0f"),NumericId);}W.Id=A.Ident+TEXT("/")+(SourceId.IsEmpty()?W.Name:SourceId);W.Surface=R->GetStringField(TEXT("surface"));auto X=R->GetArrayField(TEXT("a")),Y=R->GetArrayField(TEXT("b"));if(X.Num()!=2||Y.Num()!=2)continue;W.A={X[0]->AsNumber(),X[1]->AsNumber()};W.B={Y[0]->AsNumber(),Y[1]->AsNumber()};const double L=(W.B-W.A).Size();if(!FMath::IsFinite(L)||L<5||L>8000)continue;double Width;if(R->TryGetNumberField(TEXT("width_m"),Width)&&FMath::IsFinite(Width)&&Width>=2&&Width<=300)W.Width=Width;Number(R,TEXT("le_displaced_m"),W.DisplacedA);Number(R,TEXT("he_displaced_m"),W.DisplacedB);W.DisplacedA=FMath::Clamp(W.DisplacedA,0.f,float(L*.49));W.DisplacedB=FMath::Clamp(W.DisplacedB,0.f,float(L*.49));W.Lighted=R->GetBoolField(TEXT("lighted"));W.HaveZA=Number(R,TEXT("a_elevation_m"),W.ZA);W.HaveZB=Number(R,TEXT("b_elevation_m"),W.ZB);A.Runways.Add(W);}
  const int I=Airports.Add(MoveTemp(A));const auto P=Airports[I].P;Buckets.FindOrAdd({int32(FMath::FloorToInt(P.X/20000)),int32(FMath::FloorToInt(P.Y/20000))}).Add(I);
 }
 Ready=!Airports.IsEmpty();UE_LOG(LogTemp,Log,TEXT("REGIONAL_AIRPORTS ready=%d facilities=%d closed_excluded=1 locator_is_sim_aid=1"),Ready,Airports.Num());return Ready;
}
void UFlightlineAirports::BeginPlay(){
 Super::BeginPlay();FParse::Value(FCommandLine::Get(),TEXT("FlightlineAirportReview="),ReviewIdent);if(!IsReady())return;
 auto* Mat=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Flightline/Materials/M_RunwayLamp.M_RunwayLamp"));if(!Mat)return;
 Lamps=NewObject<UInstancedStaticMeshComponent>(GetOwner());Lamps->SetAbsolute(true,true,true);Lamps->SetMobility(EComponentMobility::Movable);Lamps->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Sphere.Sphere")));Lamps->SetMaterial(0,Mat);Lamps->SetNumCustomDataFloats(3);Lamps->SetCollisionEnabled(ECollisionEnabled::NoCollision);Lamps->SetCastShadow(false);Lamps->SetVisibleInRayTracing(false);Lamps->SetAffectDistanceFieldLighting(false);Lamps->SetAffectDynamicIndirectLighting(false);GetOwner()->AddInstanceComponent(Lamps);Lamps->RegisterComponent();
 Asphalt=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Flightline/Materials/M_RunwayAsphalt.M_RunwayAsphalt"));TerrainMaterial=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Flightline/Materials/M_RegionalTerrain.M_RegionalTerrain"));PaintMaterial=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Flightline/Materials/M_RunwayPaint.M_RunwayPaint"),nullptr,LOAD_NoWarn);if(!PaintMaterial)PaintMaterial=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Flightline/Materials/M_White.M_White"));
 for(int I=0;I<6;++I){auto* T=NewObject<UTextRenderComponent>(GetOwner());T->SetAbsolute(true,true,true);T->SetHorizontalAlignment(EHTA_Center);T->SetTextRenderColor(FColor(120,220,255));T->SetWorldSize(1500);T->SetCastShadow(false);T->SetCollisionEnabled(ECollisionEnabled::NoCollision);GetOwner()->AddInstanceComponent(T);T->RegisterComponent();Labels.Add(T);}
}
bool UFlightlineAirports::Altitude(const FAirport& A,float& H)const{if(A.HaveZ){H=A.Z;return true;}return Ground&&Ground(A.P.X,A.P.Y,H)&&FMath::IsFinite(H);}
void UFlightlineAirports::Select(const FVector2D& P){
 Nearby.Reset();Wanted.Reset();const FIntPoint Lo(FMath::FloorToInt((P.X-40000)/20000),FMath::FloorToInt((P.Y-40000)/20000)),Hi(FMath::FloorToInt((P.X+40000)/20000),FMath::FloorToInt((P.Y+40000)/20000));
 for(int X=Lo.X;X<=Hi.X;++X)for(int Y=Lo.Y;Y<=Hi.Y;++Y)if(auto* Rows=Buckets.Find({X,Y}))for(int I:*Rows)if((Airports[I].P-P).Size()<=40000)Nearby.Add(I);
 Nearby.Sort([&](int A,int B){return (Airports[A].P-P).SizeSquared()<(Airports[B].P-P).SizeSquared();});
 Jobs.Reset();
 for(int AirportIndex:Nearby){const auto& A=Airports[AirportIndex];if(A.Ident==TEXT("KBOS")||(A.P-P).Size()>7000)continue;
  for(int RunwayIndex=0;RunwayIndex<A.Runways.Num();++RunwayIndex){const auto& RW=A.Runways[RunwayIndex];const FString U=RW.Surface.ToUpper();if(RW.Width<=0||U.IsEmpty()||U.Contains(TEXT("WATER"))||U.Contains(TEXT("UNK")))continue;Wanted.Add(RW.Id);
   bool Refresh=!Surfaces.Contains(RW.Id);
   if(const auto* Heights=SurfaceHeights.Find(RW.Id)){if(Ground&&Heights->Num()>1)for(float Fraction:{0.f,.5f,1.f}){const FVector2D Sample=FMath::Lerp(RW.A,RW.B,double(Fraction));float Actual;const float Index=Fraction*(Heights->Num()-1);const int Station=FMath::Min(Heights->Num()-2,FMath::FloorToInt(Index));const float Previous=FMath::Lerp((*Heights)[Station],(*Heights)[Station+1],Index-Station)-.25f;if(Ground(Sample.X,Sample.Y,Actual)&&FMath::IsFinite(Actual)&&FMath::Abs(Actual-Previous)>.35f)Refresh=true;}}
   if(Refresh&&(!Building||Building->Job.Key!=RW.Id))Jobs.Add({RW.Id,AirportIndex,RunwayIndex});
  }
 }

 for(auto It=Surfaces.CreateIterator();It;++It)if(!Wanted.Contains(It.Key())){SurfaceHeights.Remove(It.Key());ProvisionalSurfaces.Remove(It.Key());It.Value()->DestroyComponent();It.RemoveCurrent();}
 if(Building&&!Wanted.Contains(Building->Job.Key))Building.Reset();
}
void UFlightlineAirports::UpdateLights(const FVector& View){
 if(!Lamps)return;Lamps->ClearInstances();const FVector2D Anchor(View.Y/100,View.X/100);Lamps->SetWorldLocation({Anchor.Y*100,Anchor.X*100,0});TArray<FTransform> Poses;TArray<FLinearColor> Colors;
 auto Add=[&](FVector2D P,float Z,float Size,FLinearColor C){Poses.Add(FTransform(FQuat::Identity,FVector((P.Y-Anchor.Y)*100,(P.X-Anchor.X)*100,Z*100),FVector(Size)));Colors.Add(C);};
 int Label=0;
 for(int I:Nearby){const auto& A=Airports[I];const float Distance=(A.P-Anchor).Size();float H;if(!Altitude(A,H))continue;
  if(Locators&&Distance<=32186.88f){Add(A.P,H+18,LocatorDiameterM(Distance),FLinearColor(.01,.45,1));if(Label<Labels.Num()&&Distance<20000){auto* T=Labels[Label++];T->SetVisibility(true);T->SetText(FText::FromString(A.Ident));T->SetWorldLocation({A.P.Y*100,A.P.X*100,(H+70)*100});T->SetWorldSize(FMath::Clamp(Distance*.10f,1200.f,4000.f));}}
  if(A.Ident==TEXT("KBOS")||Distance>32187)continue;
  for(const auto& R:A.Runways){if(!R.Lighted)continue;const FVector2D D=(R.B-R.A).GetSafeNormal(),Side(-D.Y,D.X);const float L=(R.B-R.A).Size();const float ZA=R.HaveZA?R.ZA:H,ZB=R.HaveZB?R.ZB:H;
   for(int End=0;End<2;++End){const FVector2D PhysicalEnd=End?R.B:R.A;const bool Outside=End?FVector2D::DotProduct(Anchor-R.B,D)>0:FVector2D::DotProduct(Anchor-R.A,D)<0;const FVector2D P=PhysicalEnd+(Outside?D*(End?-R.DisplacedB:R.DisplacedA):FVector2D::ZeroVector);float Z=End?ZB:ZA;float T;if(Ground&&Ground(P.X,P.Y,T)&&FMath::IsFinite(T))Z=T;if(Locators&&Distance>3000&&Distance<=32187)Add(P,Z+.5f,LocatorDiameterM(Distance),UFlightlineRunwayLights::EndColor(Outside));if(Distance<=12000)for(int C=-2;C<=2;++C)Add(P+Side*(R.Width>0?C*R.Width/5:0),Z+.35f,.3,UFlightlineRunwayLights::EndColor(Outside));}
   if(Distance<6000&&R.Width>0){const int Count=FMath::CeilToInt(L/60.96f);for(int K=0;K<=Count;++K){const float F=float(K)/Count,S=L*F;const auto Color=UFlightlineRunwayLights::EdgeColor(FVector2D::DotProduct(Anchor-R.A,D)<L*.5?L-S:S,L);float Z=FMath::Lerp(ZA,ZB,F);if(const auto* Heights=SurfaceHeights.Find(R.Id)){const float Index=F*(Heights->Num()-1);const int StationIndex=FMath::Min(Heights->Num()-2,FMath::FloorToInt(Index));Z=FMath::Lerp((*Heights)[StationIndex],(*Heights)[StationIndex+1],Index-StationIndex);}for(int Sign:{-1,1})Add(R.A+D*S+Side*(Sign*(R.Width*.5f+1)),Z+.35f,.24f,Color);}}
  }
 }
 for(int I=Label;I<Labels.Num();++I)Labels[I]->SetVisibility(false);
 Lamps->AddInstances(Poses,false,false,false);for(int I=0;I<Colors.Num();++I)for(int K=0;K<3;++K)Lamps->SetCustomDataValue(I,K,Colors[I].Component(K),false);Lamps->MarkRenderStateDirty();LightCount=Poses.Num();
}
void UFlightlineAirports::PumpSurface(){
 if(!Building&&Jobs.Num()){Building=MakeUnique<FSurface>();Building->Job=Jobs[0];Jobs.RemoveAt(0);const auto& R=Airports[Building->Job.Airport].Runways[Building->Job.Runway];Building->Steps=FMath::Max(1,FMath::CeilToInt((R.B-R.A).Size()/5.));Building->Columns=FMath::Max(3,FMath::CeilToInt(R.Width/5.f)+1);if(!(Building->Columns%2))++Building->Columns;}
 if(!Building)return;const double Stop=FPlatformTime::Seconds()+.001;auto& B=*Building;const auto& A=Airports[B.Job.Airport];const auto& R=A.Runways[B.Job.Runway];const FVector2D D=(R.B-R.A).GetSafeNormal(),Side(-D.Y,D.X);float Base;if(!Altitude(A,Base)){Building.Reset();return;}
 while(B.Row<=B.Steps&&FPlatformTime::Seconds()<Stop){const float F=float(B.Row)/B.Steps;const FVector2D C=FMath::Lerp(R.A,R.B,double(F));for(int J=0;J<B.Columns;++J){const float Across=float(J)/(B.Columns-1);const FVector2D P=C+Side*((Across-.5)*R.Width);float H=FMath::Lerp(R.HaveZA?R.ZA:Base,R.HaveZB?R.ZB:Base,F);float Terrain;if(Ground&&Ground(P.X,P.Y,Terrain)&&FMath::IsFinite(Terrain))H=Terrain;else B.Provisional=true;B.V.Add({(P.Y-A.P.Y)*100,(P.X-A.P.X)*100,(H+.25)*100});B.N.Add(FVector::UpVector);B.UV.Add({Across,F});B.C.Add(FLinearColor(.22,.21,.17,0));}if(B.Row>0)for(int J=0;J<B.Columns-1;++J){const int Q=(B.Row-1)*B.Columns+J;B.I.Append({Q,Q+B.Columns+1,Q+1,Q,Q+B.Columns,Q+B.Columns+1});}++B.Row;}
 if(B.Row<=B.Steps)return;
 auto* Mesh=NewObject<UProceduralMeshComponent>(GetOwner());Mesh->SetAbsolute(true,true,true);Mesh->SetWorldLocation({A.P.Y*100,A.P.X*100,0});Mesh->SetMobility(EComponentMobility::Movable);Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);Mesh->SetCastShadow(false);Mesh->SetVisibleInRayTracing(false);Mesh->SetAffectDistanceFieldLighting(false);if(Paved(R.Surface)){auto* Paving=UMaterialInstanceDynamic::Create(Asphalt,this);Paving->SetScalarParameterValue(TEXT("RunwayWear"),.45f);Paving->SetVectorParameterValue(TEXT("RunwayDimensions"),FLinearColor(R.Width/32.f,(R.B-R.A).Size()/32.,0,0));Mesh->SetMaterial(0,Paving);}else Mesh->SetMaterial(0,TerrainMaterial);Mesh->CreateMeshSection_LinearColor(0,B.V,B.I,B.N,B.UV,B.C,TArray<FProcMeshTangent>(),false);
 if(Paved(R.Surface)&&PaintMaterial&&A.Type!=TEXT("heliport")){TArray<FVector> V,N;TArray<FVector2D> UV;TArray<int32> Id;for(int I=0;I<B.Steps;++I){const float Station=(R.B-R.A).Size()*I/B.Steps;const bool CenterDash=FMath::Fmod(Station,60.f)<30;auto AddStrip=[&](double Lateral,double Width){const int K=V.Num();for(int Row:{I,I+1})for(int Sign:{-1,1}){const double Across=FMath::Clamp((Lateral+Sign*Width*.5)/R.Width+.5,0.,1.)*(B.Columns-1);const int C=FMath::Min(B.Columns-2,FMath::FloorToInt(Across));const FVector P=FMath::Lerp(B.V[Row*B.Columns+C],B.V[Row*B.Columns+C+1],Across-C);V.Add(P+FVector(0,0,3));N.Add(FVector::UpVector);UV.Add(FVector2D::ZeroVector);}Id.Append({K,K+2,K+1,K+1,K+2,K+3});};const double EdgeWidth=FMath::Min(.9,double(R.Width)*.08),EdgeCenter=FMath::Max(0.,double(R.Width)*.5-.55-EdgeWidth*.5);AddStrip(-EdgeCenter,EdgeWidth);AddStrip(EdgeCenter,EdgeWidth);if(!CenterDash)continue;const int K=V.Num();for(int Row:{I,I+1})for(int Sign:{-1,1}){V.Add(B.V[Row*B.Columns+B.Columns/2]+FVector(Side.Y*Sign*45,Side.X*Sign*45,3));N.Add(FVector::UpVector);UV.Add(FVector2D::ZeroVector);}Id.Append({K,K+2,K+1,K+1,K+2,K+3});}Mesh->SetMaterial(1,PaintMaterial);Mesh->CreateMeshSection_LinearColor(1,V,Id,N,UV,TArray<FLinearColor>(),TArray<FProcMeshTangent>(),false);}
 GetOwner()->AddInstanceComponent(Mesh);Mesh->RegisterComponent();if(auto* Previous=Surfaces.Find(B.Job.Key)){(*Previous)->SetVisibility(false);(*Previous)->DestroyComponent();}Surfaces.Add(B.Job.Key,Mesh);TArray<float> Heights;for(int I=0;I<=B.Steps;++I)Heights.Add(B.V[I*B.Columns+B.Columns/2].Z/100);SurfaceHeights.Add(B.Job.Key,MoveTemp(Heights));ProvisionalSurfaces.Remove(B.Job.Key);if(B.Provisional){float MidHeight;const FVector2D Mid=(R.A+R.B)*.5;if(!Ground||!Ground(Mid.X,Mid.Y,MidHeight)||!FMath::IsFinite(MidHeight))ProvisionalSurfaces.Add(B.Job.Key);}Building.Reset();
}
void UFlightlineAirports::TickComponent(float Dt,ELevelTick Type,FActorComponentTickFunction* F){
 Super::TickComponent(Dt,Type,F);if(!Ready||!Lamps)return;Review();const double Start=FPlatformTime::Seconds();FVector View=GetOwner()->GetActorLocation();if(auto* PC=GetWorld()->GetFirstPlayerController()){FRotator Rot;PC->GetPlayerViewPoint(View,Rot);}Age+=Dt;if(Age>=1){Age=0;Select({View.Y/100,View.X/100});UpdateLights(View);}PumpSurface();for(auto* T:Labels)if(T&&T->IsVisible())T->SetWorldRotation((View-T->GetComponentLocation()).Rotation());MaxWorkMs=FMath::Max(MaxWorkMs,(FPlatformTime::Seconds()-Start)*1000);
}
void UFlightlineAirports::Review(){
 if(ReviewIdent.IsEmpty())return;const FAirport* A=Airports.FindByPredicate([&](const FAirport& P){return P.Ident.Equals(ReviewIdent,ESearchCase::IgnoreCase);});if(!A)return;
 const double Now=FPlatformTime::Seconds();if(!ReviewStarted)ReviewStarted=Now;const double AgeSeconds=Now-ReviewStarted;float H;if(!Altitude(*A,H))return;
 if(!ReviewCamera){ReviewCamera=GetWorld()->SpawnActor<ACameraActor>();ReviewCamera->GetCameraComponent()->SetFieldOfView(65);if(auto* PC=GetWorld()->GetFirstPlayerController())PC->SetViewTarget(ReviewCamera);
  if(FParse::Param(FCommandLine::Get(),TEXT("FlightlineAirportReviewNight"))){auto& PP=ReviewCamera->GetCameraComponent()->PostProcessSettings;PP.bOverride_AutoExposureMinBrightness=PP.bOverride_AutoExposureMaxBrightness=true;PP.AutoExposureMinBrightness=PP.AutoExposureMaxBrightness=1;PP.bOverride_BloomIntensity=true;PP.BloomIntensity=.6f;for(TActorIterator<AActor> It(GetWorld());It;++It){TArray<UDirectionalLightComponent*> Suns;It->GetComponents(Suns);for(auto* S:Suns){S->SetWorldRotation(FRotator(12,-110,0));S->SetIntensity(.025f);}TArray<USkyLightComponent*> Skies;It->GetComponents(Skies);for(auto* S:Skies)S->SetIntensity(.05f);}}
 }
 float Miles=2;FParse::Value(FCommandLine::Get(),TEXT("FlightlineAirportReviewMiles="),Miles);Miles=FMath::Clamp(Miles,.2f,20.f);const FVector2D D=A->Runways.Num()?(A->Runways[0].B-A->Runways[0].A).GetSafeNormal():FVector2D(0,1);const FVector2D P=A->P-D*(Miles*1609.344);const FVector Eye(P.Y*100,P.X*100,(H+(Miles>10?900:650))*100),Target(A->P.Y*100,A->P.X*100,(H+10)*100);ReviewCamera->SetActorLocation(Eye);ReviewCamera->SetActorRotation((Target-Eye).Rotation());
 const FString Folder=FPaths::ProjectSavedDir()/TEXT("Validation");
 if(AgeSeconds>35&&!ReviewCaptured){FScreenshotRequest::RequestScreenshot(Folder/TEXT("airport-review.png"),false,false);ReviewCaptured=true;}
 if(AgeSeconds>39){auto J=MakeShared<FJsonObject>();J->SetStringField(TEXT("airport"),A->Ident);J->SetStringField(TEXT("review_weather"),TEXT("Diagnostic clear80km, no clouds; normal user weather preserved"));J->SetNumberField(TEXT("catalogue_facilities"),Airports.Num());J->SetNumberField(TEXT("source_runways"),A->Runways.Num());J->SetNumberField(TEXT("review_statute_miles"),Miles);J->SetBoolField(TEXT("locator_enabled"),Locators);J->SetNumberField(TEXT("nearby_airports"),Nearby.Num());J->SetNumberField(TEXT("lamp_instances"),LightCount);J->SetNumberField(TEXT("surface_meshes"),Surfaces.Num());J->SetNumberField(TEXT("max_airport_work_ms"),MaxWorkMs);J->SetStringField(TEXT("scope"),TEXT("Actual packaged world-depth-tested airport scene. Cyan locator/enlarged distant threshold lights are assistance; source lighted status controls real fixtures. Clear line of sight/weather required; not a physical headset or all-site survey certificate."));FString S;FJsonSerializer::Serialize(J,TJsonWriterFactory<>::Create(&S));FFileHelper::SaveStringToFile(S,*(Folder/TEXT("airport-review.json")));FPlatformMisc::RequestExit(false);}
}
