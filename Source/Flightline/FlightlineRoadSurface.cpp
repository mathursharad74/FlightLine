#include "FlightlineCloudScenery.h"
#include "FlightlineRoadSurface.h"
#include "FlightlineRegionalTerrain.h"
#include "ProceduralMeshComponent.h"
#include "GameFramework/Actor.h"
#include "Materials/MaterialInterface.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Dom/JsonObject.h"
#include "Serialization/JsonSerializer.h"
#include "Async/Async.h"
#include "HAL/PlatformTime.h"
namespace {
TSharedPtr<FJsonObject> RoadSurfaceJson(const FString& File){FString S;TSharedPtr<FJsonObject> O;if(FFileHelper::LoadFileToString(S,*File))FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(S),O);return O;}
FIntPoint RoadCell(const FVector2D& P){return FIntPoint(FMath::FloorToInt(P.X/25),FMath::FloorToInt(P.Y/25));}
FVector WorldRoad(const FVector& P){return FVector(P.Y*100,P.X*100,P.Z*100);}
struct FBridgeInfluence {FVector2D A,B;float H0=0,H1=0,Radius=15;bool Approach=false;};
FIntPoint BridgeCell(FVector2D P){return FIntPoint(FMath::FloorToInt(P.X/200),FMath::FloorToInt(P.Y/200));}
}
UFlightlineRoadSurface::UFlightlineRoadSurface(){PrimaryComponentTick.bCanEverTick=true;}
void UFlightlineRoadSurface::BeginPlay(){
 Super::BeginPlay();Root=FPaths::Combine(FPaths::ProjectDir(),TEXT("SceneryRuntime/Massachusetts/vectors"));
 if(auto* Region=GetOwner()->FindComponentByClass<UFlightlineRegionalTerrain>())if(Region->IsReady()){Root=FPaths::Combine(FPaths::ProjectDir(),TEXT("SceneryRuntime/Northeast/ma-vectors"));BridgeFile=Root/TEXT("bridges.json");}
 auto Index=RoadSurfaceJson(Root/TEXT("roads-index.json"));const TArray<TSharedPtr<FJsonValue>>* Rows=nullptr;
 if(Index.IsValid()&&Index->TryGetArrayField(TEXT("tiles"),Rows)&&Rows)for(auto V:*Rows){auto R=V->AsObject();FString File;const TArray<TSharedPtr<FJsonValue>>* XY=nullptr;if(R.IsValid()&&R->TryGetArrayField(TEXT("tile"),XY)&&XY&&XY->Num()==2&&R->TryGetStringField(TEXT("file"),File)&&FPaths::IsRelative(File)&&!File.Contains(TEXT("..")))Files.Add(FIntPoint(int32((*XY)[0]->AsNumber()),int32((*XY)[1]->AsNumber())),File);}
 Material=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Flightline/Materials/M_HighwayAsphalt.M_HighwayAsphalt"));
 StructureMaterial=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Flightline/Materials/M_BridgeStructure.M_BridgeStructure"));
 if(!Material||Files.IsEmpty()){UE_LOG(LogTemp,Warning,TEXT("Road source/material missing; ribbons hidden"));return;}bReady=true;
}
void UFlightlineRoadSurface::PrimeAt(float E,float N){if(!bReady||!GroundSampler||!FMath::IsFinite(E)||!FMath::IsFinite(N))return;Rebuild(FVector2D(E,N));if(Preparation.IsValid())Preparation.Wait();while(Preparation.IsValid()||bBuilding)PumpBuild(1000000,true);}
bool UFlightlineRoadSurface::TriangleHeight(const FVector2D& P,const FVector& A,const FVector& B,const FVector& C,float& H){FVector2D U(B.X-A.X,B.Y-A.Y),V(C.X-A.X,C.Y-A.Y),W(P.X-A.X,P.Y-A.Y);double D=U.X*V.Y-U.Y*V.X;if(FMath::Abs(D)<1e-9)return false;double S=(W.X*V.Y-W.Y*V.X)/D,T=(U.X*W.Y-U.Y*W.X)/D;if(S<-.000001||T<-.000001||S+T>1.000001)return false;double Z=A.Z+(B.Z-A.Z)*S+(C.Z-A.Z)*T;if(!FMath::IsFinite(Z))return false;H=Z;return true;}
bool UFlightlineRoadSurface::TrySurfaceHeight(float E,float N,float& H)const{if(!FMath::IsFinite(E)||!FMath::IsFinite(N))return false;FVector2D P(E,N);bool Found=false;float Best=-MAX_flt;if(auto Indices=Cells.Find(RoadCell(P)))for(int I:*Indices){const auto& Q=Quads[I];if(!Q.Bounds.IsInsideOrOn(P))continue;float Height;if(TriangleHeight(P,Q.P[0],Q.P[1],Q.P[2],Height)||TriangleHeight(P,Q.P[0],Q.P[2],Q.P[3],Height)){Best=FMath::Max(Best,Height);Found=true;}}if(Found)H=Best;return Found;}
UFlightlineRoadSurface::FPreparedPtr UFlightlineRoadSurface::Prepare(const TArray<FString>& Paths,FVector2D Center,const FString& Bridges){
 const double Start=FPlatformTime::Seconds();auto Result=MakeShared<FPrepared,ESPMode::ThreadSafe>();
 TArray<FBridgeInfluence> Influences;TMap<FIntPoint,TArray<int32>> BridgeGrid;
 auto AddInfluence=[&](FVector2D A,FVector2D B,float H0,float H1,float Radius,bool Approach){if((B-A).SizeSquared()<.01)return;int I=Influences.Add({A,B,H0,H1,Radius,Approach});auto Lo=BridgeCell(FVector2D(FMath::Min(A.X,B.X)-Radius,FMath::Min(A.Y,B.Y)-Radius));auto Hi=BridgeCell(FVector2D(FMath::Max(A.X,B.X)+Radius,FMath::Max(A.Y,B.Y)+Radius));for(int X=Lo.X;X<=Hi.X;++X)for(int Y=Lo.Y;Y<=Hi.Y;++Y)BridgeGrid.FindOrAdd({X,Y}).Add(I);};
 auto Beam=[&](FVector A,FVector B,float W,float D,FLinearColor Color){if(!A.ContainsNaN()&&!B.ContainsNaN()&&(B-A).SizeSquared()>.01)Result->Beams.Add({A,B,W,D,Color});};
 auto Catalog=RoadSurfaceJson(Bridges);const TArray<TSharedPtr<FJsonValue>>* Features=nullptr;
 if(Catalog.IsValid()&&Catalog->TryGetArrayField(TEXT("features"),Features)&&Features)for(auto V:*Features){
  auto O=V->AsObject();if(!O.IsValid())continue;TArray<FVector2D> P;for(auto Point:O->GetArrayField(TEXT("points"))){auto XY=Point->AsArray();if(XY.Num()==2)P.Add({XY[0]->AsNumber(),XY[1]->AsNumber()});}if(P.Num()<2)continue;
  FBox2D Bounds(ForceInit);for(auto Point:P)Bounds+=Point;if(!Bounds.ExpandBy(11000).IsInsideOrOn(Center))continue;
  const float Z=O->GetNumberField(TEXT("deck_m_navd88_inferred")),W=O->GetNumberField(TEXT("width_m")),Approach=O->GetNumberField(TEXT("approach_m"));if(!FMath::IsFinite(Z)||!FMath::IsFinite(W)||W<3||W>60||Z<-100||Z>2500)continue;
  ++Result->Bridges;const FString Kind=O->GetStringField(TEXT("kind"));const FVector2D T0=(P[1]-P[0]).GetSafeNormal(),T1=(P.Last()-P[P.Num()-2]).GetSafeNormal();
  AddInfluence(P[0]-T0*Approach,P[0],O->GetNumberField(TEXT("approach_start_height_m")),Z,W*.5+12,true);
  AddInfluence(P.Last(),P.Last()+T1*Approach,Z,O->GetNumberField(TEXT("approach_end_height_m")),W*.5+12,true);
  float Station=0;
  for(int I=1;I<P.Num();++I){FVector2D A=P[I-1],B=P[I],T=(B-A).GetSafeNormal(),Right(T.Y,-T.X);const float Length=(B-A).Size();AddInfluence(A,B,Z,Z,W*.5+12,false);
   auto Side=[&](FVector2D D){const FVector2D S=(T+D).GetSafeNormal();const FVector2D N(S.Y,-S.X);return N*FMath::Clamp(1./FMath::Max(.5,FVector2D::DotProduct(N,Right)),1.,2.);};
   const FVector2D N0=I>1?Side((A-P[I-2]).GetSafeNormal()):Right,N1=I+1<P.Num()?Side((P[I+1]-B).GetSafeNormal()):Right;
   const int Pieces=FMath::Max(1,FMath::CeilToInt(Length/10));
   for(int S=0;S<Pieces;++S){const double U=double(S)/Pieces,V1=double(S+1)/Pieces;FVector2D C0=FMath::Lerp(A,B,U),C1=FMath::Lerp(A,B,V1);if(((C0+C1)*.5-Center).SizeSquared()>FMath::Square(11000.))continue;FVector2D R0=S==0?N0:Right,R1=S==Pieces-1?N1:Right;
    FCandidate C;C.P[0]=C0-R0*W*.5;C.P[1]=C0+R0*W*.5;C.P[2]=C1+R1*W*.5;C.P[3]=C1-R1*W*.5;C.Tangent=T;C.Deck[0]=C.Deck[1]=Z+.24f;C.Structure=true;C.Pier=Kind!=TEXT("cable")&&FMath::FloorToInt((Station+U*Length)/40)!=FMath::FloorToInt((Station+V1*Length)/40);Result->Candidates.Add(C);
   }Station+=Length;
  }
  // Original landmark structures, aligned to the official source centerline.
  auto At=[&](float S){for(int I=1;I<P.Num();++I){float L=(P[I]-P[I-1]).Size();if(S<=L||I==P.Num()-1){FVector2D Q=FMath::Lerp(P[I-1],P[I],double(FMath::Clamp(S/L,0.f,1.f)));return FVector(Q.X,Q.Y,Z);}S-=L;}return FVector(P[0].X,P[0].Y,Z);};
  const FVector2D Axis=(P.Last()-P[0]).GetSafeNormal(),Side(Axis.Y,-Axis.X);const FVector Lateral(Side.X,Side.Y,0),Along(Axis.X,Axis.Y,0);
  if(Kind==TEXT("cable")){
   const float TowerStations[2]={FMath::Max(60.f,(Station-227.f)*.43f),FMath::Max(60.f,(Station-227.f)*.43f)+227.f};
   for(int Tower=0;Tower<2;++Tower){FVector C=At(TowerStations[Tower]);const float Height=Tower==0?74.f:82.f;const FLinearColor Concrete(.45,.45,.42);
    for(int Sgn:{-1,1}){Beam(C+Lateral*(Sgn*W*.43)-FVector(0,0,3),C+FVector(0,0,30),3.8,3.8,Concrete);}
    Beam(C+FVector(0,0,29),C+FVector(0,0,Height),3.1,3.1,Concrete);
    for(int Direction:{-1,1})for(int K=1;K<=12;++K){const float Span=Direction==(Tower==0?1:-1)?113.5f:(Tower==0?TowerStations[0]:Station-TowerStations[1]);const float Target=TowerStations[Tower]+Direction*Span*K/12;FVector Anchor=At(Target);
     for(int Sgn:{-1,1})Beam(C+FVector(0,0,Height-3-K*.65),Anchor+Lateral*(Sgn*W*.43)+FVector(0,0,.7),.28,.28,FLinearColor(.5,.5,.47));
    }
   }
  }else if(Kind==TEXT("truss")){
   const FLinearColor Steel(.035,.16,.12);const int Bays=FMath::Max(2,FMath::CeilToInt(Station/32));for(int I=0;I<Bays;++I){const float U=float(I)/Bays,V1=float(I+1)/Bays;FVector A=At(Station*U),B=At(Station*V1);const float H0=10+12*FMath::Sin(U*PI),H1=10+12*FMath::Sin(V1*PI);
    for(int Sgn:{-1,1}){FVector A0=A+Lateral*(Sgn*W*.5),B0=B+Lateral*(Sgn*W*.5),A1=A0+FVector(0,0,H0),B1=B0+FVector(0,0,H1);Beam(A0,A1,.65,.65,Steel);Beam(A1,B1,.75,.75,Steel);Beam(A0,B0,.75,.75,Steel);Beam(I%2?A0:A1,I%2?B1:B0,.5,.5,Steel);}
    Beam(A-Lateral*W*.5+FVector(0,0,H0),A+Lateral*W*.5+FVector(0,0,H0),.6,.6,Steel);
   }
  }
 }
 auto Profile=[&](FVector2D P,FVector2D Tangent,bool& Ramp){Ramp=false;float H=-MAX_flt;double Best=MAX_dbl;if(auto List=BridgeGrid.Find(BridgeCell(P)))for(int I:*List){const auto& B=Influences[I];const FVector2D D=B.B-B.A;if(FMath::Abs(FVector2D::DotProduct(D.GetSafeNormal(),Tangent))<.8)continue;const double T=FMath::Clamp(FVector2D::DotProduct(P-B.A,D)/D.SizeSquared(),0.,1.);const double Distance=(P-(B.A+D*T)).SizeSquared();if(Distance>FMath::Square(B.Radius)||Distance>=Best)continue;Best=Distance;Ramp=B.Approach;const double U=B.Approach?T*T*(3-2*T):T;H=FMath::Lerp(B.H0,B.H1,U)+.24;}return H;};
 struct FRoute{TArray<FVector2D> Points;float Width=7.2;double Distance=MAX_dbl;bool Major=false,Highway=false;};TArray<FRoute> Routes;TSet<FString> Seen;
 for(const FString& Path:Paths){auto Data=RoadSurfaceJson(Path);const TArray<TSharedPtr<FJsonValue>>* Rows=nullptr;if(!Data.IsValid()||!Data->TryGetArrayField(TEXT("roads"),Rows)||!Rows)continue;
  for(auto V:*Rows){auto R=V->AsObject();bool Eligible=false;double Operation=0,Facility=0,RoadClass=99;if(!R.IsValid()||!R->TryGetBoolField(TEXT("traffic_eligible"),Eligible)||!R->TryGetNumberField(TEXT("operation"),Operation)||(Operation!=1&&Operation!=2))continue;R->TryGetNumberField(TEXT("class"),RoadClass);R->TryGetNumberField(TEXT("facility"),Facility);if(Facility==3||Facility==4||RoadClass>=8)continue;if(!Eligible&&RoadClass>4&&Facility!=11&&Facility!=12)continue;
   FString Key=FString::Printf(TEXT("%.0f:%.0f"),R->GetNumberField(TEXT("id")),R->GetNumberField(TEXT("part")));if(Seen.Contains(Key))continue;Seen.Add(Key);FRoute Route;double Speed=0;R->TryGetNumberField(TEXT("speed_mps"),Speed);Route.Highway=RoadClass<=2;Route.Major=Route.Highway||Speed>=22;
   double Lanes=0,Opposite=0;R->TryGetNumberField(TEXT("lanes"),Lanes);R->TryGetNumberField(TEXT("opposite_lanes"),Opposite);double Total=Operation==1?Lanes:Lanes+Opposite;if(Total>=1&&Total<=12)Route.Width=FMath::Clamp(float(Total*3.3+1),4.3f,40.f);
   double Length=0;for(auto Vp:R->GetArrayField(TEXT("points"))){auto XY=Vp->AsArray();if(XY.Num()!=2)continue;FVector2D Q(XY[0]->AsNumber(),XY[1]->AsNumber());if(Q.ContainsNaN())continue;if(Route.Points.Num()){auto A=Route.Points.Last(),D=Q-A;if(D.SizeSquared()<.01)continue;Length+=D.Size();double T=FMath::Clamp(FVector2D::DotProduct(Center-A,D)/D.SizeSquared(),0.,1.);Route.Distance=FMath::Min(Route.Distance,(A+D*T-Center).SizeSquared());}Route.Points.Add(Q);}
   if(Length>=5&&Route.Distance<=FMath::Square(Route.Major?10000.:3500.))Routes.Add(MoveTemp(Route));
  }
 }
 Routes.Sort([](const FRoute& A,const FRoute& B){return A.Highway!=B.Highway?A.Highway:A.Major!=B.Major?A.Major:A.Distance<B.Distance;});
 for(const auto& Route:Routes){double RouteLength=0;for(int I=1;I<Route.Points.Num();++I)RouteLength+=(Route.Points[I]-Route.Points[I-1]).Size();const float Step=Route.Major?(Route.Distance<25000000.?6.f:12.f):6.f;
  // Choose a complete-route resolution before generating. Never truncate a road midway.
  const int Estimate=FMath::CeilToInt(RouteLength/Step)+Route.Points.Num();if(Result->Candidates.Num()+Estimate>240000&&!Route.Highway)continue;++Result->Routes;double Station=0;
  for(int I=1;I<Route.Points.Num();++I){FVector2D A=Route.Points[I-1],B=Route.Points[I],T=(B-A).GetSafeNormal(),Right(T.Y,-T.X);auto Join=[&](FVector2D D){auto S=(T+D).GetSafeNormal();FVector2D N(S.Y,-S.X);return N*FMath::Clamp(1./FMath::Max(.5,FVector2D::DotProduct(N,Right)),1.,2.);};FVector2D N0=I>1?Join((A-Route.Points[I-2]).GetSafeNormal()):Right,N1=I+1<Route.Points.Num()?Join((Route.Points[I+1]-B).GetSafeNormal()):Right;
   const float Length=(B-A).Size();const int Pieces=FMath::Max(1,FMath::CeilToInt(Length/Step));
   for(int S=0;S<Pieces;++S){const double U=double(S)/Pieces,V1=double(S+1)/Pieces;FVector2D P0=FMath::Lerp(A,B,U),P1=FMath::Lerp(A,B,V1);if(((P0+P1)*.5-Center).SizeSquared()>FMath::Square(Route.Major?10000.:3500.))continue;FVector2D R0=S==0?N0:Right,R1=S==Pieces-1?N1:Right;FCandidate C;C.P[0]=P0-R0*Route.Width*.5;C.P[1]=P0+R0*Route.Width*.5;C.P[2]=P1+R1*Route.Width*.5;C.P[3]=P1-R1*Route.Width*.5;C.Tangent=T;bool Ramp0=false,Ramp1=false;C.Deck[0]=Profile(P0,T,Ramp0);C.Deck[1]=Profile(P1,T,Ramp1);C.Ramp=Ramp0&&Ramp1;C.Pier=C.Ramp&&FMath::FloorToInt((Station+U*Length)/40)!=FMath::FloorToInt((Station+V1*Length)/40);for(int J=0;J<4;++J)C.UV[J]={J==0||J==3?0:Route.Width/4,(Station+(S+(J>=2?1:0))*Length/Pieces)/4};Result->Candidates.Add(C);}
   Station+=Length;
  }
 }
 Result->Milliseconds=(FPlatformTime::Seconds()-Start)*1000;return Result;
}
void UFlightlineRoadSurface::Rebuild(const FVector2D& Center){if(Preparation.IsValid()||bBuilding)return;TArray<FString> Paths;FIntPoint Tile(FMath::FloorToInt(Center.X/10000),FMath::FloorToInt(Center.Y/10000));for(int X=-1;X<=1;++X)for(int Y=-1;Y<=1;++Y)if(auto File=Files.Find(Tile+FIntPoint(X,Y)))Paths.Add(Root/(*File));TArray<FString> CloudFiles=Paths;CloudFiles.Add(BridgeFile);if(!FlightlineCloud::Ready(CloudFiles))return;BuildCenter=Center;
 // Warm each new mesh proxy incrementally. A single masked material switch reveals
 // the finished generation without recreating hundreds of GPU vertex buffers.
 if(Material){BuildingRoadMaterial=UMaterialInstanceDynamic::Create(Material,this);BuildingRoadMaterial->SetScalarParameterValue(TEXT("RoadVisible"),0);}
 if(StructureMaterial){BuildingStructureMaterial=UMaterialInstanceDynamic::Create(StructureMaterial,this);BuildingStructureMaterial->SetScalarParameterValue(TEXT("RoadVisible"),0);}
 FString Catalog=BridgeFile;auto CloudPendingLease=FlightlineCloud::Pin(CloudFiles);Preparation=Async(EAsyncExecution::ThreadPool,[Paths=MoveTemp(Paths),Center,Catalog,CloudPendingLease](){TArray<FString> CloudFiles=Paths;CloudFiles.Add(Catalog);auto CloudLease=FlightlineCloud::Pin(CloudFiles);return Prepare(Paths,Center,Catalog);});}
