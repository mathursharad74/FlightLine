#include "FlightlineCockpit.h"
#include "Components/SceneComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/CanvasRenderTarget2D.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "GameFramework/Actor.h"
#include "Components/RectLightComponent.h"
#include "ProceduralMeshComponent.h"
#include "Algo/Reverse.h"
#include "CockpitLayout.h"

// Original geometry interpreted from classic analog C172 photographs. Coordinates
// are centimetres relative to the pilot mount: X forward, Y right, Z up.
UStaticMeshComponent* UFlightlineCockpit::Box(const FString& Name,FVector Position,FVector Size){
 auto* M=NewObject<UStaticMeshComponent>(GetOwner(),*Name);M->SetupAttachment(Mount);
 M->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Cube.Cube")));
 M->SetRelativeLocation(Position);M->SetRelativeScale3D(Size/100.f);
 M->SetCollisionEnabled(ECollisionEnabled::NoCollision);M->RegisterComponent();
 if(auto* B=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Flightline/Materials/M_C172Panel.M_C172Panel")))M->SetMaterial(0,B);
 return M;
}
void UFlightlineCockpit::Initialize(USceneComponent* AircraftRoot,FVector PilotOrigin){
 if(bFighter){InitializeFighter(AircraftRoot,PilotOrigin);return;}
 Mount=NewObject<USceneComponent>(GetOwner(),TEXT("FixedCockpitMount"));Mount->SetupAttachment(AircraftRoot);Mount->SetRelativeLocation(PilotOrigin+FVector(0,5.75f,0));Mount->SetRelativeScale3D(FVector(1,.75f,.75f));Mount->RegisterComponent();
 // Unreal uses clockwise front faces; preserve authored normals when uploading.
 auto Clockwise=[](TArray<int32>& T){for(int32 I=0;I+2<T.Num();I+=3)Swap(T[I+1],T[I+2]);};
 int32 Id=0;TMap<FString,UMaterialInstanceDynamic*> SurfaceMaterials;
 auto Paint=[&](UStaticMeshComponent* M,const TCHAR* Material,FLinearColor Color){
  FString Path=FString::Printf(TEXT("/Game/Flightline/Materials/%s.%s"),Material,Material);
  const FString Key=Path+Color.ToString();
  if(auto** Existing=SurfaceMaterials.Find(Key)){M->SetMaterial(0,*Existing);return;}
  if(auto* Base=LoadObject<UMaterialInterface>(nullptr,*Path)){auto* D=UMaterialInstanceDynamic::Create(Base,this);D->SetVectorParameterValue(TEXT("Color"),Color);SurfaceMaterials.Add(Key,D);M->SetMaterial(0,D);}
 };
 auto Part=[&](FVector P,FVector S,const TCHAR* Mat,FLinearColor Color){auto* M=Box(FString::Printf(TEXT("C172Part_%d"),Id++),P,S);Paint(M,Mat,Color);return M;};
 auto Round=[&](FVector P,FVector S,const TCHAR* Shape,const TCHAR* Mat,FLinearColor Color){
  auto* M=NewObject<UStaticMeshComponent>(GetOwner(),*FString::Printf(TEXT("C172Round_%d"),Id++));M->SetupAttachment(Mount);
  FString Path=FString::Printf(TEXT("/Engine/BasicShapes/%s.%s"),Shape,Shape);M->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,*Path));
  M->SetRelativeLocation(P);M->SetRelativeScale3D(S/100.f);M->SetCollisionEnabled(ECollisionEnabled::NoCollision);M->RegisterComponent();Paint(M,Mat,Color);return M;
 };
 // Build circular sections in mount coordinates. Rotating a scaled engine
 // cylinder under the anisotropically scaled cabin displaced its endpoints.
 auto Tube=[&](FVector A,FVector B,float Diameter,const TCHAR* Mat,FLinearColor Color){
  const FVector Axis=(B-A).GetSafeNormal();FVector U,V;Axis.FindBestAxisVectors(U,V);V=FVector::CrossProduct(Axis,U).GetSafeNormal();
  TArray<FVector> P,N;TArray<int32> T;TArray<FVector2D> UV;TArray<FLinearColor> C;TArray<FProcMeshTangent> Tangents;
  constexpr int32 Steps=32;
  for(int32 End=0;End<2;++End)for(int32 J=0;J<=Steps;++J){const float Angle=J*2*PI/Steps;const FVector Radial=U*FMath::Cos(Angle)+V*FMath::Sin(Angle);P.Add((End?B:A)+Radial*Diameter*.5f);N.Add(Radial);UV.Add(FVector2D(float(J)/Steps,End));C.Add(FLinearColor::White);Tangents.Add(FProcMeshTangent(-U*FMath::Sin(Angle)+V*FMath::Cos(Angle),false));}
  for(int32 J=0;J<Steps;++J){const int32 K=J+Steps+1;T.Append({J,J+1,K,J+1,K+1,K});}
  for(int32 End=0;End<2;++End){const int32 Center=P.Add(End?B:A);N.Add(End?Axis:-Axis);UV.Add(FVector2D(.5f,.5f));C.Add(FLinearColor::White);Tangents.Add(FProcMeshTangent(U,false));const int32 Start=P.Num();for(int32 J=0;J<=Steps;++J){const float Angle=J*2*PI/Steps;P.Add((End?B:A)+(U*FMath::Cos(Angle)+V*FMath::Sin(Angle))*Diameter*.5f);N.Add(End?Axis:-Axis);UV.Add(FVector2D(.5f+.5f*FMath::Cos(Angle),.5f+.5f*FMath::Sin(Angle)));C.Add(FLinearColor::White);Tangents.Add(FProcMeshTangent(U,false));}for(int32 J=0;J<Steps;++J)if(End)T.Append({Center,Start+J,Start+J+1});else T.Append({Center,Start+J+1,Start+J});}
  auto* M=NewObject<UProceduralMeshComponent>(GetOwner(),*FString::Printf(TEXT("SmoothTube_%d"),Id++));M->SetupAttachment(Mount);Clockwise(T);M->CreateMeshSection_LinearColor(0,P,T,N,UV,C,Tangents,false);M->SetCollisionEnabled(ECollisionEnabled::NoCollision);M->RegisterComponent();const FString Path=FString::Printf(TEXT("/Game/Flightline/Materials/%s.%s"),Mat,Mat),Key=Path+Color.ToString();if(auto** Existing=SurfaceMaterials.Find(Key))M->SetMaterial(0,*Existing);else if(auto* Base=LoadObject<UMaterialInterface>(nullptr,*Path)){auto* D=UMaterialInstanceDynamic::Create(Base,this);D->SetVectorParameterValue(TEXT("Color"),Color);SurfaceMaterials.Add(Key,D);M->SetMaterial(0,D);}return M;
 };
 const FLinearColor Panel(.34f,.35f,.33f),Vinyl(.026f,.03f,.034f),Cream(.62f,.58f,.47f),Dark(.028f,.031f,.033f),Metal(.35f,.36f,.34f);
 // Continuous inward-facing cabin surfaces, with real window apertures rather
 // than disconnected cubes. Coordinates stay in the fixed cockpit mount space.
 auto Surface=[&](const TCHAR* Name,const TArray<FVector>& Boundary,const TCHAR* Material,FLinearColor Color){
  auto* Mesh=NewObject<UProceduralMeshComponent>(GetOwner(),Name);Mesh->SetupAttachment(Mount);
  TArray<int32> Triangles;TArray<FVector> Normals;TArray<FVector2D> UV;TArray<FLinearColor> Colors;TArray<FProcMeshTangent> Tangents;
  const FVector N=FVector::CrossProduct(Boundary[1]-Boundary[0],Boundary[2]-Boundary[0]).GetSafeNormal();
  const FVector U=(Boundary[1]-Boundary[0]).GetSafeNormal(),V=FVector::CrossProduct(N,U).GetSafeNormal();
  for(const FVector& P:Boundary){Normals.Add(N);UV.Add(FVector2D(FVector::DotProduct(P-Boundary[0],U)/100.f,FVector::DotProduct(P-Boundary[0],V)/100.f));Colors.Add(FLinearColor::White);Tangents.Add(FProcMeshTangent(U,false));}
  // Ear clipping respects concave window shoulders; a vertex-zero fan drew
  // triangles outside their silhouette and produced visible triangular fins.
  TArray<FVector2D> Projected;TArray<int32> Remaining;
  for(int32 J=0;J<Boundary.Num();++J){Projected.Add(FVector2D(FVector::DotProduct(Boundary[J],U),FVector::DotProduct(Boundary[J],V)));Remaining.Add(J);}
  auto Cross2=[](FVector2D A,FVector2D B){return A.X*B.Y-A.Y*B.X;};
  double Area=0;for(int32 J=0;J<Projected.Num();++J)Area+=Cross2(Projected[J],Projected[(J+1)%Projected.Num()]);const double Sign=Area>=0?1:-1;
  while(Remaining.Num()>3){bool Found=false;for(int32 J=0;J<Remaining.Num();++J){const int32 A=Remaining[(J+Remaining.Num()-1)%Remaining.Num()],B=Remaining[J],D=Remaining[(J+1)%Remaining.Num()];if(Sign*Cross2(Projected[B]-Projected[A],Projected[D]-Projected[B])<=.00001)continue;bool Inside=false;for(int32 K:Remaining){if(K==A||K==B||K==D)continue;const FVector2D Q=Projected[K];if(Sign*Cross2(Projected[B]-Projected[A],Q-Projected[A])>=-.00001&&Sign*Cross2(Projected[D]-Projected[B],Q-Projected[B])>=-.00001&&Sign*Cross2(Projected[A]-Projected[D],Q-Projected[D])>=-.00001){Inside=true;break;}}if(Inside)continue;Triangles.Append({A,B,D});Remaining.RemoveAt(J);Found=true;break;}if(!Found){UE_LOG(LogTemp,Error,TEXT("Cannot triangulate cockpit surface %s"),Name);break;}}
  if(Remaining.Num()==3)Triangles.Append(Remaining);
  Clockwise(Triangles);Mesh->CreateMeshSection_LinearColor(0,Boundary,Triangles,Normals,UV,Colors,Tangents,false);
  Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);Mesh->RegisterComponent();
  const FString Path=FString::Printf(TEXT("/Game/Flightline/Materials/%s.%s"),Material,Material);
  const FString Key=Path+Color.ToString();UMaterialInstanceDynamic* D=nullptr;
  if(auto** Cached=SurfaceMaterials.Find(Key))D=*Cached;
  else if(auto* Base=LoadObject<UMaterialInterface>(nullptr,*Path)){D=UMaterialInstanceDynamic::Create(Base,this);D->SetVectorParameterValue(TEXT("Color"),Color);SurfaceMaterials.Add(Key,D);}
  if(D)Mesh->SetMaterial(0,D);return Mesh;
 };
 const FLinearColor Carpet(.35f,.32f,.27f);
 // Upholstery is a rounded rectangular volume, not a stretched sphere. Four
 // perimeter rings provide a softened seam and broad, believable flat cushions.
 auto Cushion=[&](FVector P,FVector Size,float Radius,FLinearColor Color,const TCHAR* Material=TEXT("M_C172Vinyl"),FRotator Rotation=FRotator::ZeroRotator){
  TArray<FVector> Vertices;TArray<int32> Tris;TArray<FVector> Normals;TArray<FVector2D> UV;TArray<FLinearColor> Colors;TArray<FProcMeshTangent> Tangents;
  const float HX=Size.X*.5f,HY=Size.Y*.5f,HZ=Size.Z*.5f;
  Radius=FMath::Min(Radius,FMath::Min(HX,HY)*.95f);
  const float Bevel=FMath::Min(FMath::Min(2.f,HZ*.35f),Radius*.5f);constexpr int32 CornerSteps=12,CurveCount=4*CornerSteps,RingCount=CurveCount+1;
  for(int32 Layer=0;Layer<4;++Layer){const float Inset=(Layer==0||Layer==3)?Bevel:0;
   const float Z=Layer==0?-HZ:Layer==1?-HZ+Bevel:Layer==2?HZ-Bevel:HZ;
   for(int32 Corner=0;Corner<4;++Corner)for(int32 J=0;J<CornerSteps;++J){const float Angle=(Corner*90.f+J*90.f/(CornerSteps-1))*PI/180;
    const float CX=(Corner==0||Corner==3)?HX-Radius:-HX+Radius,CY=Corner<2?HY-Radius:-HY+Radius;
    Vertices.Add(FVector(CX+FMath::Cos(Angle)*(Radius-Inset),CY+FMath::Sin(Angle)*(Radius-Inset),Z));
   }
   Vertices.Add(FVector(Vertices[Layer*RingCount]));
  }
  for(int32 Layer=0;Layer<3;++Layer)for(int32 J=0;J<CurveCount;++J){const int32 A=Layer*RingCount+J,B=A+1,C=A+RingCount,D=B+RingCount;Tris.Append({A,B,C,B,D,C});}
  const int32 Bottom=Vertices.Add(FVector(0,0,-HZ)),Top=Vertices.Add(FVector(0,0,HZ));
  // Duplicate cap rims so a broad upholstered surface remains planar rather
  // than inheriting radial normals from the vertical side wall.
  const int32 BottomRim=Vertices.Num();for(int32 J=0;J<RingCount;++J)Vertices.Add(FVector(Vertices[J]));
  const int32 TopRim=Vertices.Num();for(int32 J=0;J<RingCount;++J)Vertices.Add(FVector(Vertices[3*RingCount+J]));
  for(int32 J=0;J<CurveCount;++J){Tris.Append({Bottom,BottomRim+J+1,BottomRim+J,Top,TopRim+J,TopRim+J+1});}
  Normals.Init(FVector::ZeroVector,Vertices.Num());
  for(int32 J=0;J<Tris.Num();J+=3){const FVector N=FVector::CrossProduct(Vertices[Tris[J+1]]-Vertices[Tris[J]],Vertices[Tris[J+2]]-Vertices[Tris[J]]).GetSafeNormal();for(int32 K=0;K<3;++K)Normals[Tris[J+K]]+=N;}
  for(int32 Layer=0;Layer<4;++Layer){const int32 First=Layer*RingCount,Last=First+CurveCount;const FVector Seam=Normals[First]+Normals[Last];Normals[First]=Seam;Normals[Last]=Seam;}
  for(int32 First:{BottomRim,TopRim}){const FVector Seam=Normals[First]+Normals[First+CurveCount];Normals[First]=Seam;Normals[First+CurveCount]=Seam;}
  TArray<float> Perimeter;Perimeter.Add(0);for(int32 J=1;J<RingCount;++J)Perimeter.Add(Perimeter.Last()+FVector::Dist(Vertices[RingCount+J],Vertices[RingCount+J-1]));
  for(int32 J=0;J<Vertices.Num();++J){Normals[J].Normalize();const bool Side=J<4*RingCount;
   UV.Add(Side?FVector2D(Perimeter[J%RingCount]/45.f,Vertices[J].Z/45.f):FVector2D(Vertices[J].X/45.f,Vertices[J].Y/45.f));Colors.Add(FLinearColor::White);
   const FVector Tangent=Side?FVector(-Normals[J].Y,Normals[J].X,0).GetSafeNormal():(FVector::ForwardVector-Normals[J]*Normals[J].X).GetSafeNormal();Tangents.Add(FProcMeshTangent(Tangent.IsNearlyZero()?FVector::RightVector:Tangent,false));}
  for(int32 J=0;J<Vertices.Num();++J){Vertices[J]=Rotation.RotateVector(Vertices[J]);Normals[J]=Rotation.RotateVector(Normals[J]);Tangents[J]=FProcMeshTangent(Rotation.RotateVector(Tangents[J].TangentX),false);}
  auto* Mesh=NewObject<UProceduralMeshComponent>(GetOwner(),*FString::Printf(TEXT("TailoredUpholstery_%d"),Id++));Mesh->SetupAttachment(Mount);Mesh->SetRelativeLocation(P);
  Clockwise(Tris);Mesh->CreateMeshSection_LinearColor(0,Vertices,Tris,Normals,UV,Colors,Tangents,false);Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);Mesh->RegisterComponent();
  const FString Path=FString::Printf(TEXT("/Game/Flightline/Materials/%s.%s"),Material,Material);if(auto* Base=LoadObject<UMaterialInterface>(nullptr,*Path)){const FString Key=Path+Color.ToString();UMaterialInstanceDynamic* D=nullptr;if(auto** Cached=SurfaceMaterials.Find(Key))D=*Cached;else{D=UMaterialInstanceDynamic::Create(Base,this);D->SetVectorParameterValue(TEXT("Color"),Color);SurfaceMaterials.Add(Key,D);}Mesh->SetMaterial(0,D);}return Mesh;
 };
 // Smooth superellipsoids provide continuously curved injection-molded forms,
 // not a flat box with a small bevel. Exponent 1 is an ellipsoid; .7 retains
 // a restrained rounded-rectangular silhouette with visibly curved shoulders.
 auto SculptedSolid=[&](FVector Center,FVector Size,float Exponent,FLinearColor Color,const TCHAR* Mat){
  constexpr int32 Around=64,Latitude=24;const FVector Half=Size*.5f;
  auto SPow=[&](float V){return FMath::Sign(V)*FMath::Pow(FMath::Abs(V),Exponent);};
  const float Power=2.f/Exponent;
  TArray<FVector> P,N;TArray<int32> Tri;TArray<FVector2D> UV;TArray<FLinearColor> Colors;TArray<FProcMeshTangent> Tang;
  for(int32 I=1;I<Latitude;++I){const float A=-PI*.5f+I*PI/Latitude;
   for(int32 J=0;J<=Around;++J){const float B=J*2*PI/Around;
    const FVector Q(Half.X*SPow(FMath::Sin(A)),Half.Y*SPow(FMath::Cos(A))*SPow(FMath::Cos(B)),Half.Z*SPow(FMath::Cos(A))*SPow(FMath::Sin(B)));
    const FVector Normal=FVector(FMath::Sign(Q.X)*FMath::Pow(FMath::Abs(Q.X/Half.X),Power-1)/Half.X,FMath::Sign(Q.Y)*FMath::Pow(FMath::Abs(Q.Y/Half.Y),Power-1)/Half.Y,FMath::Sign(Q.Z)*FMath::Pow(FMath::Abs(Q.Z/Half.Z),Power-1)/Half.Z).GetSafeNormal();
    FVector T(0,-FMath::Sin(B),FMath::Cos(B));T=(T-Normal*FVector::DotProduct(T,Normal)).GetSafeNormal();
    P.Add(Q+Center);N.Add(Normal);UV.Add(FVector2D(float(J)/Around,float(I)/Latitude));Colors.Add(FLinearColor::White);Tang.Add(FProcMeshTangent(T,false));
   }
  }
  for(int32 I=0;I<Latitude-2;++I)for(int32 J=0;J<Around;++J){const int32 A=I*(Around+1)+J,B=A+Around+1;Tri.Append({A,A+1,B,A+1,B+1,B});}
  const int32 Front=P.Add(Center-FVector(Half.X,0,0));N.Add(FVector(-1,0,0));UV.Add(FVector2D(.5f,0));Colors.Add(FLinearColor::White);Tang.Add(FProcMeshTangent(0,1,0));
  const int32 Back=P.Add(Center+FVector(Half.X,0,0));N.Add(FVector(1,0,0));UV.Add(FVector2D(.5f,1));Colors.Add(FLinearColor::White);Tang.Add(FProcMeshTangent(0,1,0));
  for(int32 J=0;J<Around;++J){const int32 End=(Latitude-2)*(Around+1)+J;Tri.Append({Front,J,J+1,Back,End,End+1});}
  for(int32 I=0;I<Tri.Num();I+=3){const FVector Cross=FVector::CrossProduct(P[Tri[I+1]]-P[Tri[I]],P[Tri[I+2]]-P[Tri[I]]);if(FVector::DotProduct(Cross,N[Tri[I]]+N[Tri[I+1]]+N[Tri[I+2]])<0)Swap(Tri[I+1],Tri[I+2]);}
  auto* M=NewObject<UProceduralMeshComponent>(GetOwner(),*FString::Printf(TEXT("SculptedMoldedSolid_%d"),Id++));M->SetupAttachment(Mount);Clockwise(Tri);M->CreateMeshSection_LinearColor(0,P,Tri,N,UV,Colors,Tang,false);M->SetCollisionEnabled(ECollisionEnabled::NoCollision);M->RegisterComponent();
  const FString Path=FString::Printf(TEXT("/Game/Flightline/Materials/%s.%s"),Mat,Mat),Key=Path+Color.ToString();UMaterialInstanceDynamic* D=nullptr;
  if(auto** Cached=SurfaceMaterials.Find(Key))D=*Cached;else if(auto* Base=LoadObject<UMaterialInterface>(nullptr,*Path)){D=UMaterialInstanceDynamic::Create(Base,this);D->SetVectorParameterValue(TEXT("Color"),Color);SurfaceMaterials.Add(Key,D);}if(D)M->SetMaterial(0,D);return M;
 };
 Surface(TEXT("ContinuousCabinFloor"),{FVector(-158,-49,-130),FVector(105,-49,-130),FVector(105,96,-130),FVector(-158,96,-130)},TEXT("M_C172Fabric"),Carpet);
 Surface(TEXT("ClosedFirewall"),{FVector(105,-49,-130),FVector(105,-49,-8),FVector(105,96,-8),FVector(105,96,-130)},TEXT("M_C172Trim"),Cream);
 // A single analytic, smoothly shaded roof replaces six disconnected strips.
 constexpr int32 RoofSteps=48;TArray<float> RoofY,RoofZ;
 TArray<FVector> RoofVertices,RoofNormals;TArray<int32> RoofTriangles;TArray<FVector2D> RoofUV;TArray<FLinearColor> RoofColors;TArray<FProcMeshTangent> RoofTangents;
 for(int32 J=0;J<=RoofSteps;++J){const float Y=-49.f+145.f*J/RoofSteps,T=(Y-23.5f)/72.5f,Z=57.f-9.f*T*T;RoofY.Add(Y);RoofZ.Add(Z);const FVector N=FVector(0,-18.f*T/72.5f,-1).GetSafeNormal();for(float X:{-158.f,57.f}){RoofVertices.Add(FVector(X,Y,Z));RoofNormals.Add(N);RoofUV.Add(FVector2D((X+158)/100.f,(Y+49)/100.f));RoofColors.Add(FLinearColor::White);RoofTangents.Add(FProcMeshTangent(1,0,0));}}
 for(int32 J=0;J<RoofSteps;++J){const int32 A=J*2;RoofTriangles.Append({A,A+2,A+1,A+1,A+2,A+3});}
 auto* Roof=NewObject<UProceduralMeshComponent>(GetOwner(),TEXT("SmoothContinuousHeadliner"));Roof->SetupAttachment(Mount);Clockwise(RoofTriangles);Roof->CreateMeshSection_LinearColor(0,RoofVertices,RoofTriangles,RoofNormals,RoofUV,RoofColors,RoofTangents,false);Roof->SetCollisionEnabled(ECollisionEnabled::NoCollision);Roof->RegisterComponent();
 if(auto* Base=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Flightline/Materials/M_C172Headliner.M_C172Headliner"))){auto* D=UMaterialInstanceDynamic::Create(Base,this);D->SetVectorParameterValue(TEXT("Color"),Cream);Roof->SetMaterial(0,D);}
 for(int32 J=0;J<RoofSteps;++J){
  // The windshield has a straight top while the roof is crowned. Fill the
  // curved header above that top; otherwise its centre leaves a 9 cm opening.
  const FString HeaderName=FString::Printf(TEXT("SealedWindscreenHeader_%d"),J);
  if(RoofZ[J]==48.f)Surface(*HeaderName,{FVector(57,RoofY[J],48),FVector(57,RoofY[J+1],RoofZ[J+1]),FVector(57,RoofY[J+1],48)},TEXT("M_C172Headliner"),Cream);
  else if(RoofZ[J+1]==48.f)Surface(*HeaderName,{FVector(57,RoofY[J],48),FVector(57,RoofY[J],RoofZ[J]),FVector(57,RoofY[J+1],48)},TEXT("M_C172Headliner"),Cream);
  else Surface(*HeaderName,{FVector(57,RoofY[J],48),FVector(57,RoofY[J],RoofZ[J]),FVector(57,RoofY[J+1],RoofZ[J+1]),FVector(57,RoofY[J+1],48)},TEXT("M_C172Headliner"),Cream);
 }
 for(float Y:{-49.f,96.f}){
  const FString Side=Y<0?TEXT("Left"):TEXT("Right");
  const auto Wall=[&](const TCHAR* Suffix,const TArray<FVector>& Points){const FString Name=Side+Suffix;Surface(*Name,Points,TEXT("M_C172Trim"),Cream);};
  Wall(TEXT("ContinuousLowerWall"),{FVector(-158,Y,-130),FVector(105,Y,-130),FVector(105,Y,-41),FVector(-158,Y,-41)});
  Wall(TEXT("ForwardWindowShoulder"),{FVector(83,Y,-41),FVector(105,Y,-41),FVector(105,Y,-8),FVector(83,Y,-8)});
  Wall(TEXT("RearCorner"),{FVector(-158,Y,-41),FVector(-139,Y,-41),FVector(-139,Y,48),FVector(-158,Y,48)});
  Wall(TEXT("WindowHeader"),{FVector(-139,Y,44),FVector(59,Y,44),FVector(57,Y,48),FVector(-139,Y,48)});
  Wall(TEXT("DoorPost"),{FVector(-65,Y,-41),FVector(-60,Y,-41),FVector(-60,Y,48),FVector(-65,Y,48)});
 }
 // A rear window is framed by four contiguous opaque rear bulkhead sections.
 Surface(TEXT("RearLowerBulkhead"),{FVector(-158,-49,-130),FVector(-158,96,-130),FVector(-158,96,-20),FVector(-158,-49,-20)},TEXT("M_C172Trim"),Cream);
 TArray<FVector> RearCrown={FVector(-158,-49,32),FVector(-158,96,32)};for(int32 J=RoofSteps;J>=0;--J)RearCrown.Add(FVector(-158,RoofY[J],RoofZ[J]));
 Surface(TEXT("RearUpperBulkhead"),RearCrown,TEXT("M_C172Headliner"),Cream);
 for(float Y:{-49.f,73.f}){const FString Name=FString::Printf(TEXT("RearWindowJamb_%d"),Id++);Surface(*Name,{FVector(-158,Y,-20),FVector(-158,Y+23,-20),FVector(-158,Y+23,32),FVector(-158,Y,32)},TEXT("M_C172Trim"),Cream);}
 // Thin, nearly clear glass uses its own restrained Fresnel material. These
 // panes coincide with the intentional apertures, never the opaque cabin skin.
 Surface(TEXT("C172WindscreenGlass"),{FVector(83,-47,-8),FVector(83,94,-8),FVector(57,94,48),FVector(57,-47,48)},TEXT("M_C172Window"),FLinearColor::White)->SetCastShadow(false);
 // Rounded side-window rings cover the oversized old apertures with a solid
 // molded frame, inner black gasket and a pane recessed behind both layers.
 auto RoundedLoop=[](const TArray<FVector2D>& Corners,float Radius){
  TArray<FVector2D> Result;
  for(int32 I=0;I<Corners.Num();++I){const FVector2D O=Corners[I];
   const FVector2D A=O+(Corners[(I+Corners.Num()-1)%Corners.Num()]-O).GetSafeNormal()*Radius;
   const FVector2D B=O+(Corners[(I+1)%Corners.Num()]-O).GetSafeNormal()*Radius;
   for(int32 K=0;K<8;++K){const float T=K/7.f;Result.Add(A*(1-T)*(1-T)+O*(2*T*(1-T))+B*T*T);}
  }return Result;
 };
 auto FrameRing=[&](const FString& Name,const TArray<FVector2D>& Outer,const TArray<FVector2D>& Inner,float Y,const TCHAR* Mat,FLinearColor Color){
  const FVector Interior(0,Y<0?1.f:-1.f,0);constexpr int32 Layers=8;
  const float Bevel=FString(Mat).Contains(TEXT("ControlPlastic"))?.16f:1.2f;
  TArray<FVector> P,Normals;TArray<int32> Tri;TArray<FVector2D> UV;TArray<FLinearColor> C;TArray<FProcMeshTangent> Tang;
  for(int32 Layer=0;Layer<=Layers;++Layer){const float T=float(Layer)/Layers;
   for(int32 I=0;I<Outer.Num();++I){const FVector2D Q=FMath::Lerp(Outer[I],Inner[I],T);P.Add(FVector(Q.X,Y+Interior.Y*Bevel*FMath::Sin(T*PI),Q.Y));UV.Add(Q/45.f);C.Add(FLinearColor::White);}
  }
  const int32 Count=Outer.Num();for(int32 Layer=0;Layer<Layers;++Layer)for(int32 I=0;I<Count;++I){const int32 A=Layer*Count+I,B=Layer*Count+(I+1)%Count;Tri.Append({A,A+Count,B,A+Count,B+Count,B});}
  Normals.Init(FVector::ZeroVector,P.Num());
  for(int32 I=0;I<Tri.Num();I+=3){FVector Cross=FVector::CrossProduct(P[Tri[I+1]]-P[Tri[I]],P[Tri[I+2]]-P[Tri[I]]);if(FVector::DotProduct(Cross,Interior)<0){Swap(Tri[I+1],Tri[I+2]);Cross=-Cross;}for(int32 K=0;K<3;++K)Normals[Tri[I+K]]+=Cross;}
  for(auto& N:Normals){N.Normalize();FVector T=FVector::ForwardVector-N*N.X;T.Normalize();Tang.Add(FProcMeshTangent(T,false));}
  auto* M=NewObject<UProceduralMeshComponent>(GetOwner(),*Name);M->SetupAttachment(Mount);Clockwise(Tri);M->CreateMeshSection_LinearColor(0,P,Tri,Normals,UV,C,Tang,false);M->SetCollisionEnabled(ECollisionEnabled::NoCollision);M->RegisterComponent();
  const FString Path=FString::Printf(TEXT("/Game/Flightline/Materials/%s.%s"),Mat,Mat),Key=Path+Color.ToString();UMaterialInstanceDynamic* D=nullptr;
  if(auto** Cached=SurfaceMaterials.Find(Key))D=*Cached;else if(auto* Base=LoadObject<UMaterialInterface>(nullptr,*Path)){D=UMaterialInstanceDynamic::Create(Base,this);D->SetVectorParameterValue(TEXT("Color"),Color);SurfaceMaterials.Add(Key,D);}if(D)M->SetMaterial(0,D);
 };
 for(float Y:{-46.5f,93.5f}){
  const FString Side=Y<0?TEXT("Left"):TEXT("Right");const float In=Y<0?1.f:-1.f;
  for(int32 Window=0;Window<2;++Window){
   TArray<FVector2D> Old=Window==0?TArray<FVector2D>{{-60,-41},{83,-41},{83,-8},{59,44},{-60,44}}:TArray<FVector2D>{{-139,-41},{-65,-41},{-65,44},{-139,44}};
   TArray<FVector2D> Opening=Window==0?TArray<FVector2D>{{-51,-31},{78,-31},{78,-14},{54,37},{-51,37}}:TArray<FVector2D>{{-132,-31},{-72,-31},{-72,37},{-132,37}};
   FVector2D Center=FVector2D::ZeroVector;for(const auto& Q:Old)Center+=Q;Center/=Old.Num();
   for(auto& Q:Old)Q+=(Q-Center).GetSafeNormal()*3.f;
   TArray<FVector2D> SealOuter=Opening;for(auto& Q:SealOuter)Q+=(Q-Center).GetSafeNormal()*.85f;
   const auto Outer=RoundedLoop(Old,2.f),Inner=RoundedLoop(Opening,6.f),Seal=RoundedLoop(SealOuter,6.f);
   const FString Label=Window==0?TEXT("Door"):TEXT("Quarter");
   FrameRing(Side+TEXT("Molded")+Label+TEXT("WindowFrame"),Outer,Seal,Y,TEXT("M_C172Trim"),Cream);
   FrameRing(Side+Label+TEXT("RubberWindowSeal"),Seal,Inner,Y+In*.12f,TEXT("M_C172ControlPlastic"),Dark);
   TArray<FVector> Pane;for(const auto& Q:Inner)Pane.Add(FVector(Q.X,Y-In*1.5f,Q.Y));
   Surface(*(Side+Label+TEXT("WindowGlass")),Pane,TEXT("M_C172Window"),FLinearColor::White)->SetCastShadow(false);
  }
  // Broad sill, small window latch and upper hinge plates make the closed door legible.
  Cushion(FVector(7,Y+In*.8f,-34),FVector(131,4.8f,5),1.7f,Cream,TEXT("M_C172Trim"));
  Cushion(FVector(12,Y+In*2,-29.3f),FVector(6,2.5f,1),.6f,Metal,TEXT("M_C172Metal"));
  Tube(FVector(12,Y+In*2,-28.7f),FVector(17,Y+In*2,-28.7f),.7f,TEXT("M_C172ControlPlastic"),Dark);
  for(float X:{-31.f,31.f})Cushion(FVector(X,Y+In*.25f,38.5f),FVector(4,1.4f,1.1f),.3f,Metal,TEXT("M_C172Metal"));
 }
 Surface(TEXT("C172RearWindowGlass"),{FVector(-157.8f,-26,-20),FVector(-157.8f,73,-20),FVector(-157.8f,73,32),FVector(-157.8f,-26,32)},TEXT("M_C172Window"),FLinearColor::White)->SetCastShadow(false);
 // Broad daylight bounce through the windscreen, compensating for the small
 // moving cabin's limited indirect-light representation. Geometry casts shadows.
 auto* WindowBounce=NewObject<URectLightComponent>(GetOwner(),TEXT("CockpitWindowBounce"));
 WindowBounce->SetupAttachment(Mount);WindowBounce->SetRelativeLocation(FVector(10,23,20));
 WindowBounce->SetRelativeRotation(FRotator(-42,0,0));WindowBounce->SetIntensityUnits(ELightUnits::Lumens);
 WindowBounce->SetIntensity(7000);WindowBounce->SetSourceWidth(75);WindowBounce->SetSourceHeight(45);
 WindowBounce->SetAttenuationRadius(230);WindowBounce->SetLightColor(FLinearColor(.83f,.91f,1));WindowBounce->SetCastShadows(true);WindowBounce->RegisterComponent();
 // Restrained artistic indirect daylight fill restores the rear cabin and
 // footwell, which have limited moving-object GI representation in this build.
 auto* CabinBounce=NewObject<URectLightComponent>(GetOwner(),TEXT("CabinIndirectDaylight"));CabinBounce->SetupAttachment(Mount);
 CabinBounce->SetRelativeLocation(FVector(-35,23,25));CabinBounce->SetRelativeRotation(FRotator(-90,0,0));CabinBounce->SetIntensityUnits(ELightUnits::Lumens);
 CabinBounce->SetIntensity(4000);CabinBounce->SetSourceWidth(100);CabinBounce->SetSourceHeight(80);CabinBounce->SetAttenuationRadius(200);CabinBounce->SetLightColor(FLinearColor(.9f,.94f,1));CabinBounce->SetCastShadows(false);CabinBounce->RegisterComponent();
 auto* Footwell=NewObject<URectLightComponent>(GetOwner(),TEXT("FootwellReflectedDaylight"));Footwell->SetupAttachment(Mount);
 Footwell->SetRelativeLocation(FVector(22,23,-30));Footwell->SetRelativeRotation(FRotator(-65,0,0));Footwell->SetIntensityUnits(ELightUnits::Lumens);
 Footwell->SetIntensity(1400);Footwell->SetSourceWidth(70);Footwell->SetSourceHeight(25);Footwell->SetAttenuationRadius(140);Footwell->SetLightColor(FLinearColor(.9f,.94f,1));Footwell->SetCastShadows(false);Footwell->RegisterComponent();
 // Broad upward reflected daylight for a moving cabin without baked GI.
 auto* RoofBounce=NewObject<URectLightComponent>(GetOwner(),TEXT("HeadlinerIndirectDaylight"));RoofBounce->SetupAttachment(Mount);
 RoofBounce->SetRelativeLocation(FVector(-25,23,0));RoofBounce->SetRelativeRotation(FRotator(90,0,0));RoofBounce->SetIntensityUnits(ELightUnits::Lumens);
 RoofBounce->SetIntensity(2500);RoofBounce->SetSourceWidth(100);RoofBounce->SetSourceHeight(80);RoofBounce->SetAttenuationRadius(250);RoofBounce->SetLightColor(FLinearColor(.95f,.96f,1));RoofBounce->SetCastShadows(false);RoofBounce->RegisterComponent();
 // Reference panel: a continuous crowned upper edge, rolled down at the sides.
 // This is an arched volume rather than a rounded rectangular board. Its face
 // stays behind the instrument atlas and its lower edge meets the lower fascia.
 constexpr int32 PanelSteps=96;
 auto PanelTop=[](float Y){const float T=(Y-23.f)/68.5f;return -9.f-14.f*FMath::Pow(T,4.f);};
 auto PanelSlope=[](float Y){return (Y<=-45.5f||Y>=91.5f)?0.f:-56.f*FMath::Pow((Y-23.f)/68.5f,3.f)/68.5f;};
 TArray<FVector> PanelFront={FVector(70,-45.5f,-61.f),FVector(70,91.5f,-61.f)};
 TArray<FVector> PanelBack={FVector(76,-45.5f,-61.f),FVector(76,91.5f,-61.f)};
 for(int32 J=PanelSteps;J>=0;--J){const float Y=-45.5f+137.f*J/PanelSteps;PanelFront.Add(FVector(70,Y,PanelTop(Y)));PanelBack.Add(FVector(76,Y,PanelTop(Y)));}
 Algo::Reverse(PanelFront);Surface(TEXT("ReferenceArchedPanelFace"),PanelFront,TEXT("M_C172Panel"),Panel);
 Surface(TEXT("ReferenceArchedPanelBack"),PanelBack,TEXT("M_C172Panel"),Panel);
 Surface(TEXT("ReferencePanelBottom"),{FVector(70,-45.5f,-61.f),FVector(76,-45.5f,-61.f),FVector(76,91.5f,-61.f),FVector(70,91.5f,-61.f)},TEXT("M_C172Panel"),Panel);
 for(float Y:{-45.5f,91.5f})Surface(*FString::Printf(TEXT("ReferencePanelEnd_%d"),Id++),{FVector(70,Y,-61.f),FVector(70,Y,PanelTop(Y)),FVector(76,Y,PanelTop(Y)),FVector(76,Y,-61.f)},TEXT("M_C172Panel"),Panel);
 // One swept mesh gives the padded glare-shield nose continuous smooth normals
 // across the arch. The upper deck extends back to the sealed firewall.
 TArray<FVector> LipVertices,LipNormals;TArray<int32> LipTriangles;TArray<FVector2D> LipUV;TArray<FLinearColor> LipColors;TArray<FProcMeshTangent> LipTangents;
 constexpr int32 LipCrossSteps=24;
 for(int32 J=0;J<=PanelSteps;++J){const float Y=-47.f+140.f*J/PanelSteps,Z=PanelTop(FMath::Clamp(Y,-45.5f,91.5f)),DZ=PanelSlope(Y);
  // Only the pilot-facing half ellipse is needed. The old complete ellipse
  // left almost coplanar upper triangles below the separate deck (0.005 cm),
  // producing alternating rectangular lighting/depth patches along the crown.
  for(int32 K=0;K<=LipCrossSteps;++K){const float A=PI*.5f+K*PI/LipCrossSteps;const FVector Radial(FMath::Cos(A)/2.4f,-DZ*FMath::Sin(A)/1.5f,FMath::Sin(A)/1.5f);LipVertices.Add(FVector(66.8f+2.4f*FMath::Cos(A),Y,Z+1.1f+1.5f*FMath::Sin(A)));LipNormals.Add(Radial.GetSafeNormal());LipUV.Add(FVector2D(float(J)*140/PanelSteps/45.f,float(K)*6.2f/LipCrossSteps/45.f));LipColors.Add(FLinearColor::White);LipTangents.Add(FProcMeshTangent(FVector(0,1,DZ).GetSafeNormal(),false));}
 }
 for(int32 J=0;J<PanelSteps;++J)for(int32 K=0;K<LipCrossSteps;++K){const int32 A=J*(LipCrossSteps+1)+K,B=A+LipCrossSteps+1;LipTriangles.Append({A,B,A+1,A+1,B,B+1});}
 auto* Lip=NewObject<UProceduralMeshComponent>(GetOwner(),TEXT("ContinuousArchedPaddedGlareShield"));Lip->SetupAttachment(Mount);Clockwise(LipTriangles);Lip->CreateMeshSection_LinearColor(0,LipVertices,LipTriangles,LipNormals,LipUV,LipColors,LipTangents,false);Lip->SetCollisionEnabled(ECollisionEnabled::NoCollision);Lip->RegisterComponent();
 const FString LipPath=TEXT("/Game/Flightline/Materials/M_C172SoftTouch.M_C172SoftTouch"),LipKey=LipPath+Vinyl.ToString();
 UMaterialInstanceDynamic* LipMaterial=nullptr;
 if(auto** Cached=SurfaceMaterials.Find(LipKey))LipMaterial=*Cached;
 else if(auto* Base=LoadObject<UMaterialInterface>(nullptr,*LipPath)){LipMaterial=UMaterialInstanceDynamic::Create(Base,this);LipMaterial->SetVectorParameterValue(TEXT("Color"),Vinyl);SurfaceMaterials.Add(LipKey,LipMaterial);}
 if(LipMaterial)Lip->SetMaterial(0,LipMaterial);else UE_LOG(LogTemp,Error,TEXT("Cockpit glare shield soft-touch material missing."));
 // The deck shares this component, avoiding a draw component per curved strip.
 TArray<FVector> DeckVertices,DeckNormals;TArray<int32> DeckTriangles;TArray<FVector2D> DeckUV;TArray<FLinearColor> DeckColors;TArray<FProcMeshTangent> DeckTangents;
 constexpr int32 DeckDepthSteps=24;
 for(int32 J=0;J<=PanelSteps;++J){const float Y=-47.f+140.f*J/PanelSteps,Z=PanelTop(FMath::Clamp(Y,-45.5f,91.5f))+2.6f,DZ=PanelSlope(Y);
  for(int32 K=0;K<=DeckDepthSteps;++K){const float Q=float(K)/DeckDepthSteps,X=66.8f+38.2f*Q,Blend=Q*Q*(3-2*Q),DX=(-8.f-Z)*6*Q*(1-Q)/38.2f,DY=DZ*(1-Blend);DeckVertices.Add(FVector(X,Y,FMath::Lerp(Z,-8.f,Blend)));DeckNormals.Add(FVector(-DX,-DY,1).GetSafeNormal());DeckUV.Add(FVector2D((X-66.8f)/45.f,(Y+47)/45.f));DeckColors.Add(FLinearColor::White);DeckTangents.Add(FProcMeshTangent(FVector(1,0,DX).GetSafeNormal(),false));}
 }
 for(int32 J=0;J<PanelSteps;++J)for(int32 K=0;K<DeckDepthSteps;++K){const int32 A=J*(DeckDepthSteps+1)+K,B=A+DeckDepthSteps+1;DeckTriangles.Append({A,A+1,B,A+1,B+1,B});}
 Clockwise(DeckTriangles);Lip->CreateMeshSection_LinearColor(1,DeckVertices,DeckTriangles,DeckNormals,DeckUV,DeckColors,DeckTangents,false);if(LipMaterial)Lip->SetMaterial(1,LipMaterial);
 for(float Y:{-47.f,93.f})Round(FVector(66.8f,Y,PanelTop(FMath::Clamp(Y,-45.5f,91.5f))+1.1f),FVector(4.8f,3,3),TEXT("Sphere"),TEXT("M_C172SoftTouch"),Vinyl);
 // Magnetic compass sits on its own short pedestal above the glare shield.
 Cushion(FVector(82,23,-5.5f),FVector(9,10,5),1.5f,Dark,TEXT("M_C172ControlPlastic"));
 Cushion(FVector(82,23,1.5f),FVector(9,10,9),2,Dark,TEXT("M_C172ControlPlastic"));
 Tube(FVector(76.8f,23,1.5f),FVector(77.4f,23,1.5f),6.2f,TEXT("M_C172Glass"),Dark);
 for(int32 J=-2;J<=2;++J)Tube(FVector(76.65f,23+J*.9f,.2f),FVector(76.65f,23+J*.9f,J==0?2.5f:1.3f),.1f,TEXT("M_C172Trim"),Cream);
 // Lower moulded panel, pedals and centre pedestal.
 Cushion(FVector(73,23,-63.5f),FVector(8,136,7),3,Cream,TEXT("M_C172Trim"),FRotator(90,0,0));
 Cushion(FVector(70,23,-90),FVector(54,15,16),3,Dark,TEXT("M_C172ControlPlastic"),FRotator(90,0,0));
 Round(FVector(58,23,-89),FVector(10,2,10),TEXT("Cylinder"),TEXT("M_C172ControlPlastic"),Dark)->SetRelativeRotation(FRotator(90,0,0));
 for(float Y:{-7.f,9.f,57.f,73.f}){
  Cushion(FVector(89,Y,-114),FVector(3,11,9),1.2f,Dark,TEXT("M_C172Vinyl"),FRotator(-18,0,0));
  // Raised tread blocks provide real depth rather than a flat pedal rectangle.
  for(int32 Row=0;Row<3;++Row)for(int32 Col=0;Col<3;++Col)Cushion(FVector(87.25f,Y+(Col-1)*3.1f,-116.4f+Row*2.4f),FVector(.6f,2.5f,1.8f),.25f,FLinearColor(.045f,.045f,.043f));
 }
 // Photographs show beige side trim, inset upholstery and small metal latches.
 for(float Y:{-47.f,94.f}){
  Part(FVector(-5,Y,-67),FVector(145,3,48),TEXT("M_C172Trim"),Cream);
  Cushion(FVector(-8,Y+(Y<0?2:-2),-69),FVector(81,28,1.2f),5,FLinearColor(.24f,.22f,.17f),TEXT("M_C172Fabric"),FRotator(0,0,90));
  Cushion(FVector(3,Y,-43),FVector(140,4,5),1.8f,Cream,TEXT("M_C172Trim"));
  Cushion(FVector(4,Y+(Y<0?4:-4),-61),FVector(35,5,5),2,Vinyl);
  Tube(FVector(26,Y+(Y<0?3:-3),-48),FVector(26,Y+(Y<0?3:-3),-54),1.3f,TEXT("M_C172Metal"),Metal);
  Tube(FVector(26,Y+(Y<0?3:-3),-54),FVector(20,Y+(Y<0?3:-3),-54),1.3f,TEXT("M_C172Metal"),Metal);
  // Molded pillar has a broad curved lower shoulder, an integral circular vent
  // and a narrower rounded upper section, matching the supplied cabin views.
  Tube(FVector(81,Y,-12),FVector(57,Y,49),7.4f,TEXT("M_C172Trim"),Cream);
  Round(FVector(79,Y,-14),FVector(17,12,22),TEXT("Sphere"),TEXT("M_C172Trim"),Cream);
  Tube(FVector(69.8f,Y,-17),FVector(72.5f,Y,-17),9.4f,TEXT("M_C172ControlPlastic"),Dark);
  Tube(FVector(69.55f,Y,-17),FVector(69.8f,Y,-17),7.3f,TEXT("M_C172Vinyl"),FLinearColor(.006f,.007f,.008f));
  for(int32 J=-1;J<=1;++J){const float Offset=J*1.8f,Height=FMath::Sqrt(3.4f*3.4f-Offset*Offset);Tube(FVector(69.3f,Y+Offset,-17-Height),FVector(69.3f,Y+Offset,-17+Height),.35f,TEXT("M_C172Vinyl"),FLinearColor(.045f,.047f,.049f));}
  Tube(FVector(-62.5f,Y,-43),FVector(-62.5f,Y,49),4.5f,TEXT("M_C172Trim"),Cream);
  Tube(FVector(-139,Y,46),FVector(57,Y,46),3.0f,TEXT("M_C172Trim"),Cream);
  Tube(FVector(-139,Y,-41),FVector(-139,Y,48),3.0f,TEXT("M_C172Trim"),Cream);
  Part(FVector(-16,Y+(Y<0?3:-3),-126),FVector(180,5,4),TEXT("M_C172Metal"),Metal);
 }
 Tube(FVector(57,-49,48),FVector(57,96,48),5.2f,TEXT("M_C172Trim"),Cream);
 Part(FVector(-10,23,51),FVector(30,18,1.5f),TEXT("M_C172Trim"),FLinearColor(.38f,.36f,.3f));
 Round(FVector(-9,23,49.5f),FVector(6,6,1),TEXT("Sphere"),TEXT("M_C172Glass"),FLinearColor(.8f,.76f,.59f));
 for(float Y:{-7.666667f,56.333333f}){
  Cushion(FVector(-30,Y,-107),FVector(47,47,15),7,FLinearColor(.35f,.30f,.25f));
  Cushion(FVector(-55,Y,-72),FVector(65,46,14),7,FLinearColor(.35f,.30f,.25f),TEXT("M_C172Vinyl"),FRotator(78,0,0));
  Part(FVector(-52,Y+12,-55),FVector(4,3,55),TEXT("M_C172ControlPlastic"),Dark);
  Part(FVector(-30,Y,-121),FVector(46,46,9),TEXT("M_C172ControlPlastic"),Dark);
  for(float Offset:{-17.f,17.f})Part(FVector(-30,Y+Offset,-126),FVector(55,3,3),TEXT("M_C172Metal"),Metal);
  Cushion(FVector(-60,Y,-34),FVector(12,28,16),4,FLinearColor(.35f,.30f,.25f));
  Cushion(FVector(45,Y,40),FVector(11,42,2),3,Cream,TEXT("M_C172Vinyl"),FRotator(78,0,0));
 }
 Cushion(FVector(-116,23,-111),FVector(54,126,18),8,FLinearColor(.35f,.30f,.25f));
 Cushion(FVector(-144,23,-75),FVector(68,126,18),8,FLinearColor(.35f,.30f,.25f),TEXT("M_C172Vinyl"),FRotator(90,0,0));
 auto Pixel=[&](float U,float V){return FVector(69.48f,23+(U/2048.f-.5f)*132,-31+(.5f-V/1024.f)*66);};
 auto Bezel=[&](float U,float V,float RadiusPixels){
  const FVector O=Pixel(U,V);const float R=RadiusPixels*132/2048.f+.22f;
  // Separate shallow lens lies toward the pilot, in front of the instrument
  // atlas. Its low-opacity coating leaves painted markings and needles legible.
  TArray<FVector> LensBoundary;
  for(int32 J=0;J<64;++J){const float A=J*2*PI/64;LensBoundary.Add(O+FVector(-.12f,FMath::Sin(A)*(R-.26f),FMath::Cos(A)*(R-.26f)));}
  const FString LensName=FString::Printf(TEXT("InstrumentLens_%d"),Id++);
  Surface(*LensName,LensBoundary,TEXT("M_C172GaugeLens"),FLinearColor::White)->SetCastShadow(false);
  // One smoothly shaded torus replaces 32 separate cylinder draw components.
  TArray<FVector> RingVertices,RingNormals;TArray<int32> RingTriangles;
  TArray<FVector2D> RingUV;TArray<FLinearColor> RingColors;TArray<FProcMeshTangent> RingTangents;
  constexpr int32 RadialSegments=96,CrossSegments=16;
  for(int32 J=0;J<=RadialSegments;++J)for(int32 K=0;K<=CrossSegments;++K){
   const float A=J*2*PI/RadialSegments,B=K*2*PI/CrossSegments;
   const FVector N(FMath::Cos(B),FMath::Sin(B)*FMath::Sin(A),FMath::Sin(B)*FMath::Cos(A));
   RingVertices.Add(O+FVector(.22f*FMath::Cos(B),(R+.22f*FMath::Sin(B))*FMath::Sin(A),(R+.22f*FMath::Sin(B))*FMath::Cos(A)));
   RingNormals.Add(N);RingUV.Add(FVector2D(float(J)/RadialSegments,float(K)/CrossSegments));RingColors.Add(FLinearColor::White);RingTangents.Add(FProcMeshTangent(0,FMath::Cos(A),-FMath::Sin(A)));
  }
  for(int32 J=0;J<RadialSegments;++J)for(int32 K=0;K<CrossSegments;++K){const int32 A=J*(CrossSegments+1)+K,B=A+CrossSegments+1;RingTriangles.Append({A,B,A+1,A+1,B,B+1});}
  auto* Ring=NewObject<UProceduralMeshComponent>(GetOwner(),*FString::Printf(TEXT("InstrumentBezelTorus_%d"),Id++));Ring->SetupAttachment(Mount);
  Clockwise(RingTriangles);Ring->CreateMeshSection_LinearColor(0,RingVertices,RingTriangles,RingNormals,RingUV,RingColors,RingTangents,false);Ring->SetCollisionEnabled(ECollisionEnabled::NoCollision);Ring->RegisterComponent();
  const FString RingKey=TEXT("/Game/Flightline/Materials/M_C172ControlPlastic.M_C172ControlPlastic")+Dark.ToString();
  if(auto** Cached=SurfaceMaterials.Find(RingKey))Ring->SetMaterial(0,*Cached);
  else if(auto* Base=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Flightline/Materials/M_C172ControlPlastic.M_C172ControlPlastic"))){auto* D=UMaterialInstanceDynamic::Create(Base,this);D->SetVectorParameterValue(TEXT("Color"),Dark);SurfaceMaterials.Add(RingKey,D);Ring->SetMaterial(0,D);}
  // Four recessed mounting screws and slot shadows around each instrument.
  for(int32 SY:{-1,1})for(int32 SZ:{-1,1}){
   FVector P=O+FVector(.14f,SY*(R+.75f),SZ*(R+.75f));
   auto* S=Round(P,FVector(.3f,.3f,.16f),TEXT("Cylinder"),TEXT("M_C172Metal"),Metal);S->SetRelativeRotation(FRotator(0,90,90));
   Part(P-FVector(.09f,0,0),FVector(.05f,.2f,.035f),TEXT("M_C172ControlPlastic"),Dark);
  }
 };
 using namespace FlightlineCockpitLayout;
 for(const FVector2D& O:{Airspeed,Attitude,Altimeter,Turn,Heading,VerticalSpeed,NavUpper,NavLower})Bezel(O.X,O.Y,MainRadius*GaugeScale);
 for(const FVector2D& O:{Fuel,Flaps,Trim,RPM,Electrical})Bezel(O.X,O.Y,EngineRadius*GaugeScale);
 Bezel(Clock.X,Clock.Y,ClockRadius*GaugeScale);
 // Raised radio-stack surround; the transparent atlas supplies only the displays.
 const FVector RadioTopEdge=Pixel(1325,248),RadioBottomEdge=Pixel(1325,660);
 Cushion(Pixel(1325,454)+FVector(1.55f,0,0),FVector(1.6f,23.5f,27.4f),.6f,Dark);
 Part(RadioTopEdge,FVector(.45f,22.85f,.55f),TEXT("M_C172Metal"),Metal);
 Part(RadioBottomEdge,FVector(.45f,22.85f,.55f),TEXT("M_C172Metal"),Metal);
 for(float U:{1148.f,1502.f})Part(Pixel(U,454),FVector(.45f,.55f,26.6f),TEXT("M_C172Metal"),Metal);
 for(float V:{469.f,530.f,587.f,645.f})Part(Pixel(1325,V),FVector(.25f,22.3f,.26f),TEXT("M_C172ControlPlastic"),Dark);
 // Copilot glovebox: dark reveal, rounded painted door and physical latch.
 const FVector Glove=Pixel(1730,535);
 Cushion(Glove+FVector(.3f,0,0),FVector(18,21,.35f),1.6f,Dark,TEXT("M_C172ControlPlastic"),FRotator(90,0,0));
 Cushion(Glove+FVector(-.05f,0,0),FVector(16.8f,19.8f,.25f),1.2f,Panel,TEXT("M_C172Panel"),FRotator(90,0,0));
 Cushion(Glove+FVector(-.55f,0,5.5f),FVector(2.0f,3.6f,.8f),.45f,Dark,TEXT("M_C172ControlPlastic"),FRotator(90,0,0));
 // Radio soft keys are genuine shallow caps rather than flat squares alone.
 for(int32 I=0;I<7;++I)Cushion(Pixel(1228+I*34,278)-FVector(.2f,0,0),FVector(.55f,1.25f,.3f),.12f,Dark,TEXT("M_C172ControlPlastic"));
 for(int32 I=0;I<5;++I)Cushion(Pixel(1222+I*44,448)-FVector(.2f,0,0),FVector(.6f,1.55f,.4f),.15f,Dark,TEXT("M_C172ControlPlastic"));
 // Radio tuning knobs stand proud of the illuminated labels and display masks.
 for(float V:{402.f,502.f,559.f,616.f})for(float U:{1174.f,1476.f}){
  auto* Knob=Round(Pixel(U,V)-FVector(1.4f,0,0),FVector(1.6f,1.6f,2.6f),TEXT("Cylinder"),TEXT("M_C172ControlPlastic"),Dark);Knob->SetRelativeRotation(FRotator(0,90,90));
  for(int32 J=0;J<12;++J){float A=J*2*PI/12;Tube(Pixel(U,V)+FVector(-2.75f,FMath::Sin(A)*.74f,FMath::Cos(A)*.74f),Pixel(U,V)+FVector(-1.1f,FMath::Sin(A)*.74f,FMath::Cos(A)*.74f),.08f,TEXT("M_C172Metal"),Metal);}
 }
 for(int32 I=0;I<9;++I){FVector P=Pixel(300+I*78,835);Tube(P,P-FVector(1.7f,0,-.5f),.3f,TEXT("M_C172Metal"),Metal);Round(P-FVector(1.8f,0,-.5f),FVector(.65f,.65f,.65f),TEXT("Sphere"),TEXT("M_C172Trim"),Cream);}
 for(int32 I=0;I<10;++I){FVector P=Pixel(300+I*70,767);Tube(P-FVector(.85f,0,0),P,.75f,TEXT("M_C172ControlPlastic"),Dark);Tube(P-FVector(.9f,0,0),P-FVector(.85f,0,0),.5f,TEXT("M_C172Trim"),Cream);}
 for(int32 I=0;I<3;++I){FVector P=Pixel(1100+I*98,810);Tube(P,P-FVector(5,0,0),.55f,TEXT("M_C172Metal"),Metal);Round(P-FVector(5.3f,0,0),FVector(2.5f,3.2f,3.2f),TEXT("Sphere"),TEXT("M_C172Vinyl"),I==2?FLinearColor(.32f,.025f,.015f):Dark);}
 // Raise and move the yokes forward into the photograph's pilot-eye envelope.
 // Attached geometry preserves the existing elevator/aileron animation contract.
 for(int32 I=0;I<2;++I){const float Y=I*64.f-7.666667f;
  auto* Hub=Round(FVector(49,Y,-37),FVector(4,7,7),TEXT("Sphere"),TEXT("M_C172ControlPlastic"),Dark);Yokes.Add(Hub);
  auto Attach=[&](USceneComponent* M){M->AttachToComponent(Hub,FAttachmentTransformRules::KeepWorldTransform);};
  Attach(SculptedSolid(FVector(47,Y,-37),FVector(7,14,13),.72f,Dark,TEXT("M_C172ControlPlastic")));
  Attach(SculptedSolid(FVector(47,Y,-42),FVector(4.8f,31,4.8f),.85f,Dark,TEXT("M_C172ControlPlastic")));
  Attach(Tube(FVector(51,Y,-37),FVector(68,Y,-37),2.1f,TEXT("M_C172Metal"),Metal));
  for(int32 Side:{-1,1}){
   Attach(Tube(FVector(47,Y+Side*8,-41),FVector(47,Y+Side*14,-37),3.2f,TEXT("M_C172ControlPlastic"),Dark));
   Attach(Tube(FVector(47,Y+Side*14,-37),FVector(45.5f,Y+Side*15,-28),4.1f,TEXT("M_C172ControlPlastic"),Dark));
   Attach(SculptedSolid(FVector(45,Y+Side*15,-28),FVector(6.8f,4.8f,12),.85f,Dark,TEXT("M_C172ControlPlastic")));
   if(Side<0)Attach(Cushion(FVector(42.2f,Y+Side*15,-23.5f),FVector(.8f,2.1f,1.1f),.35f,FLinearColor(.22f,.025f,.018f),TEXT("M_C172ControlPlastic")));
  }
  // A recessed hub badge supplies a restrained metal highlight, not a logo copy.
  Attach(Cushion(FVector(43.35f,Y,-37),FVector(5,7,.25f),.8f,Metal,TEXT("M_C172Metal"),FRotator(90,0,0)));
 }
 auto* Face=NewObject<UStaticMeshComponent>(GetOwner(),TEXT("OriginalInstrumentFaces"));Face->SetupAttachment(Mount);
 Face->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Plane.Plane")));
 Face->SetRelativeLocation(FVector(69.85f,23,-31));Face->SetRelativeRotation(FRotator(0,90,90));Face->SetRelativeScale3D(FVector(.99f,.66f,1));Face->SetCollisionEnabled(ECollisionEnabled::NoCollision);Face->SetCastShadow(false);Face->RegisterComponent();
 Faces=UCanvasRenderTarget2D::CreateCanvasRenderTarget2D(GetWorld(),UCanvasRenderTarget2D::StaticClass(),4096,2048);Faces->ClearColor=FLinearColor::Transparent;Faces->OnCanvasRenderTargetUpdate.AddDynamic(this,&UFlightlineCockpit::DrawFaces);
 if(auto* Base=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Flightline/Materials/M_CockpitFace.M_CockpitFace"))){auto* Mat=UMaterialInstanceDynamic::Create(Base,this);Mat->SetTextureParameterValue(TEXT("GaugeTexture"),Faces);Face->SetMaterial(0,Mat);}else UE_LOG(LogTemp,Error,TEXT("Cockpit gauge material missing."));
 Faces->UpdateResource();
}







