#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "FlightlineMountainNavigation.h"
#include "FlightlineCockpit.h"
#include "Components/SceneComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/Canvas.h"
#include "CanvasItem.h"
#include "Engine/CanvasRenderTarget2D.h"
#include "Engine/Engine.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "ProceduralMeshComponent.h"
#include "GameFramework/Actor.h"

// Original F-16-inspired geometry, centimetres from the pilot eye. No commercial cockpit assets.
void UFlightlineCockpit::InitializeFighter(USceneComponent* Root,FVector Eye){
 bMountainNavigationEnabled=FParse::Param(FCommandLine::Get(),TEXT("FlightlineMountWashingtonNavigation"));
 Mount=NewObject<USceneComponent>(GetOwner(),TEXT("FighterPilotCockpit"));Mount->SetupAttachment(Root);Mount->SetRelativeLocation(Eye);Mount->RegisterComponent();
 int Id=0;
 auto Material=[&](const TCHAR* Name,FLinearColor Color){FString P=FString::Printf(TEXT("/Game/Flightline/Materials/%s.%s"),Name,Name);auto* B=LoadObject<UMaterialInterface>(nullptr,*P);auto* M=UMaterialInstanceDynamic::Create(B,this);if(M)M->SetVectorParameterValue(TEXT("Color"),Color);return M;};
 auto* Dark=Material(TEXT("M_C172ControlPlastic"),FLinearColor(.018f,.023f,.026f));auto* Metal=Material(TEXT("M_C172Metal"),FLinearColor(.12f,.15f,.16f));auto* Olive=Material(TEXT("M_C172SoftTouch"),FLinearColor(.078f,.088f,.061f));
 auto Shape=[&](const TCHAR* Kind,FVector P,FVector Size,UMaterialInterface* Mat){auto* M=NewObject<UStaticMeshComponent>(GetOwner(),*FString::Printf(TEXT("JetPart_%d"),Id++));M->SetupAttachment(Mount);FString Path=FString::Printf(TEXT("/Engine/BasicShapes/%s.%s"),Kind,Kind);M->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,*Path));M->SetRelativeLocation(P);M->SetRelativeScale3D(Size/100);M->SetCollisionEnabled(ECollisionEnabled::NoCollision);M->SetMaterial(0,Mat);M->RegisterComponent();return M;};
 auto Tube=[&](FVector A,FVector B,float D,UMaterialInterface* Mat){auto* M=Shape(TEXT("Cylinder"),(A+B)*.5f,FVector(D,D,(B-A).Size()),Mat);M->SetRelativeRotation(FQuat::FindBetweenNormals(FVector::UpVector,(B-A).GetSafeNormal()));return M;};
 // Continuous interior tub prevents seeing terrain through side consoles or footwell.
 TArray<FVector> P,N;TArray<int32> T;TArray<FVector2D> UV;TArray<FLinearColor> C;TArray<FProcMeshTangent> Tang;
 constexpr int Steps=64;
 for(int X=0;X<2;++X)for(int J=0;J<=Steps;++J){float A=PI*J/Steps;P.Add(FVector(X?112:-105,49*FMath::Cos(A),-27-78*FMath::Sin(A)));N.Add(FVector(0,-FMath::Cos(A),FMath::Sin(A)));UV.Add(FVector2D(J/16.f,X*6));C.Add(FLinearColor::White);Tang.Add(FProcMeshTangent(1,0,0));}
 for(int J=0;J<Steps;++J){int K=J+Steps+1;T.Append({J,K,J+1,J+1,K,K+1});}
 auto* Tub=NewObject<UProceduralMeshComponent>(GetOwner(),TEXT("ContinuousFighterTub"));Tub->SetupAttachment(Mount);Tub->RegisterComponent();Tub->CreateMeshSection_LinearColor(0,P,T,N,UV,C,Tang,false);Tub->SetMaterial(0,Dark);Tub->SetCollisionEnabled(ECollisionEnabled::NoCollision);
 // Layout dimensions share the 2048x1024 atlas coordinates below. Window openings,
 // tactile OSBs, DED and ICP stay registered even when the pilot looks obliquely.
 auto* Panel=Material(TEXT("M_C172SoftTouch"),FLinearColor(.032f,.040f,.051f));
 auto* Trim=Material(TEXT("M_C172SoftTouch"),FLinearColor(.029f,.034f,.042f));
 auto* FaceMetal=Material(TEXT("M_C172Metal"),FLinearColor(.16f,.18f,.20f));
 auto* Rubber=Material(TEXT("M_C172SoftTouch"),FLinearColor(.027f,.034f,.043f));
 auto* Red=Material(TEXT("M_C172ControlPlastic"),FLinearColor(.62f,.047f,.03f));
 auto* Yellow=Material(TEXT("M_C172ControlPlastic"),FLinearColor(.72f,.46f,.034f));
 auto* Webbing=Material(TEXT("M_C172SoftTouch"),FLinearColor(.26f,.25f,.16f));
 auto* Steel=Material(TEXT("M_C172Metal"),FLinearColor(.21f,.23f,.24f));
 auto* Exterior=Material(TEXT("M_C172Panel"),FLinearColor(.15f,.17f,.18f));
 auto* Legends=Material(TEXT("M_C172SoftTouch"),FLinearColor(.43f,.46f,.41f));
 TMap<FString,UInstancedStaticMeshComponent*> Batches;
 auto Part=[&](const TCHAR* Kind,FVector Loc,FVector Size,UMaterialInterface* Mat,FRotator Rot=FRotator::ZeroRotator){
  FString Asset=FString::Printf(TEXT("/Engine/BasicShapes/%s.%s"),Kind,Kind);auto* Mesh=LoadObject<UStaticMesh>(nullptr,*Asset);
  const FString Key=Asset+TEXT("|")+GetNameSafe(Mat);
  auto*& Batch=Batches.FindOrAdd(Key);
  if(!Batch){Batch=NewObject<UInstancedStaticMeshComponent>(GetOwner(),*FString::Printf(TEXT("FighterHardware_%d"),Id++));Batch->SetupAttachment(Mount);Batch->SetStaticMesh(Mesh);Batch->SetMaterial(0,Mat);Batch->SetCollisionEnabled(ECollisionEnabled::NoCollision);Batch->SetCastShadow(false);Batch->RegisterComponent();}
  Batch->AddInstance(FTransform(Rot,Loc,Size/100));
 };
 // Rounded box with dimensioned fillets, stable authored normals, and broad flat faces.
 // Unlike a scaled sphere this preserves the real seat structure and hardware thickness.
 auto Fillet=[&](FVector Loc,FVector Size,double R,UMaterialInterface* Mat,FRotator Rot=FRotator::ZeroRotator){
  const FVector Half=Size*.5, Inner=Half-FVector(R);TArray<FVector> Pos,Norm;TArray<int32> Tri;TArray<FVector2D> Tex;TArray<FLinearColor> Col;TArray<FProcMeshTangent> Tan;
  for(int Axis=0;Axis<3;++Axis)for(int Side:{-1,1}){
   const int A=(Axis+1)%3,B=(Axis+2)%3,Offset=Pos.Num();
   auto Knot=[&](double H,int I){const double K[]={-H,-H+R*.28,-H+R*.63,-H+R,H-R,H-R*.63,H-R*.28,H};return K[I];};
   for(int J=0;J<8;++J)for(int I=0;I<8;++I){FVector Q;Q[Axis]=Side*Half[Axis];Q[A]=Knot(Half[A],I);Q[B]=Knot(Half[B],J);const FVector In=Q.BoundToBox(-Inner,Inner),Nrm=(Q-In).GetSafeNormal();FVector Along(0);Along[A]=1;Along=(Along-Nrm*FVector::DotProduct(Along,Nrm)).GetSafeNormal();Pos.Add(In+Nrm*R);Norm.Add(Nrm);Tex.Add(FVector2D(Q[A]/14,Q[B]/14));Col.Add(FLinearColor::White);Tan.Add(FProcMeshTangent(Along,false));}
   for(int J=0;J<7;++J)for(int I=0;I<7;++I){const int K=Offset+J*8+I; if(Side>0)Tri.Append({K,K+8,K+1,K+1,K+8,K+9});else Tri.Append({K,K+1,K+8,K+1,K+9,K+8});}
  }
  auto* M=NewObject<UProceduralMeshComponent>(GetOwner(),*FString::Printf(TEXT("FighterFillet_%d"),Id++));M->SetupAttachment(Mount);M->SetRelativeLocation(Loc);M->SetRelativeRotation(Rot);M->RegisterComponent();M->CreateMeshSection_LinearColor(0,Pos,Tri,Norm,Tex,Col,Tan,false);M->SetMaterial(0,Mat);M->SetCollisionEnabled(ECollisionEnabled::NoCollision);return M;
 };
 // Deep, stepped panel and faceted taper at the coaming, rather than a floating
 // sphere or an exposed flat card. Each strip is a genuine section of the shroud.
 Fillet(FVector(77,0,-37),FVector(14,80,46),4.5,Dark);
 // Separate stamped instrument modules on the main carrier, with the display
 // atlas in front of their faces. Narrow seams remain visible between modules.
 for(int Side:{-1,1}){
  Fillet(FVector(72.53,Side*21.6,-37),FVector(5.2,24.0,31.0),1.15,Panel);
  Fillet(FVector(72.42,Side*35.2,-38),FVector(5.0,4.8,30.5),.85,Trim);
 }
 Fillet(FVector(72.5,0,-36.8),FVector(5.2,15.2,38.5),1.05,Trim);
 Fillet(FVector(73.5,0,-56.3),FVector(5.4,74.0,7.2),1.4,Dark);
 Shape(TEXT("Cube"),FVector(114,0,-66),FVector(6,92,79),Dark);
 Fillet(FVector(-101,0,-62),FVector(12,98,92),4,Dark);
 Fillet(FVector(-121,0,-35),FVector(65,95,20),6,Exterior,FRotator(6,0,0));
 Fillet(FVector(-165,0,-45),FVector(78,66,15),5,Exterior,FRotator(9,0,0));
 TArray<FVector> CP,CN;TArray<int32> CT;TArray<FVector2D> CU;TArray<FLinearColor> CC;TArray<FProcMeshTangent> CG;
 auto CoamingPoint=[](float U,float V){
  const float HalfW=41-11*U, Y=V*HalfW;
  return FVector(68.8f+52*U+3.5f*V*V,Y,-11-8*U-10.5f*FMath::Pow(FMath::Abs(V),3.5f));
 };
 for(int I=0;I<=12;++I)for(int J=0;J<=32;++J){
  const float U=I/12.f,V=J/16.f-1;
  const FVector DX=(CoamingPoint(U+.002f,V)-CoamingPoint(U-.002f,V)).GetSafeNormal();
  const FVector DY=(CoamingPoint(U,V+.002f)-CoamingPoint(U,V-.002f)).GetSafeNormal();
  CP.Add(CoamingPoint(U,V));CN.Add(FVector::CrossProduct(DX,DY).GetSafeNormal());CU.Add(FVector2D(U*3,(V+1)*2));CC.Add(FLinearColor::White);CG.Add(FProcMeshTangent(DX,false));
 }
 for(int I=0;I<12;++I)for(int J=0;J<32;++J){int A=I*33+J,B=A+33;CT.Append({A,A+1,B,A+1,B+1,B});}
  const int LipStart=CP.Num();
 for(int J=0;J<=32;++J){
  const FVector Top=CoamingPoint(0,J/16.f-1);
  for(int V=0;V<2;++V){CP.Add(V?FVector(Top.X+1,Top.Y,Top.Z-3.4):Top);CN.Add(-FVector::ForwardVector);CU.Add(FVector2D(J/8.f,V*.3f));CC.Add(FLinearColor::White);CG.Add(FProcMeshTangent(0,1,0));}
 }
 for(int J=0;J<32;++J){int A=LipStart+J*2;CT.Append({A,A+2,A+1,A+1,A+2,A+3});}
 // Single curved rolled lip; the previous cylinders left 23 visible dark joints.
 const int RolledStart=CP.Num();constexpr int AroundLip=12;
 for(int J=0;J<=44;++J){const float V=J/22.f-1;const FVector Along=(CoamingPoint(0,V+.002f)-CoamingPoint(0,V-.002f)).GetSafeNormal(),Vertical=FVector::CrossProduct(FVector::ForwardVector,Along).GetSafeNormal();
  for(int K=0;K<=AroundLip;++K){const double A=K*2*PI/AroundLip;const FVector Radial=FVector::ForwardVector*FMath::Cos(A)+Vertical*FMath::Sin(A);CP.Add(CoamingPoint(0,V)+Radial*.65);CN.Add(Radial);CU.Add(FVector2D(J/14.,K/12.));CC.Add(FLinearColor::White);CG.Add(FProcMeshTangent(Along,false));}
 }
 for(int J=0;J<44;++J)for(int K=0;K<AroundLip;++K){const int A=RolledStart+J*(AroundLip+1)+K,B=A+AroundLip+1;CT.Append({A,A+1,B,A+1,B+1,B});}
 auto* Shroud=NewObject<UProceduralMeshComponent>(GetOwner(),TEXT("FighterSculptedCoaming"));Shroud->SetupAttachment(Mount);Shroud->RegisterComponent();Shroud->CreateMeshSection_LinearColor(0,CP,CT,CN,CU,CC,CG,false);Shroud->SetMaterial(0,Trim);Shroud->SetCollisionEnabled(ECollisionEnabled::NoCollision);
 auto At=[](float X,float U,float V){return FVector(X,76*(U/2048-.5f),-36+38*(.5f-V/1024));};
 auto Hardware=[&](float X,float U,float V,float D,float W,float H,UMaterialInterface* Mat){Part(TEXT("Cube"),At(X,U,V),FVector(D,W*76/2048,H*38/1024),Mat);};
 // Machined circular instrument rims. Leave the aperture open so the live
 // face stays readable at oblique head angles rather than painting it on a plate.
 auto Bezel=[&](float U,float V,float AtlasRadius){
  const FVector Center=At(69.7f,U,V);const double R=AtlasRadius*76/2048;
  TArray<FVector> Verts,Normals;TArray<int32> Indices;TArray<FVector2D> Uvs;TArray<FLinearColor> Colors;TArray<FProcMeshTangent> Tangents;
  for(int Band=0;Band<3;++Band)for(int I=0;I<=48;++I){const double A=I*2*PI/48;const FVector Radial(0,FMath::Cos(A),FMath::Sin(A));
   Verts.Add(Center+Radial*(R+(Band==0?-.04:Band==1?.26:.40))+FVector(Band==2?.33:-.72,0,0));
   Normals.Add((FVector(-1,0,0)+Radial*(Band==0?-.25:Band==1?.38:1.2)).GetSafeNormal());Uvs.Add(FVector2D(I/48.,Band*.5));Colors.Add(FLinearColor::White);Tangents.Add(FProcMeshTangent(0,-FMath::Sin(A),FMath::Cos(A)));
  }
  for(int Band=0;Band<2;++Band)for(int I=0;I<48;++I){const int A=Band*49+I,B=A+49;Indices.Append({A,B,A+1,A+1,B,B+1});}
  auto* M=NewObject<UProceduralMeshComponent>(GetOwner());M->SetupAttachment(Mount);M->SetCollisionEnabled(ECollisionEnabled::NoCollision);M->RegisterComponent();M->CreateMeshSection_LinearColor(0,Verts,Indices,Normals,Uvs,Colors,Tangents,false);M->SetMaterial(0,Rubber);
 };
 Bezel(1024,477,117);Bezel(1024,775,111);
 Bezel(1971,415,37);Bezel(1971,578,37);Bezel(79,460,37);
 for(float U:{112.f,740.f,817.f,1230.f,1308.f,1920.f})for(float V:{272.f,797.f})
  Part(TEXT("Cylinder"),At(69.58f,U,V),FVector(.48,.48,.21),FaceMetal,FRotator(90,0,0));
 auto PanelKnob=[&](float U,float V,float D){Part(TEXT("Cylinder"),At(66.45f,U,V),FVector(D,D,1.50),Rubber,FRotator(90,0,0));};
 // Small original stencil glyphs are batched physically on the key caps, in
 // front of their mounting surface. The instrument atlas does not sit on the buttons.
 auto KeyLegend=[&](float U,float V,const FString& Word,float Pixel){
  auto Glyph=[](TCHAR Ch)->const char*{switch(Ch){
   case '0':return "111101101101111";case '1':return "010110010010111";case '2':return "111001111100111";
   case '3':return "111001111001111";case '4':return "101101111001001";case '5':return "111100111001111";
   case '6':return "111100111101111";case '7':return "111001010010010";case '8':return "111101111101111";case '9':return "111101111001111";
   case 'A':return "010101111101101";case 'C':return "111100100100111";case 'E':return "111100110100111";
   case 'F':return "111100110100100";case 'G':return "111100101101111";case 'I':return "111010010010111";
   case 'L':return "100100100100111";case 'N':return "101111111111101";case 'R':return "110101110101101";
   case 'S':return "111100111001111";case 'T':return "111010010010010";case '-':return "000000111000000";
   default:return "000000000000000";}};
  const float Left=U-Pixel*(Word.Len()*4-1)*.5f;
  for(int I=0;I<Word.Len();++I){const char* Bits=Glyph(Word[I]);
   for(int Row=0;Row<5;++Row)for(int Column=0;Column<3;++Column){if(Bits[3*Row+Column]!='1')continue;
    int Last=Column;while(Last<2&&Bits[3*Row+Last+1]=='1')++Last;
    Hardware(65.96f,Left+Pixel*(4*I+.5f+(Column+Last)*.5f),V+(Row-2)*Pixel,.055f,Pixel*(Last-Column+.91f),Pixel*.85f,Legends);Column=Last;
   }
  }
 };
 // Sculpt the two display frames as rounded, open rings rather than four
 // square strips. One continuous contour carries the bevel around each corner.
 auto RoundedDisplayFrame=[&](float AtlasCenter){
  const FVector Center=At(68.6f,AtlasCenter,526);
  TArray<FVector> Verts,Normals;TArray<int32> Indices;TArray<FVector2D> Uvs;TArray<FLinearColor> Colors;TArray<FProcMeshTangent> Tangents;
  constexpr int Perimeter=40;
  const double Width[]={11.05,11.05,10.64,9.48,9.48},Height[]={10.79,10.79,10.37,9.10,9.10},Corner[]={1.32,1.32,1.03,.65,.65},Depth[]={.86,-.31,-.80,-.80,.87};
  for(int Band=0;Band<5;++Band)for(int K=0;K<4;++K)for(int I=0;I<10;++I){
   const double A=(K+I/9.)*PI*.5;const FVector Radial(0,FMath::Cos(A),FMath::Sin(A));
   const double Y=(K==0||K==3?1:-1)*(Width[Band]-Corner[Band])+Radial.Y*Corner[Band];
   const double Z=(K<2?1:-1)*(Height[Band]-Corner[Band])+Radial.Z*Corner[Band];
   const FVector Normal=(Band==0?Radial:Band==1?Radial-FVector::ForwardVector:Band==4?-Radial:-FVector::ForwardVector).GetSafeNormal();
   Verts.Add(Center+FVector(Depth[Band],Y,Z));Normals.Add(Normal);Uvs.Add(FVector2D(Y/11,Z/11));Colors.Add(FLinearColor::White);Tangents.Add(FProcMeshTangent(0,-Radial.Z,Radial.Y));
  }
  auto Tri=[&](int A,int B,int C){if(FVector::DotProduct(FVector::CrossProduct(Verts[B]-Verts[A],Verts[C]-Verts[A]),Normals[A]+Normals[B]+Normals[C])>0)Swap(B,C);Indices.Append({A,B,C});};
  for(int Band=0;Band<4;++Band)for(int I=0;I<Perimeter;++I){int A=Band*Perimeter+I,B=Band*Perimeter+(I+1)%Perimeter;Tri(A,B,A+Perimeter);Tri(B,B+Perimeter,A+Perimeter);}
  auto* Frame=NewObject<UProceduralMeshComponent>(GetOwner());Frame->SetupAttachment(Mount);Frame->SetCollisionEnabled(ECollisionEnabled::NoCollision);Frame->RegisterComponent();Frame->CreateMeshSection_LinearColor(0,Verts,Indices,Normals,Uvs,Colors,Tangents,false);Frame->SetMaterial(0,Dark);
 };
 for(int Side:{-1,1}){
  Fillet(FVector(-5,Side*47,-28.5),FVector(205,8,7),3.2,Trim);
  Fillet(FVector(-5,Side*48.5,-25),FVector(195,3.5,1.7),.55,Dark);
  Fillet(FVector(-4,Side*37,-47),FVector(132,18,23),3,Dark);
  Fillet(FVector(-5,Side*38,-35.5),FVector(123,16,2),.75,Panel);
  Fillet(FVector(64,Side*15,-83),FVector(17,12,4),1.5,FaceMetal,FRotator(-14,0,0));
  for(int I=0;I<5;++I)Part(TEXT("Cube"),FVector(58+I*2.6,Side*15,-80.7-I*.63),FVector(.75,10.5,.72),Rubber,FRotator(-14,0,0));
  Tube(FVector(62,Side*17,-83),FVector(75,Side*17,-89),2.3f,Steel);
  for(int X=-81;X<=69;X+=19){Part(TEXT("Cylinder"),FVector(X,Side*46.2,-25.55),FVector(.7,.7,.18),Steel);Part(TEXT("Cube"),FVector(X+3,Side*48.4,-25.25),FVector(1.15,1.4,.6),Rubber);}
  for(int X:{-66,57})Fillet(FVector(X,Side*45,-29),FVector(8,4.4,5),1.15,Steel);
  // Low-mounted console modules with perimeter screws, switch collars and guards.
  for(int X=-53;X<=37;X+=18){
   Part(TEXT("Cube"),FVector(X,Side*38,-34.5),FVector(16.7,14.8,1.15),Trim);
   for(int DX:{-7,7})for(int DY:{-6,6})Part(TEXT("Cylinder"),FVector(X+DX,Side*38+DY,-33.82),FVector(.9,.9,.22),FaceMetal);
   for(int K=-1;K<=1;++K){const FVector Pin(X+1.4*K,Side*38+K*3.2,-33.6);Part(TEXT("Cylinder"),Pin,FVector(1.6,1.6,.55),Metal);Part(TEXT("Cylinder"),Pin+FVector(0,0,1.06),FVector(.55,.55,2.4),FaceMetal,FRotator(17*K,0,0));}
   Part(TEXT("Cylinder"),FVector(X-4,Side*37,-32.6),FVector(2.4,2.4,2.4),Rubber);
   Part(TEXT("Cube"),FVector(X+5,Side*37,-33.7),FVector(2.2,4,.65),X==19?Red:Rubber);
  }
  const float Center=Side<0?437.5f:1610.5f;
  RoundedDisplayFrame(Center);
  // Five option-select buttons per edge surround each display.
  for(int Edge:{-1,1}){
   for(int J=-2;J<=2;++J){
    Hardware(67.25f,Center+Edge*275,526+J*89,1.25f,32,32,Rubber);
    Hardware(67.25f,Center+J*94,526+Edge*269,1.25f,33,30,Rubber);
   }
  }
  for(int EY:{-1,1})for(int EZ:{-1,1})Part(TEXT("Cylinder"),At(67.35f,Center+EY*275,526+EZ*268),FVector(.65,.65,.18),FaceMetal,FRotator(90,0,0));
 }
 // ICP above the center standby stack, DED to its right, right-hand instruments,
 // left-side gear handle and the pilot's protective ejection-handle cue.
 Fillet(At(68.4f,1024,154),FVector(2.7,18.3,8.16),.88,Dark);
 const TCHAR* Modes[]={TEXT("C1"),TEXT("C2"),TEXT("IFF"),TEXT("LST"),TEXT("A-A"),TEXT("A-G")};
 for(int I=0;I<6;++I){const float U=852+69*I;Hardware(66.7f,U,77,1.4f,49,23,Rubber);KeyLegend(U,77,Modes[I],2.15f);}
 const TCHAR* Numerics[]={TEXT("1"),TEXT("2"),TEXT("3"),TEXT("4"),TEXT("5"),TEXT("6"),TEXT("7"),TEXT("8"),TEXT("9"),TEXT("RCL"),TEXT("0"),TEXT("ENT")};
 for(int R=0;R<4;++R)for(int K=0;K<3;++K){const float U=944+80*K,V=116+34*R;const FString Key(Numerics[3*R+K]);Hardware(66.7f,U,V,1.4f,54,27,Rubber);KeyLegend(U,V,Key,Key.Len()>1?2.65f:3.6f);}
 PanelKnob(837,149,2.05f);PanelKnob(1211,149,2.05f);
 for(int EY:{-1,1})for(int EZ:{-1,1})Part(TEXT("Cylinder"),At(66.95f,1024+EY*228,154+EZ*98),FVector(.58,.58,.21),Steel,FRotator(90,0,0));
 Hardware(66.6f,839,207,1.1f,32,40,Panel);Hardware(66.6f,1209,207,1.1f,32,40,Panel);
 for(int Side:{-1,1})Hardware(68.5f,1646+Side*228,154,2,34,169,Dark);
 Hardware(68.5f,1646,77,2,474,24,Dark);Hardware(68.5f,1646,231,2,474,24,Dark);
 Part(TEXT("Cylinder"),At(66,116,869),FVector(2.9,2.9,4),Rubber,FRotator(90,0,0));
 Part(TEXT("Sphere"),At(62.5,116,869),FVector(1.9,3.2,2.9),FaceMetal);
 for(int K=0;K<8;++K)Hardware(67.75f,1446+(K%4)*125,871+(K/4)*69,1,89,28,K==0?Red:Rubber);
 Shape(TEXT("Cube"),FVector(26,0,-76),FVector(10,17,3),Dark);
 Tube(FVector(26,-5,-74),FVector(24,-4,-67),1.3f,Yellow);Tube(FVector(24,-4,-67),FVector(24,4,-67),1.3f,Yellow);Tube(FVector(24,4,-67),FVector(26,5,-74),1.3f,Yellow);
 // Seamless transparent loft. The forward section tapers into the nose rather
 // than putting a metal crossbar in the pilot's line of sight.
 P.Reset();N.Reset();T.Reset();UV.Reset();C.Reset();Tang.Reset();
 constexpr int Rings=40,Segments=48;
 auto Height=[](float U){return 68.f*FMath::Pow(FMath::Max(.025f,FMath::Sin(PI*U)),.8f);};
 for(int I=0;I<=Rings;++I)for(int J=0;J<=Segments;++J){float U=float(I)/Rings,V=float(J)/Segments,A=PI*V,H=Height(U);P.Add(FVector(-105+270*U,49*FMath::Cos(A),-27+H*FMath::Sin(A)));const float Slope=(Height(FMath::Min(1.f,U+.002f))-Height(FMath::Max(0.f,U-.002f)))/1.08f;N.Add(FVector(-Slope*FMath::Sin(A),H*FMath::Cos(A)/49,FMath::Sin(A)).GetSafeNormal());UV.Add(FVector2D(U,V));C.Add(FLinearColor::White);Tang.Add(FProcMeshTangent(FVector(1,0,Slope*FMath::Sin(A)).GetSafeNormal(),false));}
 for(int I=0;I<Rings;++I)for(int J=0;J<Segments;++J){int L=I*(Segments+1)+J,R=L+Segments+1;T.Append({L,L+1,R,L+1,R+1,R});}
 auto* Glazing=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Flightline/Materials/M_FighterCanopy.M_FighterCanopy"));
 if(!Glazing)Glazing=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Flightline/Materials/M_C172Window.M_C172Window"));
 if(Glazing){auto* Canopy=NewObject<UProceduralMeshComponent>(GetOwner(),TEXT("FighterBubbleGlazing"));Canopy->SetupAttachment(Mount);Canopy->SetCastShadow(false);Canopy->RegisterComponent();Canopy->CreateMeshSection_LinearColor(0,P,T,N,UV,C,Tang,false);Canopy->SetMaterial(0,Glazing);Canopy->SetCollisionEnabled(ECollisionEnabled::NoCollision);}
 for(int J=0;J<48;++J){float A=PI*J/48,B=PI*(J+1)/48,H=Height(35.f/270);Tube(FVector(-70,49*FMath::Cos(A),-27+H*FMath::Sin(A)),FVector(-70,49*FMath::Cos(B),-27+H*FMath::Sin(B)),3.5f,Trim);}
 // ACES-II-inspired silhouette: fixed launch rails, reclined pan and back, layered
 // cushions, square headbox, and restrained canvas harness in place of an egg seat.
 const FRotator Recline(23,0,0);
 Fillet(FVector(-51,0,-40),FVector(13,43,73),4,Steel,Recline);
 Fillet(FVector(-44,0,-39),FVector(10,37,62),4,Olive,Recline);
 Fillet(FVector(-63,0,3),FVector(19,37,20),4,Dark);
 Fillet(FVector(-53,0,3),FVector(8,27,14),3,Olive);
 Fillet(FVector(-31,0,-77),FVector(52,42,9),3,Steel,FRotator(-4,0,0));
 Fillet(FVector(-28,0,-70.5),FVector(46,36,8),3.1,Olive,FRotator(-4,0,0));
 for(int Side:{-1,1}){
  Tube(FVector(-81,Side*20,15),FVector(-52,Side*20,-83),3.5f,Steel);
  Fillet(FVector(-57,Side*18,-3),FVector(11,8,15),2.4,Dark,FRotator(14,0,0));
  Fillet(FVector(-34,Side*20,-68),FVector(39,6,10),2.6,Dark);
  Fillet(FVector(-41,Side*12,-29),FVector(.95,4.7,42),.32,Webbing,Recline);
  Fillet(FVector(-39,Side*12,-46),FVector(2.6,6,4.8),.65,Steel,Recline);
  Fillet(FVector(-17,Side*15,-66),FVector(10,4.8,1.2),.45,Webbing,FRotator(0,Side*26,0));
  Fillet(FVector(-13,Side*12,-65),FVector(4.2,3.3,2.2),.55,Steel);
  Fillet(FVector(-81,Side*34,-21),FVector(8,9,7),1.65,Steel);
 }
 // HOTAS hardware anchored into its respective console. Hat, trigger and
 // palm rest are supported by the grip and throttle rather than floating.
 Shape(TEXT("Cube"),FVector(7,34,-32),FVector(9,8,4),Rubber);
 auto* StickMaterial=Material(TEXT("M_C172ControlPlastic"),FLinearColor(.16f,.18f,.19f));
 FighterStickPivot=NewObject<USceneComponent>(GetOwner(),TEXT("FighterStickPivot"));FighterStickPivot->SetupAttachment(Mount);FighterStickPivot->SetRelativeLocation(FVector(7,34,-32));FighterStickPivot->RegisterComponent();
 auto StickPart=[&](USceneComponent* C){const FVector P=C->GetRelativeLocation();C->AttachToComponent(FighterStickPivot,FAttachmentTransformRules::KeepRelativeTransform);C->SetRelativeLocation(P-FVector(7,34,-32));if(auto* Primitive=Cast<UPrimitiveComponent>(C))Primitive->SetLightingChannels(true,true,false);return C;};
 StickPart(Tube(FVector(7,34,-32),FVector(5,34,-19),3.4f,Dark));
 auto* Grip=Shape(TEXT("Sphere"),FVector(4,34,-18),FVector(7,6,12),StickMaterial);Grip->SetRelativeRotation(FRotator(-17,0,-8));StickPart(Grip);
 StickPart(Shape(TEXT("Sphere"),FVector(3,33,-13.1),FVector(5.1,5.8,4.8),StickMaterial));
 auto* Hat=Shape(TEXT("Cylinder"),FVector(3,33,-10.8),FVector(1.65,1.65,1.3),FaceMetal);Hat->SetRelativeRotation(FRotator(-11,0,0));StickPart(Hat);
 StickPart(Shape(TEXT("Sphere"),FVector(1.8,31.7,-13),FVector(1.25,1.28,1.2),Red));
 auto* Trigger=Shape(TEXT("Cube"),FVector(7.2,34,-17),FVector(1.6,2.1,3.1),Dark);Trigger->SetRelativeRotation(FRotator(-22,0,0));StickPart(Trigger);
 Shape(TEXT("Cube"),FVector(10,-36,-32),FVector(19,9,4),Rubber);
 Tube(FVector(10,-36,-32),FVector(8,-36,-24),3.4f,Metal);
 Part(TEXT("Sphere"),FVector(8,-36,-23),FVector(13,8,6),Rubber);
 for(int J=0;J<3;++J)Part(TEXT("Cylinder"),FVector(11+J*1.65,-33.3,-22.2),FVector(1.1,1.1,1.15),FaceMetal,FRotator(0,0,70));
 auto Screen=[&](FVector Loc,FVector2D Size,UCanvasRenderTarget2D* Target,bool HUD=false){
  // Filter minified instrument/HUD texels instead of sampling a single full-size
  // atlas level during subpixel head motion. Recreate before binding the sampler.
  Target->bAutoGenerateMips=true;Target->MipsSamplerFilter=TF_Trilinear;Target->Filter=TF_Trilinear;Target->UpdateResource();
  auto* F=Shape(TEXT("Plane"),Loc,FVector(Size.X,Size.Y,100),Dark);F->SetRelativeRotation(FRotator(0,90,90));F->SetCastShadow(false);auto* Base=LoadObject<UMaterialInterface>(nullptr,HUD?TEXT("/Game/Flightline/Materials/M_FighterHUD.M_FighterHUD"):TEXT("/Game/Flightline/Materials/M_CockpitFace.M_CockpitFace"));F->TranslucencySortPriority=HUD?2:0;auto* M=UMaterialInstanceDynamic::Create(Base,this);if(M){M->SetTextureParameterValue(TEXT("GaugeTexture"),Target);F->SetMaterial(0,M);}};
 Faces=UCanvasRenderTarget2D::CreateCanvasRenderTarget2D(GetWorld(),UCanvasRenderTarget2D::StaticClass(),2048,1024);Faces->ClearColor=FLinearColor::Transparent;Faces->OnCanvasRenderTargetUpdate.AddDynamic(this,&UFlightlineCockpit::DrawFaces);Screen(FVector(69.8f,0,-36),FVector2D(76,38),Faces);
 // Dedicated transparent, aircraft-fixed HUD combiner; it never follows the head camera.
 JetHUD=UCanvasRenderTarget2D::CreateCanvasRenderTarget2D(GetWorld(),UCanvasRenderTarget2D::StaticClass(),1024,1024);JetHUD->ClearColor=FLinearColor::Transparent;JetHUD->OnCanvasRenderTargetUpdate.AddDynamic(this,&UFlightlineCockpit::DrawJetHUD);Screen(FVector(91.6,0,.7),FVector2D(27,21.8),JetHUD,true);
 if(auto* Lens=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Flightline/Materials/M_C172GaugeLens.M_C172GaugeLens"))){
  // Actual pane behind the image plane. The clipped upper corners match its brackets.
  auto* M=NewObject<UProceduralMeshComponent>(GetOwner(),TEXT("FighterHUDCombinerGlass"));M->SetupAttachment(Mount);M->SetCastShadow(false);M->RegisterComponent();
  const TArray<FVector> Glass={FVector(92.3,-13.2,-10.3),FVector(92.3,13.2,-10.3),FVector(93.65,12.5,8.6),FVector(93.86,10.2,11.7),FVector(93.86,-10.2,11.7),FVector(93.65,-12.5,8.6)};
  const TArray<int32> GT={0,1,2,0,2,3,0,3,4,0,4,5};const FVector GN=FVector(-1,0,.054).GetSafeNormal();
  TArray<FVector> GNormals;TArray<FVector2D> GUV;TArray<FLinearColor> GC;TArray<FProcMeshTangent> GTS;for(const FVector& V:Glass){GNormals.Add(GN);GUV.Add(FVector2D(V.Y/29+.5,(19-V.Z)/30));GC.Add(FLinearColor::White);GTS.Add(FProcMeshTangent(0,1,0));}
  M->CreateMeshSection_LinearColor(0,Glass,GT,GNormals,GUV,GC,GTS,false);M->SetMaterial(0,Lens);M->SetCollisionEnabled(ECollisionEnabled::NoCollision);
 }
 Fillet(FVector(89,0,-12.8),FVector(16,31,5),1.45,Trim);
 for(int Side:{-1,1}){
  Fillet(FVector(90,Side*13.6,-7.7),FVector(7.8,2.7,10.6),1.25,Dark,FRotator(-8,0,0));
  Tube(FVector(92.8,Side*13.2,-10.2),FVector(93.7,Side*12.5,8.6),.5f,Trim);
 }
 // Thin polished edge defines the clipped combiner outline without a frame.
 auto* GlassEdge=Material(TEXT("M_C172Metal"),FLinearColor(.18f,.25f,.25f));
 Tube(FVector(93.65,-12.5,8.6),FVector(93.86,-10.2,11.7),.22f,GlassEdge);
 Tube(FVector(93.86,-10.2,11.7),FVector(93.86,10.2,11.7),.22f,GlassEdge);
 Tube(FVector(93.86,10.2,11.7),FVector(93.65,12.5,8.6),.22f,GlassEdge);
 // A restrained diffuse-only interior fill approximates sky bounced through the
 // canopy. Keep the real sun on channel zero and confine this light to cockpit meshes.
 for(USceneComponent* Child:Mount->GetAttachChildren())if(auto* Primitive=Cast<UPrimitiveComponent>(Child))Primitive->SetLightingChannels(true,true,false);
 auto* Bounce=NewObject<UPointLightComponent>(GetOwner(),TEXT("FighterCockpitSkyBounce"));Bounce->SetupAttachment(Mount);Bounce->SetRelativeLocation(FVector(2,0,21));Bounce->SetIntensityUnits(ELightUnits::Lumens);Bounce->SetIntensity(1850);Bounce->SetAttenuationRadius(145);Bounce->SetLightColor(FLinearColor(.85f,.91f,1.f));Bounce->SetSpecularScale(0);Bounce->SetCastShadows(false);Bounce->SetLightingChannels(false,true,false);Bounce->RegisterComponent();
 if(bMountainNavigationEnabled){MountainHUD=UCanvasRenderTarget2D::CreateCanvasRenderTarget2D(GetWorld(),UCanvasRenderTarget2D::StaticClass(),1024,128);MountainHUD->ClearColor=FLinearColor::Transparent;MountainHUD->OnCanvasRenderTargetUpdate.AddDynamic(this,&UFlightlineCockpit::DrawMountainHUD);MountainHUD->UpdateResource();}
 Faces->UpdateResource();JetHUD->UpdateResource();
}

