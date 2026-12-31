#include "FlightlineEnemyF16.h"
#include "CoreMinimal.h"
#include "Components/SceneComponent.h"
#include "GameFramework/Actor.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "ProceduralMeshComponent.h"
#if WITH_DEV_AUTOMATION_TESTS
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "Misc/AutomationTest.h"
#endif

namespace {
struct FSurface {
 TArray<FVector> Points,Normals;
 TArray<int32> Indices;
 TArray<FVector2D> UV;
 TArray<FLinearColor> Colors;
 TArray<FProcMeshTangent> Tangents;
 int32 Vertex(const FVector& P,const FVector& N,const FVector& T,FVector2D Tex){
  const int32 Id=Points.Add(P);Normals.Add(N);Tangents.Emplace((T-N*FVector::DotProduct(N,T)).GetSafeNormal(),false);UV.Add(Tex);Colors.Add(FLinearColor::White);return Id;
 }
 void Quad(int32 A,int32 B,int32 C,int32 D){
  auto Tri=[&](int32 I,int32 J,int32 K){
   const FVector Cross=FVector::CrossProduct(Points[J]-Points[I],Points[K]-Points[I]);
   if(Cross.SizeSquared()<1.e-10)return;
   // UE front faces are clockwise, independently of the authored smooth normals.
   if(FVector::DotProduct(Cross,Normals[I]+Normals[J]+Normals[K])>0)Swap(J,K);
   Indices.Append({I,J,K});
  };
  Tri(A,B,C);Tri(A,C,D);
 }
 void Install(UProceduralMeshComponent* Mesh,int32 Id,UMaterialInterface* Material)const{
  if(Indices.IsEmpty())return;
  Mesh->CreateMeshSection_LinearColor(Id,Points,Indices,Normals,UV,Colors,Tangents,false);Mesh->SetMaterial(Id,Material);
 }
};

struct FRing {double X,Z,Width,Height;};
// Smooth interpolation in X with bounded dimensions at sharp ends. Cross sections
// use a superellipse for the squared-off chin intake and an ellipse for the body.
void Loft(FSurface& Out,TArrayView<const FRing> Rings,double From,double To,int32 Sides,int32 Steps,double Roundness=1.,bool Invert=false,double Petals=0.){
 auto Section=[&](double U){
  const double T=FMath::Clamp(U,0.,1.)*(Rings.Num()-1);const int32 I=FMath::Min(FMath::FloorToInt(T),Rings.Num()-2);const double F=T-I;
  const FRing& A=Rings[FMath::Max(I-1,0)],&B=Rings[I],&C=Rings[I+1],&D=Rings[FMath::Min(I+2,Rings.Num()-1)];
  auto Smooth=[&](double FRing::*Member){const double V=FMath::CubicInterp(B.*Member,(C.*Member-A.*Member)*.5,C.*Member,(D.*Member-B.*Member)*.5,F);return FMath::Clamp(V,FMath::Min(B.*Member,C.*Member),FMath::Max(B.*Member,C.*Member));};
  return FRing{FMath::Lerp(B.X,C.X,F),Smooth(&FRing::Z),Smooth(&FRing::Width),Smooth(&FRing::Height)};
 };
 auto Pos=[&](double U,double A){const FRing R=Section(U);auto Shape=[&](double V){return FMath::Sign(V)*FMath::Pow(FMath::Abs(V),Roundness);};const double Rib=Petals*FMath::Sin(PI*FMath::Clamp(U,0.,1.))*FMath::Cos(A*15);return FVector(R.X,(R.Width+Rib)*Shape(FMath::Cos(A)),R.Z+(R.Height+Rib)*Shape(FMath::Sin(A)));};
 const int32 Base=Out.Points.Num();
 for(int32 I=0;I<=Steps;++I)for(int32 J=0;J<=Sides;++J){
  const double U=double(I)/Steps,V=double(J)/Sides,A=FMath::Lerp(From,To,V);
  const FVector P=Pos(U,A);
  // Normalize derivatives separately before crossing. Their raw magnitudes are
  // tiny at the nose/seat tips, even when their directions are well conditioned.
  const FVector Along=(Pos(U+.0005,A)-Pos(U-.0005,A)).GetSafeNormal(1.e-16),Around=(Pos(U,A+.0005)-Pos(U,A-.0005)).GetSafeNormal(1.e-16);
  FVector N=FVector::CrossProduct(Around,Along).GetSafeNormal();if(Rings.Last().X<Rings[0].X)N=-N;
  Out.Vertex(P,Invert?-N:N,Along,FVector2D((P.X-Rings[0].X)/200.,V));
 }
 for(int32 I=0;I<Steps;++I)for(int32 J=0;J<Sides;++J){const int32 A=Base+I*(Sides+1)+J,B=A+Sides+1;Out.Quad(A,A+1,B+1,B);}
}

struct FWing {double Span,Lead,Trail,Z,Depth;};
constexpr FWing Wing[]={{69,352,-382,17,16},{102,309,-375,16,16},{144,199,-365,14,13},{210,83,-356,12,10},{300,0,-336,11,8},{401,-80,-316,9,5},{484,-146,-292,8,3},{490,-155,-284,8,2.4}};
constexpr FWing Tail[]={{49,-367,-673,12,11},{101,-406,-669,13,8},{184,-469,-653,15,6},{238,-527,-631,16,3},{250,-538,-623,16,2}};
constexpr FWing Fin[]={{53,-316,-681,0,23},{83,-345,-665,0,20},{118,-392,-653,0,16},{180,-443,-639,0,12},{260,-499,-623,0,8},{329,-549,-607,0,5},{347,-563,-602,0,3}};
constexpr FRing Radome[]={{450,16,67,63},{500,15,57,54},{560,13,43,39},{622,9,29,26},{676,6,17,14},{721,3,6.5,5},{740,2,1,1}};
// Closed cambered sections: root-to-tip loft for wing, stabilator and fin.
void Foil(FSurface& Upper,FSurface& Lower,TArrayView<const FWing> Rings,int Side,bool Vertical=false,FSurface* Hinge=nullptr,bool CapTip=true){
 constexpr int Sides=20;
 auto P=[&](int I,double A){const auto& R=Rings[I];const double U=(1-FMath::Cos(A))*.5;const double Thickness=FMath::Sin(A)*R.Depth*(1.25-.78*U);const double Camber=R.Depth*.12*4*U*(1-U);const double X=FMath::Lerp(R.Lead,R.Trail,U);return Vertical?FVector(X,Thickness,R.Span):FVector(X,Side*R.Span,R.Z+Thickness+Camber);};
 auto Face=[&](FSurface& Out,int From,int To,bool Top){
  const int32 Base=Out.Points.Num(),Count=To-From+1;
  for(int I=0;I<Rings.Num();++I)for(int J=From;J<=To;++J){
   const double A=2*PI*J/Sides;const FVector L=(P(I,A+.001)-P(I,A-.001)).GetSafeNormal(1.e-16),Span=(P(FMath::Min(I+1,Rings.Num()-1),A)-P(FMath::Max(0,I-1),A)).GetSafeNormal(1.e-16);
   FVector N=FVector::CrossProduct(Span,L).GetSafeNormal();if(Vertical)N=-N;else if(Side<0)N=-N;
   // The normals above are anchored by the positive-thickness surface.
   if(J!=From&&J!=To&&((Vertical?N.Y:N.Z)>0)!=Top)N=-N;
   Out.Vertex(P(I,A),N,L,FVector2D((1-FMath::Cos(A))*.5,Rings[I].Span/400.));
  }
  for(int I=0;I<Rings.Num()-1;++I)for(int J=0;J<Count-1;++J){const int A=Base+I*Count+J,B=A+Count;Out.Quad(A,A+1,B+1,B);}
 };
 Face(Upper,0,Sides/2,true);Face(Lower,Sides/2,Sides,false);
 if(Hinge&&Rings.Num()>4){
  // Trace a narrow, recessed-looking control-surface joint over the actual
  // airfoil triangles. At close range it reads as a seam, not a painted stripe.
  for(int FaceSign:{-1,1}){
   const int Start=Hinge->Points.Num();
   const int From=2,To=Rings.Num()-2;
   for(int I=From;I<=To;++I){
    const auto& R=Rings[I];
    for(double Edge:{-.60,.60}){
     const double Angle=FaceSign*FMath::Acos(1.-2.*(.73+Edge/(R.Lead-R.Trail)));
     const double Segment=Angle*Sides/(2*PI);const int J=FMath::FloorToInt(Segment);
     const FVector P0=P(I,J*2*PI/Sides),P1=P(I,(J+1)*2*PI/Sides);
     const FVector N=Vertical?FVector(0,FaceSign,0):FVector(0,0,FaceSign);
     Hinge->Vertex(FMath::Lerp(P0,P1,Segment-J)+N*.24,N,FVector::ForwardVector,FVector2D(I,Edge));
    }
   }
   for(int I=0;I<To-From;++I){const int A=Start+2*I;Hinge->Quad(A,A+1,A+3,A+2);}
  }
 }
 if(!CapTip)return;
 const int I=Rings.Num()-1;const FVector N=Vertical?FVector::UpVector:FVector(0,Side,0);
 const int Center=Upper.Vertex((P(I,0)+P(I,PI))*.5,N,FVector::ForwardVector,FVector2D(.5,0));
 for(int J=0;J<Sides;++J){const int A=Upper.Vertex(P(I,2*PI*J/Sides),N,FVector::ForwardVector,FVector2D(0,0)),B=Upper.Vertex(P(I,2*PI*(J+1)/Sides),N,FVector::ForwardVector,FVector2D(1,0));Upper.Quad(Center,A,B,B);}
}

// Independent closed trailing-edge pieces use the same section profile as the wing.
void ClippedFoil(FSurface& Upper,FSurface& Lower,TArrayView<const FWing> Rings,int Side,double U0,double U1){
 auto P=[&](int I,double U,int Sign){const auto& R=Rings[I];U=FMath::Clamp(U,0.,1.);return FVector(FMath::Lerp(R.Lead,R.Trail,U),Side*R.Span,R.Z+Sign*FMath::Sqrt(4*U*(1-U))*R.Depth*(1.25-.78*U)+R.Depth*.12*4*U*(1-U));};
 constexpr int Steps=16;
 for(int Sign:{1,-1}){auto& Out=Sign>0?Upper:Lower;const int Base=Out.Points.Num();
  for(int I=0;I<Rings.Num();++I)for(int J=0;J<=Steps;++J){const double U=FMath::Lerp(U0,U1,(1-FMath::Cos(PI*J/Steps))*.5);const FVector Along=(P(I,U+.0001,Sign)-P(I,U-.0001,Sign)).GetSafeNormal();const FVector Span=(P(FMath::Min(I+1,Rings.Num()-1),U,Sign)-P(FMath::Max(0,I-1),U,Sign)).GetSafeNormal();FVector N=FVector::CrossProduct(Span,Along).GetSafeNormal();if(N.Z*Sign<0)N=-N;Out.Vertex(P(I,U,Sign),N,Along,FVector2D(U,Rings[I].Span/400.));}
  for(int I=0;I<Rings.Num()-1;++I)for(int J=0;J<Steps;++J){const int A=Base+I*(Steps+1)+J,B=A+Steps+1;Out.Quad(A,A+1,B+1,B);}
 }
 auto Cap=[&](FVector A,FVector B,FVector C,FVector D,FVector N){int V=Upper.Vertex(A,N,(B-A).GetSafeNormal(),FVector2D(0,0));Upper.Vertex(B,N,(B-A).GetSafeNormal(),FVector2D(1,0));Upper.Vertex(C,N,(B-A).GetSafeNormal(),FVector2D(1,1));Upper.Vertex(D,N,(B-A).GetSafeNormal(),FVector2D(0,1));Upper.Quad(V,V+1,V+2,V+3);};
 for(int I:{0,Rings.Num()-1})for(int J=0;J<Steps;++J){double A=FMath::Lerp(U0,U1,double(J)/Steps),B=FMath::Lerp(U0,U1,double(J+1)/Steps);Cap(P(I,A,1),P(I,B,1),P(I,B,-1),P(I,A,-1),FVector(0,(I==0?-1:1)*Side,0));}
 for(double U:{U0,U1})for(int I=0;I<Rings.Num()-1;++I)Cap(P(I,U,1),P(I+1,U,1),P(I+1,U,-1),P(I,U,-1),FVector(U==U0?1:-1,0,0));
}
FVector AileronAxis(int Side){return FVector(-39.56,Side*257.,-5.).GetSafeNormal();}
FVector AileronPivot(int Side){return FVector(-232.5,Side*272.5,11.5);}
UMaterialInterface* Paint(AActor* Owner,const TCHAR* Base,FLinearColor Tint){
 const FString Path=FString::Printf(TEXT("/Game/Flightline/Materials/%s.%s"),Base,Base);
 if(auto* Material=LoadObject<UMaterialInterface>(nullptr,*Path)){
  auto* Instance=UMaterialInstanceDynamic::Create(Material,Owner);Instance->SetVectorParameterValue(TEXT("Color"),Tint);return Instance;
 }
 return nullptr;
}
}