// Both vertices of each station share a deterministic cross-road height. Slopes
// no longer discard a whole strip; dense stations and a conservative cover prevent burial.
bool UFlightlineRoadSurface::BuildQuad(const FCandidate& C,FQuad& Q)const{
 Q.Bounds=FBox2D(ForceInit);for(int End=0;End<2;++End){const int A=End?3:0,B=End?2:1;float H=C.Deck[End];if(!C.Structure){float L,R,M;const FVector2D Mid=(C.P[A]+C.P[B])*.5;const bool Have=GroundSampler&&GroundSampler(C.P[A].X,C.P[A].Y,L)&&GroundSampler(C.P[B].X,C.P[B].Y,R)&&GroundSampler(Mid.X,Mid.Y,M)&&FMath::IsFinite(L)&&FMath::IsFinite(R)&&FMath::IsFinite(M);if(!Have){if(H<-10000)return false;}else {const float Ground=FMath::Max3(L,R,M);if(Ground<=.05&&H<-10000)return false;H=FMath::Max(H,Ground+.24f);}}
  if(!FMath::IsFinite(H)||H<-10000)return false;Q.P[A]=FVector(C.P[A].X,C.P[A].Y,H);Q.P[B]=FVector(C.P[B].X,C.P[B].Y,H);Q.Bounds+=C.P[A];Q.Bounds+=C.P[B];}return true;
}
void UFlightlineRoadSurface::AppendBeam(const FBeam& B){
 FVector A=WorldRoad(B.A),Z=WorldRoad(B.B)-A;const float Length=Z.Size();if(Length<.1)return;Z/=Length;FVector U=FVector::CrossProduct(Z,FMath::Abs(Z.Z)>.9?FVector::ForwardVector:FVector::UpVector).GetSafeNormal()*B.Width*50;FVector V=FVector::CrossProduct(Z,U.GetSafeNormal())*B.Depth*50;FVector End=WorldRoad(B.B),P[8]={A-U-V,A+U-V,A+U+V,A-U+V,End-U-V,End+U-V,End+U+V,End-U+V};
 const int Faces[6][4]={{0,1,2,3},{4,7,6,5},{0,4,5,1},{1,5,6,2},{2,6,7,3},{3,7,4,0}};const FVector Center=(A+End)*.5;
 for(auto& Face:Faces){FVector Q[4]={P[Face[0]],P[Face[1]],P[Face[2]],P[Face[3]]};FVector N=FVector::CrossProduct(Q[2]-Q[0],Q[1]-Q[0]).GetSafeNormal();if(FVector::DotProduct(N,(Q[0]+Q[1]+Q[2]+Q[3])*.25-Center)<0){Swap(Q[1],Q[3]);N=-N;}int Base=StructureVertices.Num();for(int I=0;I<4;++I){StructureVertices.Add(Q[I]);StructureNormals.Add(N);StructureUV.Add({I==0||I==3?0.:1.,I<2?0.:1.});StructureColors.Add(B.Color);}StructureIndices.Append({Base,Base+1,Base+2,Base,Base+2,Base+3});}
}
void UFlightlineRoadSurface::CommitChunk(bool Priming){
 if(ChunkIndices.IsEmpty()&&StructureIndices.IsEmpty())return;const double Start=FPlatformTime::Seconds();auto* Chunk=NewObject<UProceduralMeshComponent>(GetOwner());Chunk->SetAbsolute(true,true,true);Chunk->SetWorldTransform(FTransform::Identity);Chunk->SetMobility(EComponentMobility::Movable);Chunk->SetCollisionEnabled(ECollisionEnabled::NoCollision);Chunk->SetCastShadow(false);Chunk->SetVisibleInRayTracing(false);Chunk->SetMaterial(0,BuildingRoadMaterial?static_cast<UMaterialInterface*>(BuildingRoadMaterial):Material);Chunk->SetMaterial(1,BuildingStructureMaterial?static_cast<UMaterialInterface*>(BuildingStructureMaterial):StructureMaterial?StructureMaterial:Material);
 TArray<FProcMeshTangent> Tangents;for(auto T:ChunkTangents)Tangents.Add(FProcMeshTangent(T,false));if(ChunkIndices.Num())Chunk->CreateMeshSection_LinearColor(0,ChunkVertices,ChunkIndices,ChunkNormals,ChunkUV,TArray<FLinearColor>(),Tangents,false);if(StructureIndices.Num())Chunk->CreateMeshSection_LinearColor(1,StructureVertices,StructureIndices,StructureNormals,StructureUV,StructureColors,TArray<FProcMeshTangent>(),false);
 GetOwner()->AddInstanceComponent(Chunk);Chunk->SetVisibility(BuildingRoadMaterial!=nullptr);Chunk->RegisterComponent();BuildingMeshes.Add(Chunk);ChunkVertices.Reset();ChunkIndices.Reset();ChunkNormals.Reset();ChunkUV.Reset();ChunkTangents.Reset();StructureVertices.Reset();StructureNormals.Reset();StructureUV.Reset();StructureIndices.Reset();StructureColors.Reset();if(!Priming)MaxCommitMs=FMath::Max(MaxCommitMs,(FPlatformTime::Seconds()-Start)*1000);
}
void UFlightlineRoadSurface::PumpBuild(double BudgetMs,bool Priming){
 const double Start=FPlatformTime::Seconds(),Deadline=Start+BudgetMs/1000;if(RetiringMeshes.Num()){RetiringMeshes.Last()->DestroyComponent();RetiringMeshes.Pop();}
 if(Preparation.IsValid()&&Preparation.IsReady()){Prepared=Preparation.Get();Preparation=TFuture<FPreparedPtr>();CandidateIndex=BeamIndex=0;BuildingQuads.Reset();BuildingCells.Reset();bBuilding=true;LastPreparationMs=Prepared->Milliseconds;}
 if(bBuilding&&Prepared){while(CandidateIndex<Prepared->Candidates.Num()&&FPlatformTime::Seconds()<Deadline){const auto& C=Prepared->Candidates[CandidateIndex++];FQuad Q;if(!BuildQuad(C,Q))continue;
   const int Index=BuildingQuads.Add(Q);auto Min=RoadCell(Q.Bounds.Min),Max=RoadCell(Q.Bounds.Max);for(int X=Min.X;X<=Max.X;++X)for(int Y=Min.Y;Y<=Max.Y;++Y)BuildingCells.FindOrAdd({X,Y}).Add(Index);
   const int Base=ChunkVertices.Num();for(int J=0;J<4;++J){ChunkVertices.Add(WorldRoad(Q.P[J]));ChunkNormals.Add(FVector::UpVector);ChunkTangents.Add(FVector(C.Tangent.Y,C.Tangent.X,0));ChunkUV.Add(C.UV[J]);}ChunkIndices.Append({Base,Base+1,Base+2,Base,Base+2,Base+3});
   if(C.Structure||C.Ramp){const FVector A=(Q.P[0]+Q.P[1])*.5,B=(Q.P[2]+Q.P[3])*.5;const float W=(Q.P[1]-Q.P[0]).Size();const FLinearColor Concrete(.31,.32,.30);AppendBeam({A-FVector(0,0,.85),B-FVector(0,0,.85),W,1.5,Concrete});AppendBeam({Q.P[0]+FVector(0,0,.55),Q.P[3]+FVector(0,0,.55),.42,1.1,Concrete});AppendBeam({Q.P[1]+FVector(0,0,.55),Q.P[2]+FVector(0,0,.55),.42,1.1,Concrete});
    if(C.Pier){const FVector Mid=(A+B)*.5;float H=0;if(GroundSampler&&GroundSampler(Mid.X,Mid.Y,H)&&FMath::IsFinite(H)&&Mid.Z-H>2.5)AppendBeam({FVector(Mid.X,Mid.Y,FMath::Min(H,-2.f)),Mid-FVector(0,0,1.6),FMath::Min(W*.35f,5.f),2.2,Concrete});}
   }
   if(ChunkVertices.Num()+StructureVertices.Num()>=4096){CommitChunk(Priming);if(!Priming)break;}
  }
  if(CandidateIndex>=Prepared->Candidates.Num())while(BeamIndex<Prepared->Beams.Num()&&FPlatformTime::Seconds()<Deadline){AppendBeam(Prepared->Beams[BeamIndex++]);if(StructureVertices.Num()>=4096){CommitChunk(Priming);if(!Priming)break;}}
  if(CandidateIndex>=Prepared->Candidates.Num()&&BeamIndex>=Prepared->Beams.Num()){
   CommitChunk(Priming);auto Retired=MakeShared<FRetiredData,ESPMode::ThreadSafe>();Retired->Quads=MoveTemp(Quads);Retired->Cells=MoveTemp(Cells);Quads=MoveTemp(BuildingQuads);Cells=MoveTemp(BuildingCells);if(ActiveRoadMaterial)ActiveRoadMaterial->SetScalarParameterValue(TEXT("RoadVisible"),0);else for(auto* Old:Meshes)if(Old)Old->SetVisibility(false);
   if(ActiveStructureMaterial)ActiveStructureMaterial->SetScalarParameterValue(TEXT("RoadVisible"),0);
   if(BuildingRoadMaterial)BuildingRoadMaterial->SetScalarParameterValue(TEXT("RoadVisible"),1);else for(auto* New:BuildingMeshes)if(New)New->SetVisibility(true);
   if(BuildingStructureMaterial)BuildingStructureMaterial->SetScalarParameterValue(TEXT("RoadVisible"),1);
   ActiveRoadMaterial=BuildingRoadMaterial;ActiveStructureMaterial=BuildingStructureMaterial;BuildingRoadMaterial=nullptr;BuildingStructureMaterial=nullptr;RetiringMeshes.Append(Meshes);Meshes=MoveTemp(BuildingMeshes);const int Bridges=Prepared->Bridges,Routes=Prepared->Routes;auto OldPrepared=MoveTemp(Prepared);Async(EAsyncExecution::ThreadPool,[Retired=MoveTemp(Retired),OldPrepared=MoveTemp(OldPrepared)](){});bBuilding=false;LastCenter=BuildCenter;++RefreshCount;UE_LOG(LogTemp,Log,TEXT("ROAD_WORK refresh=%d quads=%d routes=%d bridges=%d prepare_ms=%.3f max_slice_ms=%.3f max_commit_ms=%.3f"),RefreshCount,Quads.Num(),Routes,Bridges,LastPreparationMs,MaxWorkSliceMs,MaxCommitMs);
  }
 }
 if(!Priming)MaxWorkSliceMs=FMath::Max(MaxWorkSliceMs,(FPlatformTime::Seconds()-Start)*1000);
}
void UFlightlineRoadSurface::TickComponent(float Dt,ELevelTick Type,FActorComponentTickFunction* Function){Super::TickComponent(Dt,Type,Function);if(!bReady||!GroundSampler)return;PumpBuild(.5);Age+=Dt;if(Age<3)return;Age=0;FVector P=GetOwner()->GetActorLocation();FVector2D Center(P.Y/100,P.X/100);bool TerrainStable=true;if(auto* Region=GetOwner()->FindComponentByClass<UFlightlineRegionalTerrain>())if(Region->IsReady()){const int32 Count=Region->ActiveCount();if(Count!=LastTerrainCount){LastTerrainCount=Count;bTerrainRefreshPending=true;TerrainStable=false;}}if((Center-LastCenter).SizeSquared()>500.*500.||(bTerrainRefreshPending&&TerrainStable)){if(!Preparation.IsValid()&&!bBuilding){Rebuild(Center);bTerrainRefreshPending=false;}}}
#if WITH_DEV_AUTOMATION_TESTS
#include "Misc/AutomationTest.h"
#include "Engine/World.h"
#include "Engine/Engine.h"
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FFlightlineRoadSurfaceContact,TEXT("Flightline.Scenery.RoadSurfaceContact"),EAutomationTestFlags::EditorContext|EAutomationTestFlags::EngineFilter)
bool FFlightlineRoadSurfaceContact::RunTest(const FString&){auto* Surface=NewObject<UFlightlineRoadSurface>();UFlightlineRoadSurface::FQuad Q;Q.P[0]=FVector(-3,0,10.08);Q.P[1]=FVector(3,0,10.08);Q.P[2]=FVector(3,100,20.08);Q.P[3]=FVector(-3,100,20.08);Q.Bounds=FBox2D(FVector2D(-3,0),FVector2D(3,100));Surface->Quads.Add(Q);Surface->Cells.Add(FIntPoint(0,2),{0});float H=777;TestTrue(TEXT("Vehicle queries actual rendered road triangle"),Surface->TrySurfaceHeight(1.55,50,H));TestTrue(TEXT("Sloping asphalt interpolation includes 8cm surface lift"),FMath::IsNearlyEqual(H,15.08f,.001f));TestFalse(TEXT("Outside mapped strip hides car rather than placing it on blurred aerial"),Surface->TrySurfaceHeight(4,50,H));TestTrue(TEXT("Failure preserves last height"),FMath::IsNearlyEqual(H,15.08f,.001f));
 const FString Fixture=FPaths::Combine(FPaths::ProjectSavedDir(),TEXT("road-visibility-fixture.json"));
 FFileHelper::SaveStringToFile(TEXT(R"({"roads":[{"traffic_eligible":false,"class":1,"operation":1,"facility":1,"id":1,"part":0,"lanes":2,"opposite_lanes":0,"points":[[5000,-300],[5000,300]]},{"traffic_eligible":true,"operation":1,"facility":3,"id":2,"part":0,"points":[[6000,-300],[6000,300]]}]})"),*Fixture);
 auto Far=UFlightlineRoadSurface::Prepare({Fixture},FVector2D::ZeroVector);TestTrue(TEXT("Mapped highway remains visible independently of car-route eligibility beyond3500m"),Far->Candidates.Num()>0);TestTrue(TEXT("Major-road sampling bounded to12m"),Far->Candidates.Num()<=50);for(const auto& C:Far->Candidates)TestTrue(TEXT("Unsupported bridge remains excluded"),C.P[0].X<5500);
 auto Options=UWorld::InitializationValues().AllowAudioPlayback(false).CreatePhysicsScene(false).CreateNavigation(false).CreateAISystem(false);
 auto* W=UWorld::CreateWorld(EWorldType::Game,false,NAME_None,nullptr,true,ERHIFeatureLevel::Num,&Options);GEngine->CreateNewWorldContext(EWorldType::Game).SetCurrentWorld(W);auto* A=W->SpawnActor<AActor>();auto* R=NewObject<UFlightlineRoadSurface>(A);
 auto* Old=NewObject<UProceduralMeshComponent>(A);Old->RegisterComponent();R->Meshes.Add(Old);
 R->ChunkVertices={FVector(0,0,0),FVector(0,100,0),FVector(100,100,0),FVector(100,0,0)};R->ChunkNormals.Init(FVector::UpVector,4);R->ChunkTangents.Init(FVector::RightVector,4);R->ChunkUV={FVector2D(0,0),FVector2D(1,0),FVector2D(1,1),FVector2D(0,1)};R->ChunkIndices={0,1,2,0,2,3};R->CommitChunk(true);
 TestTrue(TEXT("Old roads remain visible while replacement prepares"),Old->IsVisible());TestEqual(TEXT("Replacement staged"),R->BuildingMeshes.Num(),1);if(R->BuildingMeshes.Num())TestFalse(TEXT("Staged coplanar road never renders over old surface"),R->BuildingMeshes[0]->IsVisible());
 R->Prepared=MakeShared<UFlightlineRoadSurface::FPrepared,ESPMode::ThreadSafe>();R->bBuilding=true;R->PumpBuild(1000,true);
 TestFalse(TEXT("Retired roads hidden on publish"),Old->IsVisible());if(R->Meshes.Num())TestTrue(TEXT("Published replacement is visible"),R->Meshes[0]->IsVisible());GEngine->DestroyWorldContext(W);W->DestroyWorld(false);
return true;}
#endif