void UFlightlineCockpit::DrawFighter(UCanvas* C,int32 W,int32 H){
 const float S=W/2048.f;
 const FLinearColor Green(.21f,.97f,.46f),Soft(.62f,.73f,.72f),Ink(.026f,.032f,.037f),LCD(.009f,.031f,.021f),Amber(1.f,.58f,.19f);
 auto Fill=[&](float X,float Y,float A,float B,FLinearColor Col){FCanvasTileItem Tile(FVector2D(X,Y)*S,FVector2D(A,B)*S,Col);Tile.BlendMode=SE_BLEND_Opaque;C->DrawItem(Tile);};
 auto Line=[&](float X,float Y,float X2,float Y2,FLinearColor Col,float D=2.f){C->K2_DrawLine(FVector2D(X,Y)*S,FVector2D(X2,Y2)*S,D*S,Col);};
 auto Rect=[&](float X,float Y,float A,float B,FLinearColor Col){C->K2_DrawBox(FVector2D(X,Y)*S,FVector2D(A,B)*S,2*S,Col);};
 auto Txt=[&](const FString& V,float X,float Y,float Scale,FLinearColor Col){C->K2_DrawText(GEngine->GetSmallFont(),V,FVector2D(X,Y)*S,FVector2D(Scale*S),Col,0,FLinearColor::Black,FVector2D::ZeroVector,false,false,false,FLinearColor::Black);};
 auto Path=[&](FVector2D A,FVector2D B,FLinearColor Col,float D=2.f){Line(A.X,A.Y,B.X,B.Y,Col,D);};
 auto Ring=[&](FVector2D O,float R,FLinearColor Col,float D){for(int I=0;I<64;++I){float A=I*2*PI/64,B=(I+1)*2*PI/64;Path(O+R*FVector2D(FMath::Cos(A),FMath::Sin(A)),O+R*FVector2D(FMath::Cos(B),FMath::Sin(B)),Col,D);}};
 auto Gauge=[&](FVector2D O,float R){Ring(O,R,FLinearColor(.045f,.051f,.060f),13);Ring(O,R-7,Soft,2.2f);for(int I=0;I<24;++I){float A=I*2*PI/24;FVector2D D(FMath::Sin(A),-FMath::Cos(A));Path(O+D*(R-(I%3?19:26)),O+D*(R-13),Soft,I%3?1.4f:2.4f);}};
 for(int Side:{-1,1}){
  const float X=Side<0?180:1353;
  Fill(X-29,249,573,554,Ink);Fill(X,280,515,492,LCD);Rect(X+11,291,493,470,FLinearColor(.17f,.32f,.24f));
  Line(X+24,357,X+491,357,FLinearColor(.18f,.36f,.25f));Line(X+24,709,X+491,709,FLinearColor(.18f,.36f,.25f));
  Txt(Side<0?(bRadarPage?FString::Printf(TEXT("A-A    RADAR    %d KM"),RadarScaleKm):FString(TEXT("FLT    NORM    DATA"))):FString(TEXT("ENG    NORM    SYS")),X+47,302,2.0f,Green);
  Txt(Side<0?(bRadarPage?TEXT("HDG UP       360 DEG"):TEXT("IAS      ALT      V/S")):TEXT("N2     FUEL     GEAR"),X+65,727,1.55f,Green);
  for(int J=0;J<5;++J){
   Line(X+15,378+J*73,X+22,378+J*73,Soft);
   Line(X+493,378+J*73,X+500,378+J*73,Soft);
  }
 }
 if(bRadarPage){
  constexpr float CX=438,CY=518,Radius=132;
  const FLinearColor Grid(.13f,.32f,.21f),Contact(1.f,.72f,.27f);
  for(float RingRadius:{Radius,Radius*.4f})for(int I=0;I<48;++I){
   const float A=I*PI/24,B=(I+1)*PI/24;
   Line(CX+RingRadius*FMath::Sin(A),CY-RingRadius*FMath::Cos(A),CX+RingRadius*FMath::Sin(B),CY-RingRadius*FMath::Cos(B),Grid,1.7f);
  }
  Line(CX,CY-Radius,CX,CY+Radius,Grid);Line(CX-Radius,CY,CX+Radius,CY,Grid);
  Txt(TEXT("FWD"),CX-22,365,1.4f,Soft);
  Line(CX-7,CY+8,CX,CY-8,Green,2.5f);Line(CX,CY-8,CX+7,CY+8,Green,2.5f);Line(CX+7,CY+8,CX-7,CY+8,Green,2.5f);
  if(bRadarContact){
   const float A=FMath::DegreesToRadians(RadarAzDeg),R=FMath::Clamp(RadarRangeKm/float(RadarScaleKm),0.f,1.f)*Radius;
   const float X=CX+FMath::Sin(A)*R,Y=CY-FMath::Cos(A)*R;
   Fill(X-6,Y-6,12,12,Contact);Rect(X-12,Y-12,24,24,Contact);
   if(bRadarLocked)Rect(X-17,Y-17,34,34,Contact);
   Txt(TEXT("F-16"),X+(X>CX+60?-64:17),Y-9,1.55f,Contact);
   Txt(FString::Printf(TEXT("%s   %.2f KM"),bRadarLocked?TEXT("LOCK"):TEXT("CONTACT"),RadarRangeKm),251,673,1.7f,Contact);
  }else Txt(TEXT("NO CONTACT WITHIN 5 KM"),249,673,1.45f,Soft);
 }else{
  Txt(FString::Printf(TEXT("%03.0f"),Values[0]/1.150779f),225,403,4.2f,Green);
  Txt(TEXT("KIAS"),400,441,1.9f,Soft);
  Txt(FString::Printf(TEXT("%05.0f"),Values[1]),225,502,4.0f,Green);
  Txt(TEXT("FT"),458,537,1.9f,Soft);
  Txt(FString::Printf(TEXT("%+.0f FPM"),Values[2]),225,595,2.5f,Green);
  Txt(FString::Printf(TEXT("M %.2f    G %+.1f"),JetMach,JetG),225,658,2.3f,Green);
 }
 Txt(FString::Printf(TEXT("N2   %05.1f %%"),Values[3]/100),1398,405,3.1f,Green);
 Txt(FString::Printf(TEXT("FUEL %05.0f LB"),JetFuel),1398,487,3.1f,Green);
 Txt(FString::Printf(TEXT("GEAR %s"),JetGear>.95f?TEXT("DOWN"):JetGear<.05f?TEXT("UP"):TEXT("TRANSIT")),1398,576,2.6f,JetGear>.95f?Green:Soft);
 Txt(FString::Printf(TEXT("SPD BRK %02.0f %%"),JetBrake*100),1398,653,2.6f,JetBrake>.05f?Amber:Green);
 // DED is a simple flight-data repeater. The surrounding ICP is modeled but
 // decorative: its keypad does not imply functioning radios or navigation.
 Fill(1431,88,428,133,LCD);Rect(1433,89,423,129,FLinearColor(.16f,.27f,.20f));
 Txt(TEXT("    FLIGHT DATA"),1472,102,2.0f,Green);
 Txt(FString::Printf(TEXT("HDG %03.0f   %.2f M"),FMath::Fmod(Values[9]+360,360),JetMach),1472,151,2.0f,Green);
 Txt(TEXT("HUD / ICP"),972,17,1.45f,Soft);
 Txt(TEXT("ICP"),786,242,1.4f,Soft);
 Fill(881,321,287,605,Ink);
 // Standby attitude uses blue/brown halves clipped to the gauge by constructing
 // scanline segments only within the circle. Roll and pitch share solver units.
 const FVector2D AO(1024,477);const float AR=111;
 const float RollRad=FMath::DegreesToRadians(-Roll),CS=FMath::Cos(RollRad),SN=FMath::Sin(RollRad);
 const float Horizon=FMath::Clamp(Pitch,-40.f,40.f)*2.f;
 const FLinearColor Sky(.11f,.29f,.46f),Ground(.39f,.20f,.105f);
 for(int Y=-106;Y<=106;Y+=3){
  const float Extent=FMath::Sqrt(AR*AR-Y*Y)-4,Left=-Extent,Right=Extent;
  if(FMath::Abs(SN)<.001f)Path(AO+FVector2D(Left,Y),AO+FVector2D(Right,Y),CS*Y>Horizon?Ground:Sky,3.7f);
  else{
   const float Cut=FMath::Clamp((CS*Y-Horizon)/SN,Left,Right);
   if(Cut>Left)Path(AO+FVector2D(Left,Y),AO+FVector2D(Cut,Y),SN>0?Ground:Sky,3.7f);
   if(Cut<Right)Path(AO+FVector2D(Cut,Y),AO+FVector2D(Right,Y),SN>0?Sky:Ground,3.7f);
  }
 }
 Gauge(AO,117);
 Path(AO+FVector2D(-52,0),AO+FVector2D(-14,0),Amber,4);Path(AO+FVector2D(14,0),AO+FVector2D(52,0),Amber,4);
 Path(AO+FVector2D(-14,0),AO+FVector2D(0,12),Amber,4);Path(AO+FVector2D(0,12),AO+FVector2D(14,0),Amber,4);
 Txt(TEXT("STBY ATT"),972,608,1.45f,Soft);
 const FVector2D HO(1024,775);Gauge(HO,111);
 for(int I=0;I<4;++I){float A=FMath::DegreesToRadians(float(I*90)-Values[9]);FVector2D P=HO+FVector2D(FMath::Sin(A),-FMath::Cos(A))*73-FVector2D(7,10);Txt(FString(TEXT("NESW")).Mid(I,1),P.X,P.Y,1.55f,Soft);}
 Path(HO+FVector2D(0,-40),HO+FVector2D(0,44),Green,3);Path(HO+FVector2D(-37,0),HO+FVector2D(37,0),Green,3);
 Txt(FString::Printf(TEXT("%03.0f"),FMath::Fmod(Values[9]+360,360)),1001,838,1.7f,Soft);
 auto AuxDial=[&](FVector2D O,float Radius,float Fraction,const TCHAR* Label){
  for(int I=-int(Radius-4);I<=int(Radius-4);I+=2){const float Half=FMath::Sqrt(FMath::Max(0.f,(Radius-3)*(Radius-3)-I*I));Path(O+FVector2D(-Half,I),O+FVector2D(Half,I),Ink,2.6f);}
  Ring(O,Radius-3,Soft,1.4f);
  for(int I=0;I<=8;++I){const float A=FMath::DegreesToRadians(-130.f+32.5f*I);const FVector2D D(FMath::Sin(A),-FMath::Cos(A));Path(O+D*(Radius-9),O+D*(Radius-4),Soft,1.4f);}
  const float A=FMath::DegreesToRadians(-130.f+260.f*FMath::Clamp(Fraction,0.f,1.f));Path(O,O+FVector2D(FMath::Sin(A),-FMath::Cos(A))*(Radius-11),FLinearColor(.92f,.94f,.91f),2.5f);
  Txt(Label,O.X-22,O.Y+Radius+5,1.18f,Soft);
 };
 AuxDial(FVector2D(1971,415),37,Values[3]/10000,TEXT("RPM"));
 AuxDial(FVector2D(1971,578),37,JetFuel/7100,TEXT("FUEL"));
 AuxDial(FVector2D(79,460),37,Values[0]/(1.150779f*800),TEXT("KIAS"));
 Txt(TEXT("LDG GEAR"),157,855,1.8f,Soft);Txt(JetGear>.95f?TEXT("DOWN"):JetGear<.05f?TEXT("UP"):TEXT("TRANSIT"),157,897,1.7f,JetGear>.95f?Green:Amber);
 Txt(TEXT("MASTER CAUTION"),1402,823,1.3f,Soft);
 Txt(TEXT("FUEL     HYD     ELEC     FLCS"),1400,895,1.18f,Soft);
 Txt(TEXT("AIR      DATA    ENG      CABIN"),1400,965,1.15f,Soft);
}
void UFlightlineCockpit::DrawMountainHUD(UCanvas* C,int32 W,int32 H){
 const FLinearColor G(.14f,1,.32f,1);const float S=W/1024.f;
 auto L=[&](float X,float Y,float A,float B,float Width=5.f){
  const FVector2D P=FVector2D(X,Y)*S,Q=FVector2D(A,B)*S;
  const float Core=FMath::Max(Width,5.f)*S;
  // Soft coverage shoulders keep a line from popping between adjacent pixels.
  C->K2_DrawLine(P,Q,Core+2*S,FLinearColor(G.R*.18f,G.G*.18f,G.B*.18f,.18f));
  C->K2_DrawLine(P,Q,Core+S,FLinearColor(G.R*.45f,G.G*.45f,G.B*.45f,.45f));
  C->K2_DrawLine(P,Q,Core,G);
 };
 auto Box=[&](float X,float Y,float Wide,float Tall){L(X,Y,X+Wide,Y,3);L(X+Wide,Y,X+Wide,Y+Tall,3);L(X+Wide,Y+Tall,X,Y+Tall,3);L(X,Y+Tall,X,Y,3);};
 // The Canvas font pass failed to write glyph alpha against a transparent RT.
 // Stroke graphics use the same coverage path as the already-visible ladder.
 auto Txt=[&](const FString& Value,float X,float Y,float Size=1.f){
  static constexpr uint8 Digit[]={0x3f,0x06,0x5b,0x4f,0x66,0x6d,0x7d,0x07,0x7f,0x6f};
  static constexpr int Segments[][4]={{1,0,17,0},{18,1,18,16},{18,19,18,34},{1,35,17,35},{0,19,0,34},{0,1,0,16},{1,17,17,17}};
  for(const TCHAR D:Value){
   auto Mark=[&](float X1,float Y1,float X2,float Y2){L(X+X1*Size,Y+Y1*Size,X+X2*Size,Y+Y2*Size,FMath::Max(2.7f,4.3f*Size));};
   uint8 Mask=0;
   if(D>=TCHAR('0')&&D<=TCHAR('9'))Mask=Digit[D-TCHAR('0')];
   else if(D==TCHAR('G'))Mask=0x7d;
   else if(D==TCHAR('-')||D==TCHAR('+')){Mask=0x40;if(D==TCHAR('+'))Mark(9,9,9,26);}
   else if(D==TCHAR('.'))Mark(7,35,10,35);
   else if(D==TCHAR('A'))Mask=0x77;
   else if(D==TCHAR('S'))Mask=0x6d;
   else if(D==TCHAR('H'))Mask=0x76;
   else if(D==TCHAR('O'))Mask=0x3f;
   else if(D==TCHAR('T')){Mark(0,0,18,0);Mark(9,0,9,35);}
   else if(D==TCHAR('I')){Mark(0,0,18,0);Mark(9,0,9,35);Mark(0,35,18,35);}
   else if(D==TCHAR('N')){Mark(0,35,0,0);Mark(0,0,18,35);Mark(18,35,18,0);}
   else if(D==TCHAR('W')){Mark(0,0,3,35);Mark(3,35,9,20);Mark(9,20,15,35);Mark(15,35,18,0);}
   else if(D==TCHAR('M')){Mark(0,35,0,0);Mark(0,0,9,16);Mark(9,16,18,0);Mark(18,0,18,35);}
   for(int I=0;I<7;++I)if(Mask&(1<<I))Mark(Segments[I][0],Segments[I][1],Segments[I][2],Segments[I][3]);
   X+=27*Size;
  }
 };
 const auto Nav=FlightlineMountainNavigation::Evaluate(GetOwner()->GetActorLocation(),Values[9]);
 if(Nav.Valid){Txt(TEXT("MT WASHINGTON"),325,0,.9f);Txt(FString::Printf(TEXT("%03d T  %.1f NM"),FMath::RoundToInt(Nav.Bearing)%360,Nav.RangeNM),325,51,.8f);}
}