void FlightlineEnemyF16::Build(AActor* Opponent,USceneComponent* Root){
 if(!Opponent||!Root)return;
 auto* Mesh=NewObject<UProceduralMeshComponent>(Opponent,TEXT("F16AdversaryAirframe"));Mesh->SetupAttachment(Root);Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);Mesh->RegisterComponent();
 auto* UpperPaint=Paint(Opponent,TEXT("M_C172Panel"),FLinearColor(.135f,.155f,.167f));
 auto* LowerPaint=Paint(Opponent,TEXT("M_C172Panel"),FLinearColor(.235f,.25f,.26f));
 auto* NosePaint=Paint(Opponent,TEXT("M_C172Panel"),FLinearColor(.14f,.149f,.152f));
 auto* DuctPaint=Paint(Opponent,TEXT("M_C172Panel"),FLinearColor(.034f,.039f,.041f));
 auto* NozzlePaint=Paint(Opponent,TEXT("M_C172Metal"),FLinearColor(.11f,.10f,.083f));
 auto* Black=Paint(Opponent,TEXT("M_C172Panel"),FLinearColor(.012f,.015f,.018f));
 // This exterior shell reads as dark coated polycarbonate at combat distance.
 // The ownship canopy still uses its separate translucent cockpit material.
 auto* Lens=Paint(Opponent,TEXT("M_C172Glass"),FLinearColor(.026f,.074f,.112f));
 FSurface Top,Bottom,Nose,Duct,Exhaust,Cockpit,Glass;

 // The airframe terminates in a dedicated nozzle and a separately painted radome.
 const FRing Body[]={{-682,0,57,59},{-610,2,72,68},{-520,8,77,75},{-410,11,80,75},{-305,12,92,76},{-165,11,117,77},{-30,9,130,83},{95,8,123,90},{220,11,95,91},{345,16,78,76},{450,16,67,63}};
 Loft(Top,Body,0,PI,24,52);Loft(Bottom,Body,PI,2*PI,24,52);Loft(Nose,Radome,0,2*PI,48,30);

 // Blended forward root extension, swept clipped wing and independent stabilators.
 const FWing Ventral[]={{23,-462,-638,-35,4},{54,-503,-632,-63,3},{78,-557,-618,-92,2.7}};
 for(int Side:{-1,1}){Foil(Top,Bottom,Wing,Side,false,&Duct);Foil(Top,Bottom,Tail,Side);Foil(Bottom,Bottom,Ventral,Side);}
 Foil(Top,Top,Fin,1,true,&Duct);
 // Two narrow skin joints at matched body stations, excluding the portions
 // buried by the fin or cockpit. Their width is intentionally millimetric.
 const FRing RadomeSeam[]={{449.4,16,67.24,63.24},{450.6,16,67.24,63.24}};
 const FRing RearSeam[]={{-520.6,8,77.28,75.28},{-519.4,8,77.28,75.28}};
 Loft(Duct,RadomeSeam,-.87,2.98,37,1);Loft(Duct,RearSeam,-.86,2.9,37,1);

 // Chin inlet, radiused lip and recessed dark duct. No painted black disc on the lip.
 const FRing InletOuter[]={{-155,-61,47,22},{-70,-81,66,36},{38,-99,73,47},{148,-107,73,49},{244,-103,73,46},{281,-97,69,43},{291,-96,66,41},{287,-96,61,37}};
 const FRing InletInner[]={{127,-83,2,2},{155,-91,37,24},{213,-94,52,30},{267,-96,59,35},{287,-96,61,37}};
 Loft(Bottom,InletOuter,0,2*PI,40,36,.66);Loft(Duct,InletInner,0,2*PI,40,25,.67,true);

 // Contoured convergent nozzle with visible petal corrugation and dark flame tube.
 const FRing Nozzle[]={{-748,0,49,49},{-744,0,54,54},{-724,0,58,59},{-704,0,59,60},{-682,0,57,59}};
 const FRing Pipe[]={{-748,0,49,49},{-725,0,47,47},{-701,0,44,44},{-673,0,43,43},{-654,0,4,4}};
 Loft(Exhaust,Nozzle,0,2*PI,90,20,1.,false,1.55);Loft(Duct,Pipe,0,2*PI,48,18,1.,true);

 // Rounded rubber sill follows the bubble contour rather than using a flat
 // surface plate. The seat is lowered so it cannot protrude into the glazing.
 const FRing Deck[]={{58,84,2,2},{97,83,36,4},{154,82,51,4},{217,82,53,4},{276,81,51,4},{328,79,45,4},{380,77,36,4},{425,76,4,2}};
 const FRing Canopy[]={{58,84,2,4},{97,83,34,34},{154,82,49,55},{217,82,51,66},{276,81,49,67},{328,79,43,57},{380,77,34,34},{425,76,4,4}};
 const FRing Seat[]={{119,98,2,2},{128,98,14,14},{153,98,17,17},{169,98,12,13},{177,98,2,2}};
 Loft(Cockpit,Deck,0,2*PI,28,21);Loft(Cockpit,Seat,0,2*PI,24,12);Loft(Glass,Canopy,0,PI,36,40);

 Top.Install(Mesh,0,UpperPaint);Bottom.Install(Mesh,1,LowerPaint);Nose.Install(Mesh,2,NosePaint);Duct.Install(Mesh,3,DuctPaint);Exhaust.Install(Mesh,4,NozzlePaint);Cockpit.Install(Mesh,5,Black);
 auto* Glazing=NewObject<UProceduralMeshComponent>(Opponent,TEXT("F16AdversaryBubbleCanopy"));Glazing->SetupAttachment(Root);Glazing->SetCastShadow(false);Glazing->SetCollisionEnabled(ECollisionEnabled::NoCollision);Glazing->RegisterComponent();Glass.Install(Glazing,0,Lens);
}