#if WITH_DEV_AUTOMATION_TESTS
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FFlightlineBridgeContinuity,TEXT("Flightline.Scenery.BridgeAndRoadContinuity"),EAutomationTestFlags::EditorContext|EAutomationTestFlags::EngineFilter)
bool FFlightlineBridgeContinuity::RunTest(const FString&){
 auto* R=NewObject<UFlightlineRoadSurface>();R->SetGroundSampler([](float E,float N,float& H){H=10+N*.3f+FMath::Max(0.f,2-FMath::Abs(E));return true;});
 UFlightlineRoadSurface::FCandidate A,B;A.P[0]={-4,0};A.P[1]={4,0};A.P[2]={4,6};A.P[3]={-4,6};B.P[0]=A.P[3];B.P[1]=A.P[2];B.P[2]={4,12};B.P[3]={-4,12};UFlightlineRoadSurface::FQuad QA,QB;
 TestTrue(TEXT("30percent grade no longer drops entire6m segment"),R->BuildQuad(A,QA));TestTrue(TEXT("Next slope strip exists"),R->BuildQuad(B,QB));TestTrue(TEXT("Cross-section shared positions/heights exactly meet"),QA.P[3].Equals(QB.P[0],.000001)&&QA.P[2].Equals(QB.P[1],.000001));TestTrue(TEXT("Cross-road center crest is covered"),QA.P[0].Z>=12.23);
 R->SetGroundSampler([](float,float,float& H){H=0;return true;});A.Structure=true;A.Deck[0]=A.Deck[1]=12.24f;TestTrue(TEXT("Measured alignment deck remains above water"),R->BuildQuad(A,QA));TestTrue(TEXT("Deck elevation independent of water ground"),FMath::IsNearlyEqual(float(QA.P[0].Z),12.24f));
 A.Structure=false;A.Deck[0]=A.Deck[1]=-MAX_flt;TestFalse(TEXT("Unmapped surface road cannot become river causeway"),R->BuildQuad(A,QA));
 const FString Root=FPaths::ProjectSavedDir();const FString Road=Root/TEXT("bridge-road-test.json"),Bridge=Root/TEXT("bridge-catalog-test.json");
 FFileHelper::SaveStringToFile(TEXT(R"({"roads":[{"traffic_eligible":false,"class":1,"operation":1,"facility":1,"id":1,"part":0,"lanes":2,"points":[[-150,0],[150,0]]},{"traffic_eligible":true,"class":1,"operation":1,"facility":1,"id":2,"part":0,"lanes":2,"points":[[150,0],[162,0]]},{"traffic_eligible":true,"class":1,"operation":1,"facility":3,"id":3,"part":0,"points":[[500,0],[600,0]]}]})"),*Road);
 FFileHelper::SaveStringToFile(TEXT(R"({"features":[{"kind":"girder","points":[[-50,0],[50,0]],"deck_m_navd88_inferred":12,"width_m":10,"approach_m":100,"approach_start_height_m":0,"approach_end_height_m":0}]})"),*Bridge);
 auto D=UFlightlineRoadSurface::Prepare({Road},FVector2D::ZeroVector,Bridge);TestEqual(TEXT("Mapped bridge prepared"),D->Bridges,1);TestEqual(TEXT("Short12m connector retained; tunnel omitted"),D->Routes,2);
 int Decks=0,Ramps=0,Piers=0,Connector=0;for(const auto& C:D->Candidates){Decks+=C.Structure;Ramps+=C.Ramp;Piers+=C.Pier;if(C.P[0].X>=149&&C.P[0].X<170)++Connector;TestTrue(TEXT("No tunnel ribbon invented"),C.P[0].X<200);if(C.Structure)TestTrue(TEXT("Bridge deck never depends on dry terrain"),C.Deck[0]>12);}
 TestTrue(TEXT("Deck strips, supports and smooth approaches prepared"),Decks>0&&Piers>0&&Ramps>0);TestTrue(TEXT("Connector candidate joins previous endpoint"),Connector>0);
 R->AppendBeam({FVector(0,0,-2),FVector(0,0,10),2,2,FLinearColor(.3f,.3f,.3f)});TestEqual(TEXT("Closed sixface pier"),R->StructureIndices.Num(),36);
 for(int I=0;I<R->StructureIndices.Num();I+=3){int A1=R->StructureIndices[I],B1=R->StructureIndices[I+1],C1=R->StructureIndices[I+2];auto N=FVector::CrossProduct(R->StructureVertices[C1]-R->StructureVertices[A1],R->StructureVertices[B1]-R->StructureVertices[A1]).GetSafeNormal();TestTrue(TEXT("Bridge face winding agrees with outward normal"),FVector::DotProduct(N,R->StructureNormals[A1])>.99);TestFalse(TEXT("No nonfinite structural vertex"),R->StructureVertices[A1].ContainsNaN());}
 // Production publish switches material masks while retaining warmed proxy visibility.
 auto* RoadMat=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Flightline/Materials/M_HighwayAsphalt.M_HighwayAsphalt"));auto* StructureMat=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Flightline/Materials/M_BridgeStructure.M_BridgeStructure"));
 if(TestNotNull(TEXT("Actual road generation mask material exists"),RoadMat)&&TestNotNull(TEXT("Actual bridge generation mask material exists"),StructureMat)){
  TestEqual(TEXT("Road has binary generation mask"),RoadMat->GetBlendMode(),BLEND_Masked);TestEqual(TEXT("Structure has binary generation mask"),StructureMat->GetBlendMode(),BLEND_Masked);
  auto Options=UWorld::InitializationValues().AllowAudioPlayback(false).CreatePhysicsScene(false).CreateNavigation(false).CreateAISystem(false);auto* W=UWorld::CreateWorld(EWorldType::Game,false,NAME_None,nullptr,true,ERHIFeatureLevel::Num,&Options);GEngine->CreateNewWorldContext(EWorldType::Game).SetCurrentWorld(W);auto* Actor=W->SpawnActor<AActor>();auto* S=NewObject<UFlightlineRoadSurface>(Actor);
  S->Material=RoadMat;S->StructureMaterial=StructureMat;S->ActiveRoadMaterial=UMaterialInstanceDynamic::Create(RoadMat,S);auto* OldMaterial=S->ActiveRoadMaterial;OldMaterial->SetScalarParameterValue(TEXT("RoadVisible"),1);S->BuildingRoadMaterial=UMaterialInstanceDynamic::Create(RoadMat,S);S->BuildingRoadMaterial->SetScalarParameterValue(TEXT("RoadVisible"),0);S->BuildingStructureMaterial=UMaterialInstanceDynamic::Create(StructureMat,S);S->BuildingStructureMaterial->SetScalarParameterValue(TEXT("RoadVisible"),0);
  auto* Old=NewObject<UProceduralMeshComponent>(Actor);Old->SetMaterial(0,OldMaterial);Old->RegisterComponent();S->Meshes.Add(Old);S->AppendBeam({FVector(0,0,0),FVector(0,0,5),1,1,FLinearColor(.3f,.3f,.3f)});S->CommitChunk(true);
  TestTrue(TEXT("New proxy warmed while old remains visible"),Old->IsVisible()&&S->BuildingMeshes.Num()==1&&S->BuildingMeshes[0]->IsVisible());float Value=-1;TestTrue(TEXT("New binary mask is actually zero"),S->BuildingRoadMaterial->GetScalarParameterValue(FMaterialParameterInfo(TEXT("RoadVisible")),Value)&&Value==0);
  S->Prepared=MakeShared<UFlightlineRoadSurface::FPrepared,ESPMode::ThreadSafe>();S->bBuilding=true;S->PumpBuild(1000,true);
  TestTrue(TEXT("Old geometry hidden by uniform without proxy visibility rebuild"),Old->IsVisible()&&OldMaterial->GetScalarParameterValue(FMaterialParameterInfo(TEXT("RoadVisible")),Value)&&Value==0);TestTrue(TEXT("New generation atomically revealed"),S->ActiveRoadMaterial->GetScalarParameterValue(FMaterialParameterInfo(TEXT("RoadVisible")),Value)&&Value==1);TestTrue(TEXT("Concrete/steel follows same atomic reveal"),S->ActiveStructureMaterial->GetScalarParameterValue(FMaterialParameterInfo(TEXT("RoadVisible")),Value)&&Value==1);GEngine->DestroyWorldContext(W);W->DestroyWorld(false);
 }
 return true;
}
#endif