void UFlightlineCockpit::DrawJetHUD(UCanvas* C,int32 W,int32 H){
 const FLinearColor G(.14f,1,.32f,1);const float S=W/1024.f;
 auto L=[&](float X,float Y,float A,float B,float Width=5.f){
  const FVector2D P=FVector2D(X,Y)*S,Q=FVector2D(A,B)*S;
  const float Core=FMath::Max(Width,5.f)*S;
  // Soft coverage shoulders keep a line from popping between adjacent pixels.
  C->K2_DrawLine(P,Q,Core+2*S,FLinearColor(G.R*.18f,G.G*.18f,G.B*.18f,.18f));
  C->K2_DrawLine(P,Q,Core+S,FLinearColor(G.R*.45f,G.G*.45f,G.B*.45f,.45f));
  C->K2_DrawLine(P,Q,Core,G);
 };
 auto Box=[&](float X,float Y,float Wide,float Tall){L(X,Y,X+Wide,Y,3);L(X+Wide,Y,X+Wide,Y+Tall,3);L(X+Wide,Y+Tall,X,Y+Tall,3);L(X,Y+Tall,X,Y,3);};
 // The Canvas font pass failed to write glyph alpha against a transparent RT.
 // Stroke graphics use the same coverage path as the already-visible ladder.
 auto Txt=[&](const FString& Value,float X,float Y,float Size=1.f){
  static constexpr uint8 Digit[]={0x3f,0x06,0x5b,0x4f,0x66,0x6d,0x7d,0x07,0x7f,0x6f};
  static constexpr int Segments[][4]={{1,0,17,0},{18,1,18,16},{18,19,18,34},{1,35,17,35},{0,19,0,34},{0,1,0,16},{1,17,17,17}};
  for(const TCHAR D:Value){
   auto Mark=[&](float X1,float Y1,float X2,float Y2){L(X+X1*Size,Y+Y1*Size,X+X2*Size,Y+Y2*Size,FMath::Max(2.7f,4.3f*Size));};
   uint8 Mask=0;
   if(D>=TCHAR('0')&&D<=TCHAR('9'))Mask=Digit[D-TCHAR('0')];
   else if(D==TCHAR('G'))Mask=0x7d;
   else if(D==TCHAR('-')||D==TCHAR('+')){Mask=0x40;if(D==TCHAR('+'))Mark(9,9,9,26);}
   else if(D==TCHAR('.'))Mark(7,35,10,35);
   else if(D==TCHAR('A'))Mask=0x77;
   else if(D==TCHAR('S'))Mask=0x6d;
   else if(D==TCHAR('H'))Mask=0x76;
   else if(D==TCHAR('O'))Mask=0x3f;
   else if(D==TCHAR('T')){Mark(0,0,18,0);Mark(9,0,9,35);}
   else if(D==TCHAR('I')){Mark(0,0,18,0);Mark(9,0,9,35);Mark(0,35,18,35);}
   else if(D==TCHAR('N')){Mark(0,35,0,0);Mark(0,0,18,35);Mark(18,35,18,0);}
   else if(D==TCHAR('W')){Mark(0,0,3,35);Mark(3,35,9,20);Mark(9,20,15,35);Mark(15,35,18,0);}
   else if(D==TCHAR('M')){Mark(0,35,0,0);Mark(0,0,9,16);Mark(9,16,18,0);Mark(18,0,18,35);}
   for(int I=0;I<7;++I)if(Mask&(1<<I))Mark(Segments[I][0],Segments[I][1],Segments[I][2],Segments[I][3]);
   X+=27*Size;
  }
 };
 if(bMountainNavigationEnabled){
 const auto Nav=FlightlineMountainNavigation::Evaluate(GetOwner()->GetActorLocation(),Values[9]);
 if(Nav.Valid){
  if(MountainHUD)C->K2_DrawTexture(MountainHUD,FVector2D(0,824)*S,FVector2D(1024,128)*S,FVector2D::ZeroVector,FVector2D(1,1),FLinearColor::White,BLEND_Translucent);
  const float X=512+FMath::Clamp(float(Nav.Turn),-60.f,60.f)*3.f;L(X-13,195,X,180,4);L(X,180,X+13,195,4);
 }
 }
 const int IAS=FMath::Clamp(FMath::RoundToInt(Values[0]/1.150779f),0,999),Altitude=FMath::Clamp(FMath::RoundToInt(Values[1]),-9999,99999);
 const float Hdg=FMath::Fmod(FMath::Fmod(Values[9],360.f)+360.f,360.f);
 const int Heading=(FMath::RoundToInt(Hdg)+360)%360;
 Box(55,410,112,59);Txt(FString::Printf(TEXT("%03d"),IAS),74,421);
 Box(836,410,145,59);Txt(FString::Printf(TEXT("%05d"),Altitude),852,421,.89f);
 Box(466,108,92,53);Txt(FString::Printf(TEXT("%03d"),Heading),480,118,.88f);
 Txt(FString::Printf(TEXT("M %.2f"),JetMach),73,699,.86f);Txt(FString::Printf(TEXT("%+.1f G"),JetG),812,699,.86f);
 for(int I=-4;I<=4;++I){const float Offset=I*45-FMath::Fmod(Hdg,5.f)*9;if(FMath::Abs(Offset)>180)continue;const float X=512+Offset;L(X,86,X,86-(I%2?7:13),3.f);}
 L(437,512,485,512);L(539,512,587,512);L(485,512,495,520);L(529,520,539,512);
 const float Angle=FMath::DegreesToRadians(-Roll);const FVector2D Across(FMath::Cos(Angle),FMath::Sin(Angle)),Up(-Across.Y,Across.X);
 for(int I=-8;I<=8;++I){
  const float Offset=(Pitch-I*10)*11;if(FMath::Abs(Offset)>255)continue;
  const FVector2D O=FVector2D(512,512)+Up*Offset;
  auto Step=[&](float A,float B){const FVector2D P=O+Across*A,Q=O+Across*B;L(P.X,P.Y,Q.X,Q.Y,I==0?4.f:3.6f);};
  if(I<0){for(int Side:{-1,1})for(int J=0;J<3;++J)Step(Side*(51+J*25),Side*(65+J*25));}
  else for(int Side:{-1,1})Step(Side*(I==0?41:52),Side*(I==0?183:122));
  if(I){const FVector2D Label=O+Across*139-Up*8;Txt(FString::Printf(TEXT("%d"),FMath::Abs(I*10)),Label.X,Label.Y,.54f);}
 }
}






