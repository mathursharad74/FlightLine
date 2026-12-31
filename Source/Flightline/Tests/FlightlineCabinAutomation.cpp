#include "Misc/AutomationTest.h"
#include "FlightlinePawn.h"
#include "FlightlineCockpit.h"
#include "Components/SceneComponent.h"
#include "ProceduralMeshComponent.h"
#include "Engine/World.h"
#include "Engine/Engine.h"

#if WITH_DEV_AUTOMATION_TESTS
namespace {
struct FCabinTriangle { FVector A,B,C; };
// Two-sided triangle intersection: verifies the actual rendered shell mesh,
// independently of its deliberately disabled physical collision settings.
bool CabinRayHit(const FVector& Origin,const FVector& Direction,const TArray<FCabinTriangle>& Triangles)
{
 const FVector D=Direction.GetSafeNormal();
 for(const auto& T:Triangles){
  const FVector E1=T.B-T.A,E2=T.C-T.A,P=FVector::CrossProduct(D,E2);
  const double Det=FVector::DotProduct(E1,P);if(FMath::Abs(Det)<1.e-8)continue;
  const double Inv=1./Det;const FVector S=Origin-T.A;
  const double U=FVector::DotProduct(S,P)*Inv;if(U<-.000001||U>1.000001)continue;
  const FVector Q=FVector::CrossProduct(S,E1);const double V=FVector::DotProduct(D,Q)*Inv;
  if(V<-.000001||U+V>1.000001)continue;
  const double Distance=FVector::DotProduct(E2,Q)*Inv;
  if(Distance>.01&&Distance<500.)return true;
 }
 return false;
}
}
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FFlightlineCabinShellAutomation,"Flightline.Cockpit.OpaqueCabinCoverage",EAutomationTestFlags::EditorContext|EAutomationTestFlags::EngineFilter)
bool FFlightlineCabinShellAutomation::RunTest(const FString& Parameters)
{
 const UWorld::InitializationValues Options=UWorld::InitializationValues().AllowAudioPlayback(false).CreatePhysicsScene(false).CreateNavigation(false).CreateAISystem(false);
 UWorld* World=UWorld::CreateWorld(EWorldType::Game,false,NAME_None,nullptr,true,ERHIFeatureLevel::Num,&Options);
 if(!TestNotNull(TEXT("Cabin test world"),World))return false;
 GEngine->CreateNewWorldContext(EWorldType::Game).SetCurrentWorld(World);
 AFlightlinePawn* Pawn=World->SpawnActor<AFlightlinePawn>();
 if(!TestNotNull(TEXT("Cabin test pawn"),Pawn)){World->DestroyWorld(false);GEngine->DestroyWorldContext(World);return false;}
 // No BeginPlay and no solver: initialize the same cockpit used by the game.
 Pawn->FindComponentByClass<UFlightlineCockpit>()->Initialize(Pawn->GetRootComponent());
 TArray<UProceduralMeshComponent*> Meshes;Pawn->GetComponents<UProceduralMeshComponent>(Meshes);
 TArray<FCabinTriangle> Triangles,WindowFrames;USceneComponent* Mount=nullptr;
 for(auto* Mesh:Meshes){
  const FString Name=Mesh->GetName();if(Name.Contains(TEXT("Glass"))||Name.Contains(TEXT("Lens")))continue;
  if(auto* Parent=Mesh->GetAttachParent();Parent&&Parent->GetName()==TEXT("FixedCockpitMount"))Mount=Parent;const FTransform Transform=Mesh->GetComponentTransform();
  for(int32 SectionIndex=0;SectionIndex<Mesh->GetNumSections();++SectionIndex){
   const FProcMeshSection* Section=Mesh->GetProcMeshSection(SectionIndex);if(!Section||!Section->bSectionVisible)continue;
   for(int32 I=0;I+2<Section->ProcIndexBuffer.Num();I+=3){
    FCabinTriangle T;T.A=Transform.TransformPosition(Section->ProcVertexBuffer[Section->ProcIndexBuffer[I]].Position);
    T.B=Transform.TransformPosition(Section->ProcVertexBuffer[Section->ProcIndexBuffer[I+1]].Position);
    T.C=Transform.TransformPosition(Section->ProcVertexBuffer[Section->ProcIndexBuffer[I+2]].Position);Triangles.Add(T);
    if(Name.Contains(TEXT("WindowFrame"))||Name.Contains(TEXT("RubberWindowSeal")))WindowFrames.Add(T);
   }
  }
 }
 TestTrue(TEXT("Actual opaque procedural shell contains triangles"),Triangles.Num()>20);
 TArray<FVector> Leans={FVector::ZeroVector};for(int32 X:{-1,1})for(int32 Y:{-1,1})for(int32 Z:{-1,1})Leans.Add(FVector(X*18,Y*22,Z*12));
 // The upper/left lean can leave the eye only 9.5 cm from a door window.
 // A steep side/down ray deliberately targets opaque sill or floor, not glass.
 const FVector Directions[]={FVector(0,0,-1),FVector(0,0,1),FVector(1,0,-2),FVector(0,-1,-6),FVector(0,1,-6),FVector(-1,0,-2)};
 const TCHAR* Names[]={TEXT("floor"),TEXT("roof"),TEXT("forward footwell"),TEXT("left lower wall"),TEXT("right lower wall"),TEXT("rear lower cabin")};
 for(int32 EyeIndex=0;EyeIndex<Leans.Num();++EyeIndex){
  const FVector Eye=Pawn->HeadMount->GetComponentLocation()+Leans[EyeIndex];
  for(int32 Ray=0;Ray<UE_ARRAY_COUNT(Directions);++Ray)TestTrue(FString::Printf(TEXT("Head position %d intersects opaque %s"),EyeIndex,Names[Ray]),CabinRayHit(Eye,Directions[Ray],Triangles));
  if(Mount){const FVector Header=Mount->GetComponentTransform().TransformPosition(FVector(57,23,54));TestTrue(FString::Printf(TEXT("Head position %d sealed windshield header"),EyeIndex),CabinRayHit(Eye,Header-Eye,Triangles));}
  // Side photographs show solid sill, header and jamb bands, not a continuous
  // open aperture. Restrict these rays to frame meshes so seats/yokes cannot
  // accidentally make a missing frame test pass.
  if(Mount)for(float Side:{-46.5f,93.5f}){
   const FVector Targets[]={FVector(0,Side,-35),FVector(0,Side,40),FVector(-56,Side,0),FVector(64,Side,28),FVector(-102,Side,40),FVector(-102,Side,-35)};
   for(int32 I=0;I<UE_ARRAY_COUNT(Targets);++I){const FVector Target=Mount->GetComponentTransform().TransformPosition(Targets[I]);TestTrue(FString::Printf(TEXT("Head %d %s window frame band %d"),EyeIndex,Side<0?TEXT("left"):TEXT("right"),I),CabinRayHit(Eye,Target-Eye,WindowFrames));}
  }
 }
 AddInfo(TEXT("Coverage samples nine legal eye positions: 63 cabin rays and 108 side-window frame rays. Glass openings excluded. Frame rays use only frame/seal triangles. This is not proof for every angle or rendering condition."));
 World->DestroyWorld(false);GEngine->DestroyWorldContext(World);return true;
}
#endif


