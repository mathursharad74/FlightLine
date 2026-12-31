#include "FlightlineRunwayLights.h"
#include "ProceduralMeshComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/SkyLightComponent.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "GameFramework/PlayerController.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Engine/StaticMesh.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "Misc/FileHelper.h"
#include "HAL/FileManager.h"
#include "Serialization/JsonSerializer.h"
#include "UnrealClient.h"
UFlightlineRunwayLights::UFlightlineRunwayLights(){PrimaryComponentTick.bCanEverTick=true;}
int32 UFlightlineRunwayLights::SurfaceCount()const{int32 N=0;for(auto* M:RunwaySurfaces)if(M)++N;return N;}
void UFlightlineRunwayLights::SetSurfaceVisibility(bool Visible){for(auto* M:RunwaySurfaces)if(M)M->SetVisibility(Visible,true);}
void UFlightlineRunwayLights::SetSurfaceRayTracing(bool Visible){for(auto* M:RunwaySurfaces)if(M)M->SetVisibleInRayTracing(Visible);}
FLinearColor UFlightlineRunwayLights::EdgeColor(float Remaining,float Length){return Remaining<=FMath::Min(609.6f,Length*.5f)?FLinearColor(1,.65f,.002f):FLinearColor(1,1,1);}
FLinearColor UFlightlineRunwayLights::CenterColor(float Remaining,int32 Index){return Remaining<=304.8f?FLinearColor(1,.002f,.001f):(Remaining<=914.4f&&(Index%2)!=0?FLinearColor(1,.002f,.001f):FLinearColor(1,1,1));}
FLinearColor UFlightlineRunwayLights::EndColor(bool Outside){return Outside?FLinearColor(.002f,1,.015f):FLinearColor(1,.002f,.001f);}
double UFlightlineRunwayLights::LocatorDiameterCm(double D){const double Diameter=FMath::Clamp(D*.0015,24.,6000.);return FMath::Lerp(24.,Diameter,FMath::Clamp((D-150000.)/150000.,0.,1.));}
void UFlightlineRunwayLights::BeginPlay(){
 Super::BeginPlay();bValidation=FParse::Param(FCommandLine::Get(),TEXT("FlightlineRunwayLightValidation"));
 // Existing authored geometry endpoints. CL is enabled only for historically verified 04R/22L and 15R/33L.
 Runways={{{0,-800},{1029,2077},46,true,true},{{-209,-29},{599,2232},46,false,true},{{-91,-277},{1983,219},46,false,true},{{-945,-183},{292,-1074},30,false,true},{{262,1664},{811,1110},30,false,false},{{-502,1784},{1663,-400},46,true,true}};
 auto Material=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Flightline/Materials/M_RunwayLamp.M_RunwayLamp"));
 if(!Material){UE_LOG(LogTemp,Error,TEXT("Runway lamps unavailable: create_runway_light_material.py must be run before cook."));return;}
 auto Make=[&](const TCHAR* Path,UMaterialInterface* Mat){auto* Mesh=NewObject<UInstancedStaticMeshComponent>(GetOwner());Mesh->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,Path));Mesh->SetMobility(EComponentMobility::Movable);Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);Mesh->SetCastShadow(false);Mesh->SetCullDistances(0,5000000);Mesh->SetMaterial(0,Mat);GetOwner()->AddInstanceComponent(Mesh);Mesh->RegisterComponent();return Mesh;};
 Lamps=Make(TEXT("/Engine/BasicShapes/Sphere.Sphere"),Material);Lamps->SetNumCustomDataFloats(3);
 auto HousingMat=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Flightline/Materials/M_C172Metal.M_C172Metal"));Housings=Make(TEXT("/Engine/BasicShapes/Cube.Cube"),HousingMat);
 auto Add=[&](int32 R,int32 Kind,int32 Index,float Station,float Lateral){const auto& Runway=Runways[R];const FVector2D Direction=(Runway.B-Runway.A).GetSafeNormal(),Right(-Direction.Y,Direction.X);const FVector2D P=Runway.A+Direction*Station+Right*Lateral;FFixture F;F.Position=FVector(P.Y*100,P.X*100,18+(Kind==0?32:(Kind==1?3:16)));F.Runway=R;F.Kind=Kind;F.Index=Index;F.Station=Station;Fixtures.Add(F);Lamps->AddInstance(FTransform(FQuat::Identity,F.Position,FVector(.24,.24,.10)),true);Housings->AddInstance(FTransform(FQuat::Identity,F.Position-FVector(0,0,9),FVector(.30,.30,.08)),true);};
 for(int32 R=0;R<Runways.Num();++R){const auto& Runway=Runways[R];const float Length=(Runway.B-Runway.A).Size();const int32 Edges=FMath::CeilToInt(Length/60.96f);for(int32 I=0;I<=Edges;++I)for(int32 Side:{-1,1})Add(R,0,I,Length*I/Edges,Side*(Runway.Width*.5f+1.5f));for(int32 End=0;End<2;++End)for(int32 I=0;I<8;++I)Add(R,2,I,End?Length:0,(I-3.5f)*(Runway.Width/8));if(Runway.bCenterline)for(int32 I=1;I<FMath::FloorToInt(Length/15.24f);++I)Add(R,1,I,I*15.24f,0);}
 UE_LOG(LogTemp,Log,TEXT("RUNWAY_LIGHTS fixtures=%d components=2 pointlights=0 source=FAA_AIM existing_endpoint_geometry"),Fixtures.Num());UpdateHeights();UpdateColors(GetOwner()->GetActorLocation());
}
void UFlightlineRunwayLights::BuildRunwaySurfaces(){
 if(!GroundSampler||Runways.IsEmpty())return;
 RunwaySurfaces.SetNumZeroed(Runways.Num());auto* Mat=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Flightline/Materials/M_RunwayAsphalt.M_RunwayAsphalt"));if(!Mat)return;
 for(int32 R=0;R<Runways.Num();++R){if(RunwaySurfaces[R])continue;const auto& RW=Runways[R];const FVector2D D=(RW.B-RW.A).GetSafeNormal(),Side(-D.Y,D.X);const int32 Pieces=FMath::CeilToInt((RW.B-RW.A).Size()/3.);const int32 AcrossPieces=FMath::CeilToInt(RW.Width/3.f),Columns=AcrossPieces+1;TArray<FVector> V,N;TArray<FVector2D> UV;TArray<int32> Indices;bool Valid=true;
 for(int32 I=0;I<=Pieces;++I){const FVector2D Center=FMath::Lerp(RW.A,RW.B,double(I)/Pieces);for(int32 J=0;J<=AcrossPieces;++J){const FVector2D P=Center+Side*(RW.Width*(double(J)/AcrossPieces-.5));float H;if(!GroundSampler(P.X,P.Y,H)||!FMath::IsFinite(H)){Valid=false;break;}V.Add(FVector(P.Y*100,P.X*100,(H+.18)*100));N.Add(FVector::UpVector);UV.Add(FVector2D(double(J)/AcrossPieces,double(I)/Pieces));}if(!Valid)break;if(I>0)for(int32 J=0;J<AcrossPieces;++J){const int32 B=(I-1)*Columns+J;Indices.Append({B,B+Columns+1,B+1,B,B+Columns,B+Columns+1});}}

 if(!Valid)continue;auto* Mesh=NewObject<UProceduralMeshComponent>(GetOwner());Mesh->SetAbsolute(true,true,true);Mesh->SetWorldTransform(FTransform::Identity);Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);Mesh->SetCastShadow(false);auto* SurfaceMaterial=UMaterialInstanceDynamic::Create(Mat,this);SurfaceMaterial->SetScalarParameterValue(TEXT("RunwayWear"),1);SurfaceMaterial->SetVectorParameterValue(TEXT("RunwayDimensions"),FLinearColor(RW.Width/32.f,(RW.B-RW.A).Size()/32.,0,0));Mesh->SetMaterial(0,SurfaceMaterial);Mesh->CreateMeshSection_LinearColor(0,V,Indices,N,UV,TArray<FLinearColor>(),TArray<FProcMeshTangent>(),false);// Independent original painted strips follow the same sampled elevation as asphalt.
 TArray<FVector> Paint,Normals;TArray<FVector2D> PaintUV;TArray<int32> PaintIndices;
 auto PaintQuad=[&](double Start,double End,double Lateral,double Width){TArray<FVector> Quad;const FVector2D Corners[]={RW.A+D*Start+Side*(Lateral-Width*.5),RW.A+D*Start+Side*(Lateral+Width*.5),RW.A+D*End+Side*(Lateral+Width*.5),RW.A+D*End+Side*(Lateral-Width*.5)};for(const auto& P:Corners){const double Station=FVector2D::DotProduct(P-RW.A,D),Across=FMath::Clamp(FVector2D::DotProduct(P-RW.A,Side)/RW.Width+.5,0.,1.);const double Sample=FMath::Clamp(Station/(RW.B-RW.A).Size()*Pieces,0.,double(Pieces));const int32 Row=FMath::Min(FMath::FloorToInt(Sample),Pieces-1);const double T=Sample-Row,U=Across*AcrossPieces;const int32 Column=FMath::Min(FMath::FloorToInt(U),AcrossPieces-1),B=Row*Columns+Column;const double X=U-Column,Z0=V[B].Z,Z1=V[B+1].Z,Z2=V[B+Columns].Z,Z3=V[B+Columns+1].Z;const double Z=X>=T?Z0+(Z1-Z0)*X+(Z3-Z1)*T:Z0+(Z3-Z2)*X+(Z2-Z0)*T;Quad.Add(FVector(P.Y*100,P.X*100,Z+3));}const int32 B=Paint.Num();Paint.Append(Quad);for(int32 K=0;K<4;++K){Normals.Add(FVector::UpVector);PaintUV.Add(FVector2D::ZeroVector);}PaintIndices.Append({B,B+2,B+1,B,B+3,B+2});};
 const double Length=(RW.B-RW.A).Size();auto Stripe=[&](double Start,double End,double Lateral,double Width){const double Step=Length/Pieces;for(double S=Start;S<End-.0001;){const double E=FMath::Min(End,(FMath::FloorToDouble(S/Step+.000001)+1)*Step);PaintQuad(S,E,Lateral,Width);S=E;}};for(double S=40;S<Length-40;S+=60)Stripe(S,FMath::Min(S+30,Length-40),0,.9);
 for(int32 SideSign:{-1,1})for(double S=0;S<Length;S+=12)Stripe(S,FMath::Min(S+12,Length),SideSign*(RW.Width*.5-1),.9);
 for(int32 End=0;End<2;++End)for(int32 S:{-3,-2,-1,1,2,3})Stripe(End?Length-35:10,End?Length-10:35,S*RW.Width/9.,1.5);
 auto* White=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Flightline/Materials/M_RunwayPaint.M_RunwayPaint"),nullptr,LOAD_NoWarn);if(!White)White=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Flightline/Materials/M_White.M_White"));if(White){Mesh->SetMaterial(1,White);Mesh->CreateMeshSection_LinearColor(1,Paint,PaintIndices,Normals,PaintUV,TArray<FLinearColor>(),TArray<FProcMeshTangent>(),false);}
 GetOwner()->AddInstanceComponent(Mesh);Mesh->RegisterComponent();RunwaySurfaces[R]=Mesh;
 }
}
void UFlightlineRunwayLights::UpdateHeights(){
 BuildRunwaySurfaces();
 if(!Lamps||!Housings)return;
 for(int32 I=0;I<Fixtures.Num();++I){auto& F=Fixtures[I];float Height=0;
  // No implicit sea-level fallback: only the parent may explicitly provide a
  // legacy flat0m callback within the old rendered Boston region.
  if(GroundSampler&&GroundSampler(F.Position.Y/100,F.Position.X/100,Height)&&FMath::IsFinite(Height)){F.LastGroundHeight=Height;F.bGroundAvailable=true;}
  // Retain a previously measured static airport elevation when its terrain tile streams out.
  Height=F.LastGroundHeight;
  FVector Position=F.Position;if(F.bGroundAvailable)Position.Z+=Height*100;
  FVector LampSize=F.bGroundAvailable?FVector(.24,.24,F.Kind==1?.04:.10):FVector::ZeroVector;
  if(F.Kind==2&&F.bGroundAvailable){FTransform Existing;Lamps->GetInstanceTransform(I,Existing,true);if(Existing.GetScale3D().X>.24)LampSize=Existing.GetScale3D();}
  const FVector HousingSize=F.bGroundAvailable?FVector(.30,.30,F.Kind==1?.025:.08):FVector::ZeroVector;
  // Position stores immutable local fixture offset, preventing1Hz height accumulation.
  Lamps->UpdateInstanceTransform(I,FTransform(FQuat::Identity,Position,LampSize),true,false,true);
  Housings->UpdateInstanceTransform(I,FTransform(FQuat::Identity,Position-FVector(0,0,F.Kind==1?2:9),HousingSize),true,false,true);
 }Lamps->MarkRenderStateDirty();Housings->MarkRenderStateDirty();
}
void UFlightlineRunwayLights::UpdateColors(const FVector& Viewer){
 if(!Lamps)return;const FVector2D V(Viewer.Y/100,Viewer.X/100);
 for(int32 I=0;I<Fixtures.Num();++I){const auto& F=Fixtures[I];const auto& R=Runways[F.Runway];const FVector2D D=(R.B-R.A).GetSafeNormal();const float Length=(R.B-R.A).Size();const float ViewStation=FVector2D::DotProduct(V-R.A,D);const bool FromA=ViewStation<=F.Station;const float Remaining=FromA?Length-F.Station:F.Station;
 FLinearColor Color=F.Kind==0?EdgeColor(Remaining,Length):(F.Kind==1?CenterColor(Remaining,FromA?F.Index:FMath::FloorToInt(Length/15.24f)-F.Index):EndColor(F.Station<Length*.5f?ViewStation<0:ViewStation>Length));
 // Steady screen-size threshold LOD: navigation assistance, never through terrain.
 if(F.Kind==2&&F.bGroundAvailable){FTransform Pose;Lamps->GetInstanceTransform(I,Pose,true);const double Distance=FVector::Distance(Viewer,Pose.GetLocation());const double Size=LocatorDiameterCm(Distance)/100.;Pose.SetScale3D(FVector(Size,Size,Size));Lamps->UpdateInstanceTransform(I,Pose,true,false,true);}
 if(!R.bHighIntensity)Color*=.55f;for(int32 Channel=0;Channel<3;++Channel)Lamps->SetCustomDataValue(I,Channel,Color.Component(Channel),false);
 }Lamps->MarkRenderStateDirty();
}
void UFlightlineRunwayLights::TickComponent(float Dt,ELevelTick Type,FActorComponentTickFunction* Function){Super::TickComponent(Dt,Type,Function);UpdateAge+=Dt;HeightUpdateAge+=Dt;if(HeightUpdateAge>=1){HeightUpdateAge=0;UpdateHeights();}ValidationAge+=Dt;if(bValidation)UpdateDiagnostic();if(UpdateAge<.1f)return;UpdateAge=0;FVector View=GetOwner()->GetActorLocation();if(auto* PC=GetWorld()->GetFirstPlayerController()){FRotator Rotation;PC->GetPlayerViewPoint(View,Rotation);}UpdateColors(View);}
void UFlightlineRunwayLights::UpdateDiagnostic(){
 if(!Lamps)return;
 if(!DiagnosticCamera&&ValidationAge>=3)if(auto* PC=GetWorld()->GetFirstPlayerController()){DiagnosticCamera=GetWorld()->SpawnActor<ACameraActor>();auto* Camera=DiagnosticCamera->GetCameraComponent();Camera->SetFieldOfView(65);Camera->PostProcessSettings.bOverride_MotionBlurAmount=true;Camera->PostProcessSettings.MotionBlurAmount=0;Camera->PostProcessSettings.bOverride_AutoExposureMinBrightness=true;Camera->PostProcessSettings.AutoExposureMinBrightness=1;Camera->PostProcessSettings.bOverride_AutoExposureMaxBrightness=true;Camera->PostProcessSettings.AutoExposureMaxBrightness=1;Camera->PostProcessSettings.bOverride_BloomIntensity=true;Camera->PostProcessSettings.BloomIntensity=.6f;GetWorld()->Exec(GetWorld(),TEXT("r.DepthOfFieldQuality 0"));PC->SetViewTarget(DiagnosticCamera);for(TActorIterator<AActor> It(GetWorld());It;++It){TArray<UDirectionalLightComponent*> Suns;It->GetComponents(Suns);for(auto* Sun:Suns){Sun->SetWorldRotation(FRotator(12,-110,0));Sun->SetIntensity(.025f);}TArray<USkyLightComponent*> Skies;It->GetComponents(Skies);for(auto* Sky:Skies)Sky->SetIntensity(.05f);}}
 if(!DiagnosticCamera)return;
 const auto& R=Runways[0];const FVector2D D=(R.B-R.A).GetSafeNormal();const float Length=(R.B-R.A).Size();const int32 Phase=ValidationAge<12?0:(ValidationAge<17?1:(ValidationAge<22?2:3));const float Station=Phase==0?-350:(Phase==1?Length+350:(Phase==2?Length-450:-32186.88f));const FVector2D XY=R.A+D*Station;const FVector Location(XY.Y*100,XY.X*100,Phase==3?200000:(Phase==2?3500:10000));const FVector2D Look=R.A+D*(Phase==0?500:(Phase==1?Length-500:Length));const FVector Target(Look.Y*100,Look.X*100,0);DiagnosticCamera->SetActorLocation(Location);DiagnosticCamera->SetActorRotation((Target-Location).Rotation());
 if(CaptureIndex<4&&ValidationAge>=10+CaptureIndex*5){const FString Folder=FPaths::Combine(FPaths::ProjectSavedDir(),TEXT("Validation"));IFileManager::Get().MakeDirectory(*Folder,true);FScreenshotRequest::RequestScreenshot(FPaths::Combine(Folder,FString::Printf(TEXT("runway-light-%d.png"),CaptureIndex)),false,false);++CaptureIndex;}
 if(ValidationAge>=35){auto Report=MakeShared<FJsonObject>();Report->SetNumberField(TEXT("fixtures"),Fixtures.Num());Report->SetNumberField(TEXT("instanced_components"),2);Report->SetNumberField(TEXT("point_lights"),0);Report->SetNumberField(TEXT("screenshots_requested"),CaptureIndex);Report->SetStringField(TEXT("scope"),TEXT("FAA color rules; original approximate Logan mesh endpoints, historic lighting features; current survey/displaced thresholds unverified."));FString Text;FJsonSerializer::Serialize(Report,TJsonWriterFactory<>::Create(&Text));FFileHelper::SaveStringToFile(Text,*FPaths::Combine(FPaths::ProjectSavedDir(),TEXT("Validation/unreal-runway-lighting.json")));FPlatformMisc::RequestExit(false);}
}
#if WITH_DEV_AUTOMATION_TESTS
#include "Misc/AutomationTest.h"
#include "Engine/Engine.h"
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FFlightlineRunwayLightRules,TEXT("Flightline.Scenery.RunwayLightColors"),EAutomationTestFlags::EditorContext|EAutomationTestFlags::EngineFilter)
bool FFlightlineRunwayLightRules::RunTest(const FString&){TestEqual(TEXT("Nearby threshold retains24cm size"),UFlightlineRunwayLights::LocatorDiameterCm(100000),24.);TestTrue(TEXT("20statute-mile locator has stable angular diameter"),FMath::IsNearlyEqual(UFlightlineRunwayLights::LocatorDiameterCm(3218688)/3218688,.0015,1e-8));TestTrue(TEXT("Locator scale bounded"),UFlightlineRunwayLights::LocatorDiameterCm(1e9)<=6000);TestTrue(TEXT("Edge white before caution region"),UFlightlineRunwayLights::EdgeColor(610,3000).Equals(FLinearColor::White));TestTrue(TEXT("Edge yellow within 2000ft"),UFlightlineRunwayLights::EdgeColor(609,3000).G<.9f);TestTrue(TEXT("Short runway caution is only half length"),UFlightlineRunwayLights::EdgeColor(451,900).Equals(FLinearColor::White));TestTrue(TEXT("Centerline last1000ft red"),UFlightlineRunwayLights::CenterColor(304,0).G<.1);TestTrue(TEXT("Centerline middle caution alternates white"),UFlightlineRunwayLights::CenterColor(600,0).Equals(FLinearColor::White));TestTrue(TEXT("Centerline middle caution alternates red"),UFlightlineRunwayLights::CenterColor(600,1).G<.1);TestTrue(TEXT("Centerline normal white"),UFlightlineRunwayLights::CenterColor(915,1).Equals(FLinearColor::White));TestTrue(TEXT("Threshold outward green"),UFlightlineRunwayLights::EndColor(true).G>.9);TestTrue(TEXT("Runway end inward red"),UFlightlineRunwayLights::EndColor(false).R>.9);
 // These tests inspect actual CPU instance transforms, not GPU rendering.
 // Keep a normal world scene, but leave these CPU-only components unregistered
 // so they never enqueue render-proxy work. Packaged captures cover GPU rendering.
 const auto Options=UWorld::InitializationValues().AllowAudioPlayback(false).CreatePhysicsScene(false).CreateNavigation(false).CreateAISystem(false);
 UWorld* World=UWorld::CreateWorld(EWorldType::Game,false,NAME_None,nullptr,true,ERHIFeatureLevel::Num,&Options);
 if(!TestNotNull(TEXT("Runway fixture world"),World))return false;GEngine->CreateNewWorldContext(EWorldType::Game).SetCurrentWorld(World);
 AActor* Owner=World->SpawnActor<AActor>();auto* Lights=NewObject<UFlightlineRunwayLights>(Owner);Owner->AddInstanceComponent(Lights);
 auto* Cube=LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Cube.Cube"));
 for(auto** Target:{&Lights->Lamps,&Lights->Housings}){*Target=NewObject<UInstancedStaticMeshComponent>(Owner);(*Target)->SetStaticMesh(Cube);Owner->AddInstanceComponent(*Target);}
 for(int32 Kind=0;Kind<3;++Kind){UFlightlineRunwayLights::FFixture F;F.Kind=Kind;F.Position=FVector(1000,2000,Kind==0?32:(Kind==1?3:16));Lights->Fixtures.Add(F);Lights->Lamps->AddInstance(FTransform::Identity);Lights->Housings->AddInstance(FTransform::Identity);}
 float Terrain=35;bool Available=true;bool CoordinatesCorrect=true;
 Lights->SetGroundSampler([&](float E,float N,float& H){CoordinatesCorrect&=FMath::IsNearlyEqual(E,20.f)&&FMath::IsNearlyEqual(N,10.f);H=Terrain;return Available;});
 FTransform Lamp,Housing;Lights->Lamps->GetInstanceTransform(0,Lamp,true);TestTrue(TEXT("Edge lamp follows35m ground plus32cm fixture"),FMath::IsNearlyEqual(Lamp.GetLocation().Z,3532.,.01));
 Lights->Lamps->GetInstanceTransform(1,Lamp,true);TestTrue(TEXT("Centerline lamp is flush3cm above measured ground"),FMath::IsNearlyEqual(Lamp.GetLocation().Z,3503.,.01));
 Lights->Housings->GetInstanceTransform(1,Housing,true);TestTrue(TEXT("Flush housing follows measured ground"),FMath::IsNearlyEqual(Housing.GetLocation().Z,3501.,.01));
 Lights->Lamps->GetInstanceTransform(2,Lamp,true);TestTrue(TEXT("End lamp uses16cm fixture offset"),FMath::IsNearlyEqual(Lamp.GetLocation().Z,3516.,.01));
 TestTrue(TEXT("Ground sampler receives east/north rather than Unreal north/east"),CoordinatesCorrect);
 Lights->UpdateHeights();Lights->Lamps->GetInstanceTransform(1,Lamp,true);TestTrue(TEXT("Repeated height update does not accumulate terrain elevation"),FMath::IsNearlyEqual(Lamp.GetLocation().Z,3503.,.01));
 Terrain=42;Lights->UpdateHeights();Lights->Lamps->GetInstanceTransform(1,Lamp,true);TestTrue(TEXT("Streaming terrain update relocates existing fixture"),FMath::IsNearlyEqual(Lamp.GetLocation().Z,4203.,.01));
 Available=false;Lights->UpdateHeights();Lights->Lamps->GetInstanceTransform(1,Lamp,true);TestTrue(TEXT("Streamed-out terrain retains previously measured airport elevation"),FMath::IsNearlyEqual(Lamp.GetLocation().Z,4203.,.01));Lights->Fixtures[1].bGroundAvailable=false;Lights->UpdateHeights();Lights->Lamps->GetInstanceTransform(1,Lamp,true);TestTrue(TEXT("Never-sampled terrain hides fixture rather than inventing elevation"),Lamp.GetScale3D().IsNearlyZero());
 Lights->Runways.Add({FVector2D(0,0),FVector2D(0,120),30,false,true});Lights->SetGroundSampler([](float,float,float& H){H=12;return true;});Lights->BuildRunwaySurfaces();TestEqual(TEXT("Terrain-conforming runway surface created"),Lights->RunwaySurfaces.Num(),1);if(Lights->RunwaySurfaces.Num()&&Lights->RunwaySurfaces[0]){auto* Section=Lights->RunwaySurfaces[0]->GetProcMeshSection(0);TestTrue(TEXT("Asphalt follows measured12m elevation plus18cm"),Section&&Section->ProcVertexBuffer.Num()>0&&FMath::IsNearlyEqual(Section->ProcVertexBuffer[0].Position.Z,1218.,.01));if(Section&&Section->ProcIndexBuffer.Num()>=3){const auto& Vert=Section->ProcVertexBuffer;const auto& Ix=Section->ProcIndexBuffer;TestTrue(TEXT("Runway triangles face upward under Unreal clockwise convention"),FVector::CrossProduct(Vert[Ix[1]].Position-Vert[Ix[0]].Position,Vert[Ix[2]].Position-Vert[Ix[0]].Position).Z<0);}
FLinearColor Dimensions;auto* Paving=Lights->RunwaySurfaces[0]->GetMaterial(0);TestTrue(TEXT("30m by120m runway keeps32m paving scale"),Paving&&Paving->GetVectorParameterValue(FMaterialParameterInfo(TEXT("RunwayDimensions")),Dimensions)&&FMath::IsNearlyEqual(Dimensions.R,30.f/32)&&FMath::IsNearlyEqual(Dimensions.G,120.f/32));TestNotNull(TEXT("Visible painted markings section"),Lights->RunwaySurfaces[0]->GetProcMeshSection(1));}
 Owner->Destroy();World->DestroyWorld(false);GEngine->DestroyWorldContext(World);return true;}
#endif