void FlightlineEnemyF16::BuildPilotExterior(AActor* Pilot,USceneComponent* Root,TArray<USceneComponent*>* Controls){
 if(!Pilot||!Root)return;
 auto* Mesh=NewObject<UProceduralMeshComponent>(Pilot,TEXT("F16OwnshipExterior"));
 Mesh->SetupAttachment(Root);Mesh->SetRelativeLocation(FVector(-215,-23,-70));Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);Mesh->RegisterComponent();
 auto* PaintTop=Paint(Pilot,TEXT("M_C172Panel"),FLinearColor(.135f,.155f,.167f));
 auto* PaintBottom=Paint(Pilot,TEXT("M_C172Panel"),FLinearColor(.235f,.25f,.26f));
 auto* PaintNose=Paint(Pilot,TEXT("M_C172Panel"),FLinearColor(.14f,.149f,.152f));
 FSurface Top,Bottom,Nose;
 if(Controls)Controls->Reset();
 const TArray<FWing> Inner={Wing[0],Wing[1],Wing[2]},Middle={Wing[2],Wing[3],Wing[4],Wing[5]},Outer={Wing[5],Wing[6],Wing[7]};
 for(int Side:{-1,1}){
  Foil(Top,Bottom,Inner,Side,false,nullptr,false);ClippedFoil(Top,Bottom,Middle,Side,0,.728);Foil(Top,Bottom,Outer,Side);
  auto Moving=[&](const TCHAR* Name,FSurface& A,FSurface& B,FVector Pivot){auto* C=NewObject<UProceduralMeshComponent>(Pilot,*FString::Printf(TEXT("%s_%s"),Name,Side<0?TEXT("Left"):TEXT("Right")));C->SetupAttachment(Mesh);C->SetRelativeLocation(Pivot);C->SetCollisionEnabled(ECollisionEnabled::NoCollision);C->SetCastShadow(false);for(auto& P:A.Points)P-=Pivot;for(auto& P:B.Points)P-=Pivot;C->RegisterComponent();A.Install(C,0,PaintTop);B.Install(C,1,PaintBottom);return C;};
  FSurface A,B;ClippedFoil(A,B,Middle,Side,.732,1);auto* Flap=Moving(TEXT("OwnshipAileron"),A,B,AileronPivot(Side));if(Controls)Controls->Add(Flap);
 }
 for(int Side:{-1,1}){FSurface A,B;Foil(A,B,Tail,Side);const FVector Pivot(-500,Side*100,13);for(auto& P:A.Points)P-=Pivot;for(auto& P:B.Points)P-=Pivot;auto* C=NewObject<UProceduralMeshComponent>(Pilot,*FString::Printf(TEXT("OwnshipStabilator_%s"),Side<0?TEXT("Left"):TEXT("Right")));C->SetupAttachment(Mesh);C->SetRelativeLocation(Pivot);C->SetCollisionEnabled(ECollisionEnabled::NoCollision);C->SetCastShadow(false);C->RegisterComponent();A.Install(C,0,PaintTop);B.Install(C,1,PaintBottom);if(Controls)Controls->Add(C);}

 Foil(Top,Top,Fin,1,true);
 // Forward deck begins well ahead of the pilot. There is no surrounding opaque
 // fuselage, and no second canopy; the existing interior keeps its own glazing.
 constexpr FRing ForwardDeck[]={{345,16,78,76},{390,16,73,71},{450,16,67,63}};
 Loft(Top,ForwardDeck,0,PI,20,12);Loft(Nose,Radome,0,2*PI,32,24);
 Top.Install(Mesh,0,PaintTop);Bottom.Install(Mesh,1,PaintBottom);Nose.Install(Mesh,2,PaintNose);
}

