#include "Misc/AutomationTest.h"
#include "FlightlinePawn.h"
#include "FlightlineCockpit.h"
#include "ProceduralMeshComponent.h"
#include "KismetProceduralMeshLibrary.h"
#include "Engine/World.h"
#include "Engine/Engine.h"
#include "Materials/Material.h"

#if WITH_DEV_AUTOMATION_TESTS
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FFlightlineMeshIntegrityAutomation,"Flightline.Cockpit.RenderMeshIntegrity",EAutomationTestFlags::EditorContext|EAutomationTestFlags::EngineFilter)
bool FFlightlineMeshIntegrityAutomation::RunTest(const FString& Parameters)
{
 // Ground the winding convention in Epic's own generated mesh, independently
 // of the cockpit builder and this test's cross-product calculation.
 TArray<FVector> ReferenceV,ReferenceN;TArray<int32> ReferenceI;TArray<FVector2D> ReferenceUV;TArray<FProcMeshTangent> ReferenceT;
 UKismetProceduralMeshLibrary::GenerateBoxMesh(FVector(1),ReferenceV,ReferenceI,ReferenceN,ReferenceUV,ReferenceT);
 const FVector EngineFace=FVector::CrossProduct(ReferenceV[ReferenceI[2]]-ReferenceV[ReferenceI[0]],ReferenceV[ReferenceI[1]]-ReferenceV[ReferenceI[0]]).GetSafeNormal();
 TestTrue(TEXT("Triangle convention agrees with Epic GenerateBoxMesh"),FVector::DotProduct(EngineFace,ReferenceN[ReferenceI[0]])>.99);
 const auto Options=UWorld::InitializationValues().AllowAudioPlayback(false).CreatePhysicsScene(false).CreateNavigation(false).CreateAISystem(false);
 UWorld* World=UWorld::CreateWorld(EWorldType::Game,false,NAME_None,nullptr,true,ERHIFeatureLevel::Num,&Options);
 if(!TestNotNull(TEXT("Mesh validation world"),World))return false;
 GEngine->CreateNewWorldContext(EWorldType::Game).SetCurrentWorld(World);
 AFlightlinePawn* Pawn=World->SpawnActor<AFlightlinePawn>();
 if(!TestNotNull(TEXT("Mesh validation pawn"),Pawn)){World->DestroyWorld(false);GEngine->DestroyWorldContext(World);return false;}
 Pawn->FindComponentByClass<UFlightlineCockpit>()->Initialize(Pawn->GetRootComponent());
 TArray<UProceduralMeshComponent*> Meshes;Pawn->GetComponents<UProceduralMeshComponent>(Meshes);
 int32 VertexCount=0,TriangleCount=0;
 for(auto* Mesh:Meshes)for(int32 S=0;S<Mesh->GetNumSections();++S){
  const auto* Section=Mesh->GetProcMeshSection(S);if(!Section||!Section->bSectionVisible)continue;
  const FString Prefix=FString::Printf(TEXT("%s section %d"),*Mesh->GetName(),S);
  UMaterialInterface* Material=Mesh->GetMaterial(S);
  TestTrue(Prefix+TEXT(" assigned cockpit material rather than engine fallback"),Material && Material->GetMaterial()->GetPathName().StartsWith(TEXT("/Game/Flightline/Materials/")));
  int32 InvalidVertices=0,InvalidIndices=0,DegenerateTriangles=0,ReversedNormals=0;
  for(const auto& V:Section->ProcVertexBuffer){
   ++VertexCount;
   const FVector T=V.Tangent.TangentX;
   // A parallel tangent/normal basis produces unstable normal-map shading.
   if(V.Position.ContainsNaN()||V.Normal.ContainsNaN()||T.ContainsNaN()||
      !FMath::IsFinite(V.UV0.X)||!FMath::IsFinite(V.UV0.Y)||
      !FMath::IsNearlyEqual(V.Normal.SizeSquared(),1.,.02)||
      !FMath::IsNearlyEqual(T.SizeSquared(),1.,.02)||
      FMath::Abs(FVector::DotProduct(V.Normal,T))>.05)++InvalidVertices;
  }
  TestEqual(Prefix+TEXT(" finite positions/UVs and orthonormal shading basis"),InvalidVertices,0);
  TestEqual(Prefix+TEXT(" complete triangle index triples"),Section->ProcIndexBuffer.Num()%3,0);
  for(int32 I=0;I+2<Section->ProcIndexBuffer.Num();I+=3){
   ++TriangleCount;
   const uint32 A=Section->ProcIndexBuffer[I],B=Section->ProcIndexBuffer[I+1],C=Section->ProcIndexBuffer[I+2];
   if(A>=uint32(Section->ProcVertexBuffer.Num())||B>=uint32(Section->ProcVertexBuffer.Num())||C>=uint32(Section->ProcVertexBuffer.Num())){++InvalidIndices;continue;}
   const auto& VA=Section->ProcVertexBuffer[A];const auto& VB=Section->ProcVertexBuffer[B];const auto& VC=Section->ProcVertexBuffer[C];
   const FVector Cross=FVector::CrossProduct(VC.Position-VA.Position,VB.Position-VA.Position);
   if(Cross.SizeSquared()<1.e-10){++DegenerateTriangles;continue;}
   // Smoothly varying normals need not equal the triangle normal. They must
   // share its hemisphere; hard edges and two-sided materials remain valid.
   const FVector N=Cross.GetSafeNormal();
   if(FVector::DotProduct(N,VA.Normal)<-.001||FVector::DotProduct(N,VB.Normal)<-.001||FVector::DotProduct(N,VC.Normal)<-.001)++ReversedNormals;
  }
  TestEqual(Prefix+TEXT(" valid indices"),InvalidIndices,0);
  TestEqual(Prefix+TEXT(" non-degenerate triangles"),DegenerateTriangles,0);
  TestEqual(Prefix+TEXT(" winding agrees with authored normals"),ReversedNormals,0);
 }
 TestTrue(TEXT("Actual cockpit procedural geometry inspected"),Meshes.Num()>10&&TriangleCount>100&&VertexCount>100);
 AddInfo(FString::Printf(TEXT("Inspected %d procedural components, %d vertices and %d triangles. This catches invalid topology and shading bases; visual capture still required for depth overlap, temporal artifacts and static imported meshes."),Meshes.Num(),VertexCount,TriangleCount));
 World->DestroyWorld(false);GEngine->DestroyWorldContext(World);return true;
}
#endif