void FlightlineEnemyF16::AnimatePilotControls(const TArray<USceneComponent*>& Controls,float Left,float Right,float Elevator){
 if(Controls.Num()!=4)return;
 auto Angle=[](float V){return FMath::DegreesToRadians(FMath::Clamp(FMath::IsFinite(V)?V:0.f,-25.f,25.f));};
 if(Controls[0])Controls[0]->SetRelativeRotation(FQuat(AileronAxis(-1),Angle(Left)));
 if(Controls[1])Controls[1]->SetRelativeRotation(FQuat(AileronAxis(1),-Angle(Right)));
 for(int I=2;I<4;++I)if(Controls[I])Controls[I]->SetRelativeRotation(FQuat(FVector::RightVector,-Angle(Elevator)));
}

#if WITH_DEV_AUTOMATION_TESTS
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FFlightlineEnemyMeshCheck,"Flightline.Combat.F16AdversaryMesh",EAutomationTestFlags::EditorContext|EAutomationTestFlags::EngineFilter)
bool FFlightlineEnemyMeshCheck::RunTest(const FString&){
 const auto Options=UWorld::InitializationValues().AllowAudioPlayback(false).CreatePhysicsScene(false).CreateNavigation(false).CreateAISystem(false);
 auto* World=UWorld::CreateWorld(EWorldType::Game,false,NAME_None,nullptr,true,ERHIFeatureLevel::Num,&Options);if(!World)return false;
 GEngine->CreateNewWorldContext(EWorldType::Game).SetCurrentWorld(World);
 auto* Airframe=World->SpawnActor<AActor>();auto* Root=NewObject<USceneComponent>(Airframe);Airframe->SetRootComponent(Root);Root->RegisterComponent();
 FlightlineEnemyF16::Build(Airframe,Root);
 TArray<UProceduralMeshComponent*> Meshes;Airframe->GetComponents(Meshes);FBox Bounds(ForceInit);int32 Triangles=0;
 TestEqual(TEXT("Airframe and canopy components are both registered"),Meshes.Num(),2);
 for(auto* Mesh:Meshes){
  TestTrue(TEXT("Visual meshes do not interfere with ballistic collision"),Mesh->GetCollisionEnabled()==ECollisionEnabled::NoCollision);
  for(int32 Index=0;Index<Mesh->GetNumSections();++Index){
   const FString Label=FString::Printf(TEXT("%s[%d]"),*Mesh->GetName(),Index);
   const auto* Section=Mesh->GetProcMeshSection(Index);if(!Section||Section->ProcIndexBuffer.IsEmpty()){AddError(Label+TEXT(" has no indexed geometry"));continue;}
   TestNotNull(Label+TEXT(" material"),Mesh->GetMaterial(Index));
   const auto& Vertices=Section->ProcVertexBuffer;const auto& Indices=Section->ProcIndexBuffer;Triangles+=Indices.Num()/3;
   int32 InvalidPositions=0,InvalidNormals=0,InvalidTangents=0,BadIndices=0,DegenerateFaces=0,ReversedFaces=0;
   for(const auto& V:Vertices){
    if(V.Position.ContainsNaN())++InvalidPositions;else Bounds+=V.Position;
    if(V.Normal.ContainsNaN()||!FMath::IsNearlyEqual(V.Normal.SizeSquared(),1.,1.e-4))++InvalidNormals;
    if(V.Tangent.TangentX.ContainsNaN()||!FMath::IsNearlyEqual(V.Tangent.TangentX.SizeSquared(),1.,1.e-4)||FMath::Abs(FVector::DotProduct(V.Normal,V.Tangent.TangentX))>1.e-4)++InvalidTangents;
   }
   for(int32 I=0;I+2<Indices.Num();I+=3){
    const uint32 A=Indices[I],B=Indices[I+1],C=Indices[I+2];
    if(A>=uint32(Vertices.Num())||B>=uint32(Vertices.Num())||C>=uint32(Vertices.Num())){++BadIndices;continue;}
    const FVector Cross=FVector::CrossProduct(Vertices[B].Position-Vertices[A].Position,Vertices[C].Position-Vertices[A].Position);
    const FVector N=Vertices[A].Normal+Vertices[B].Normal+Vertices[C].Normal;
    if(Cross.IsNearlyZero(1.e-7))++DegenerateFaces;
    if(FVector::DotProduct(Cross,N)>1.e-6)++ReversedFaces;
   }
   TestEqual(Label+TEXT(" invalid positions"),InvalidPositions,0);
   TestEqual(Label+TEXT(" invalid normals"),InvalidNormals,0);
   TestEqual(Label+TEXT(" invalid tangents"),InvalidTangents,0);
   TestEqual(Label+TEXT(" out-of-bounds indices"),BadIndices,0);
   TestEqual(Label+TEXT(" degenerate faces"),DegenerateFaces,0);
   TestEqual(Label+TEXT(" reversed faces"),ReversedFaces,0);
  }
 }
 TestTrue(TEXT("Clean airframe matches published length and span"),Bounds.GetSize().X>1450&&Bounds.GetSize().X<1540&&Bounds.GetSize().Y>960&&Bounds.GetSize().Y<1010);
 TestTrue(TEXT("Visual meshes remain within the encounter triangle budget"),Triangles>3000&&Triangles<30000);
 auto* Own=World->SpawnActor<AActor>();auto* OwnRoot=NewObject<USceneComponent>(Own);Own->SetRootComponent(OwnRoot);OwnRoot->RegisterComponent();TArray<USceneComponent*> Controls;
 FlightlineEnemyF16::BuildPilotExterior(Own,OwnRoot,&Controls);TestEqual(TEXT("Two independently moving ailerons and two stabilators"),Controls.Num(),4);
 FlightlineEnemyF16::AnimatePilotControls(Controls,21.5,-21.5,-25);
 if(Controls.Num()==4){
  const FVector Left=Controls[0]->GetRelativeRotation().RotateVector(FVector(-50,0,0)),Right=Controls[1]->GetRelativeRotation().RotateVector(FVector(-50,0,0));
  TestTrue(TEXT("Right roll lowers left trailing edge"),Left.Z<0);TestTrue(TEXT("Right roll raises right trailing edge"),Right.Z>0);
  TestTrue(TEXT("Pitch up raises stabilator trailing edge"),Controls[2]->GetRelativeRotation().RotateVector(FVector(-50,0,0)).Z>0);
  FlightlineEnemyF16::AnimatePilotControls(Controls,0,0,0);for(auto* C:Controls)TestTrue(TEXT("Neutral surfaces restore neutral geometry"),C->GetRelativeRotation().IsNearlyZero());
 }
 TArray<UProceduralMeshComponent*> OwnMeshes;Own->GetComponents(OwnMeshes);
 for(auto* C:OwnMeshes)for(int S=0;S<C->GetNumSections();++S)if(auto* Section=C->GetProcMeshSection(S))for(const auto& V:Section->ProcVertexBuffer){TestFalse(TEXT("Animated ownship vertices finite"),V.Position.ContainsNaN());TestFalse(TEXT("Animated ownship normals finite"),V.Normal.ContainsNaN());}
 GEngine->DestroyWorldContext(World);World->DestroyWorld(false);return true;
}
#endif
