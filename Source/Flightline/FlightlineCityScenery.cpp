#include "FlightlineCloudScenery.h"
#include "FlightlineCityScenery.h"
#include "FlightlineRegionalTerrain.h"
#include "FlightlineTerrainScenery.h"
#include "FlightlineGeodesy.h"
#include "RHI.h"
#include "FlightlineAirports.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "ProceduralMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Materials/MaterialInterface.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "HAL/FileManager.h"
#include "Serialization/JsonSerializer.h"
#include "Async/Async.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "GameFramework/PlayerController.h"
#include "UnrealClient.h"
#include "Engine/Engine.h"
namespace {
TSharedPtr<FJsonObject> CityJSON(const FString& File){FString S;TSharedPtr<FJsonObject> O;if(FFileHelper::LoadFileToString(S,*File))FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(S),O);return O;}
struct FCityReader {const uint8* P;const uint8* End;bool Valid=true;template<class T>T Get(){T V{};if(P+sizeof(T)>End){Valid=false;return V;}FMemory::Memcpy(&V,P,sizeof(T));P+=sizeof(T);return V;}};
// Linear multipliers over existing textured materials. No extra material slots/draws.
// Stateless ID selection is identical for instanced, polygon and distant LOD paths.
uint64 CityColorHash(uint64 Id){Id^=Id>>30;Id*=0xbf58476d1ce4e5b9ULL;Id^=Id>>27;Id*=0x94d049bb133111ebULL;return Id^(Id>>31);}
FLinearColor CityFacadeTint(uint64 Id,uint8 Material,float Height,float Area){
 const uint64 H=CityColorHash(Id);const float Variation=.94f+.12f*float((H>>24)&255)/255.f;
 static const FLinearColor Brick[]={
  {1.45f,.80f,.62f,1},{1.22f,.62f,.48f,1},{1.65f,1.22f,.83f,1},{.82f,.72f,.67f,1},
  {1.65f,1.56f,1.25f,1},{1.15f,.92f,.81f,1},{1.48f,.99f,.76f,1},{1.04f,.69f,.56f,1}};
 static const FLinearColor Masonry[]={
  {1.55f,1.45f,1.21f,1},{1.85f,1.86f,1.82f,1},{1.22f,1.30f,1.43f,1},{1.43f,1.17f,.85f,1},
  {1.48f,.94f,.73f,1},{1.12f,1.28f,1.17f,1},{1.66f,1.55f,1.36f,1},{1.01f,1.10f,1.21f,1}};
 static const FLinearColor Siding[]={
  {2.05f,2.05f,1.92f,1},{1.87f,1.68f,1.23f,1},{.78f,1.20f,1.68f,1},{.96f,1.42f,1.13f,1},
  {1.68f,.84f,.65f,1},{1.46f,1.38f,1.24f,1},{1.19f,1.40f,1.64f,1},{1.76f,1.39f,1.08f,1}};
 static const FLinearColor Glass[]={
  {.88f,1.25f,1.68f,1},{.72f,1.43f,1.25f,1},{1.55f,1.23f,.87f,1},{1.50f,1.63f,1.76f,1},
  {.72f,1.04f,1.44f,1},{.82f,1.18f,1.13f,1},{1.28f,1.39f,1.52f,1},{1.09f,1.20f,1.34f,1}};
 const int Index=H&7;FLinearColor C=Material==0?Brick[Index]:Material==2?Glass[Index]:(Height<15&&Area<500?Siding[Index]:Masonry[Index]);
 C.R*=Variation/3.f;C.G*=Variation/3.f;C.B*=Variation/3.f;return C.ToFColor(false).ReinterpretAsLinear();
}
FLinearColor CityRoofTint(uint64 Id){
 static const FLinearColor Roof[]={
  {.62f,.66f,.71f,1},{1.18f,1.31f,1.48f,1},{1.70f,1.12f,.77f,1},{2.70f,1.22f,.69f,1},
  {1.03f,1.12f,1.25f,1},{1.48f,1.35f,1.10f,1},{.84f,1.17f,1.11f,1},{1.85f,1.82f,1.67f,1}};
 FLinearColor C=Roof[CityColorHash(Id^0x9e3779b97f4a7c15ULL)&7];C.R/=3;C.G/=3;C.B/=3;return C.ToFColor(false).ReinterpretAsLinear();
}
FString CityMatch(FString S){return S.ToLower().Replace(TEXT(" "),TEXT("")).Replace(TEXT("-"),TEXT("")).Replace(TEXT("'"),TEXT(""));}
}
UFlightlineCityScenery::UFlightlineCityScenery(){PrimaryComponentTick.bCanEverTick=true;}
bool UFlightlineCityScenery::IsReady(){
 if(Attempted)return Ready;Attempted=true;const FString Root=FPaths::ProjectDir()/TEXT("SceneryRuntime/RegionalCities");auto Index=CityJSON(Root/TEXT("index.json"));if(!Index.IsValid())return false;bool Complete=false;if(!Index->TryGetBoolField(TEXT("complete_acquisition"),Complete)||!Complete||Index->GetIntegerField(TEXT("schema"))!=2)return false;
 const TArray<TSharedPtr<FJsonValue>>* Rows=nullptr;if(!Index->TryGetArrayField(TEXT("tiles"),Rows))return false;
 for(auto V:*Rows){auto O=V->AsObject();if(!O.IsValid())continue;auto K=O->GetArrayField(TEXT("key"));FString File=O->GetStringField(TEXT("file"));if(K.Num()!=2||!FPaths::IsRelative(File)||File.Contains(TEXT(".."))||File.Contains(TEXT(":")))continue;FEntry E;E.Key={int32(K[0]->AsNumber()),int32(K[1]->AsNumber())};E.File=Root/File;E.Count=O->GetIntegerField(TEXT("buildings"));E.MaxHeight=O->GetNumberField(TEXT("max_height_m"));if(E.Count>0&&E.Count<200000&&FMath::IsFinite(E.MaxHeight))Entries.Add(E.Key,E);}
 if(Index->TryGetArrayField(TEXT("cities"),Rows))for(auto V:*Rows){auto O=V->AsObject();if(!O.IsValid())continue;FCity C;C.Id=O->GetIntegerField(TEXT("geoname_id"));C.Name=O->GetStringField(TEXT("name"));C.Ascii=O->GetStringField(TEXT("ascii"));C.Jurisdiction=O->GetStringField(TEXT("jurisdiction"));C.E=O->GetNumberField(TEXT("east_m"));C.N=O->GetNumberField(TEXT("north_m"));O->TryGetNumberField(TEXT("flight_start_east_m"),C.E);O->TryGetNumberField(TEXT("flight_start_north_m"),C.N);if(O->HasField(TEXT("flight_start_mapped_parts")))C.MappedParts=O->GetIntegerField(TEXT("flight_start_mapped_parts"));C.Population=int64(O->GetNumberField(TEXT("population_source_estimate")));if(C.Id>0&&!C.Name.IsEmpty()&&FMath::IsFinite(C.E)&&FMath::IsFinite(C.N))Cities.Add(C);}
 if(GetOwner())if(auto* A=GetOwner()->FindComponentByClass<UFlightlineAirports>())for(const auto& P:A->Catalogue()){FCity C;C.Id=1000000000+P.Id;C.Name=P.Ident+TEXT(" ")+P.Name;C.Ascii=C.Name;C.AirportIdent=P.Ident;C.Jurisdiction=P.Region.Right(2);C.E=P.P.X;C.N=P.P.Y;C.Population=0;Cities.Add(C);}
 Cities.Sort([](const FCity& A,const FCity& B){return A.Population>B.Population;});
 for(const auto& Row:Entries)SpatialBuckets.FindOrAdd(FIntPoint(int32(FMath::FloorToInt(Row.Key.X/5.)),int32(FMath::FloorToInt(Row.Key.Y/5.)))).Add(Row.Key);
 for(const TCHAR* Name:{TEXT("Brick"),TEXT("Stone"),TEXT("Glass"),TEXT("Roof")})Materials.Add(LoadObject<UMaterialInterface>(nullptr,*FString::Printf(TEXT("/Game/Flightline/Materials/M_City%s.M_City%s"),Name,Name)));
 Shapes.Add(LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Cube.Cube")));Shapes.Add(LoadObject<UStaticMesh>(nullptr,TEXT("/Game/Flightline/Geometry/SM_CityGable.SM_CityGable")));Shapes.Add(LoadObject<UStaticMesh>(nullptr,TEXT("/Game/Flightline/Geometry/SM_CityHip.SM_CityHip")));
 Ready=Entries.Num()>0&&Cities.Num()>0;for(auto* M:Materials)Ready&=M!=nullptr;for(auto* M:Shapes)Ready&=M!=nullptr;UE_LOG(LogTemp,Log,TEXT("REGIONAL_CITIES ready=%d centers=%d tiles=%d offline=1 palette=facade-roof-v1"),Ready,Cities.Num(),Entries.Num());return Ready;
}
bool UFlightlineCityScenery::FindCity(int32 Id,FCity& Out){IsReady();for(const auto& C:Cities)if(C.Id==Id){Out=C;return true;}return false;}
bool UFlightlineCityScenery::FindCity(const FString& Name,FCity& Out){IsReady();const FString Key=CityMatch(Name);for(const auto& C:Cities)if((!C.AirportIdent.IsEmpty()&&CityMatch(C.AirportIdent)==Key)||CityMatch(C.Name)==Key||CityMatch(C.Ascii)==Key||FString::FromInt(C.Id)==Name||(Key==TEXT("newyork")&&C.Id==5128581)||(Key==TEXT("quebeccity")&&C.Ascii==TEXT("Quebec"))){Out=C;return true;}return false;}

bool UFlightlineCityScenery::KeepBuilding(float H,float A,int32 Tier){if(!FMath::IsFinite(H)||!FMath::IsFinite(A)||H<.5f||H>650||A<12)return false;return Tier==0||Tier==4||(Tier==1&&(H>=12||A>=650))||(Tier==2&&H>=45)||(Tier==3&&H>=120);}
int32 UFlightlineCityScenery::RenderedBuildings()const{int32 N=0;for(const auto& Row:Active)N+=Row.Value.Buildings;return N;}
void UFlightlineCityScenery::BeginPlay(){Super::BeginPlay();FParse::Value(FCommandLine::Get(),TEXT("FlightlineDensityLevel="),ForcedDensity);ForcedDensity=FMath::Clamp(ForcedDensity,-1,4);IsReady();}
UFlightlineCityScenery::FBuildPtr UFlightlineCityScenery::Prepare(FEntry E,int32 Tier,TFunction<bool(float,float,float&)> Sample){
 auto CloudLease=FlightlineCloud::Pin({E.File});const double Start=FPlatformTime::Seconds();auto B=MakeShared<FBuild,ESPMode::ThreadSafe>();B->Entry=E;B->Tier=Tier;TArray<uint8> Bytes;if(!FFileHelper::LoadFileToArray(Bytes,*E.File)||Bytes.Num()<12||FMemory::Memcmp(Bytes.GetData(),"FLCITY2",7)||Bytes[7])return B;
 FCityReader R{Bytes.GetData()+8,Bytes.GetData()+Bytes.Num()};const uint32 Count=R.Get<uint32>();if(Count!=uint32(E.Count)||Count>200000)return B;
 FInstances Instances[6];for(int I=0;I<6;++I)Instances[I].Style=I;FMesh Mesh[4];for(int I=0;I<4;++I)Mesh[I].Style=I;
 auto FlushInstances=[&](int Style){if(Instances[Style].Poses.Num()){B->Instances.Add(MoveTemp(Instances[Style]));Instances[Style]=FInstances();Instances[Style].Style=Style;}};
 auto FlushMesh=[&](int Style){if(Mesh[Style].I.Num()){B->Meshes.Add(MoveTemp(Mesh[Style]));Mesh[Style]=FMesh();Mesh[Style].Style=Style;}};
 for(uint32 Record=0;Record<Count&&R.Valid;++Record){const uint64 Id=R.Get<uint64>();float F[11];for(auto& V:F)V=R.Get<float>();const uint8 Mat=R.Get<uint8>(),Flags=R.Get<uint8>();R.Get<uint8>();R.Get<uint8>();const uint32 NP=R.Get<uint32>(),NR=R.Get<uint32>(),NI=R.Get<uint32>();
  if(Mat>2||NP>50000||NR>10000||NI>300000||NI%3||uint64(NP)*8+uint64(NR)*4+uint64(NI)*4>uint64(R.End-R.P)){R.Valid=false;break;}for(float V:F)if(!FMath::IsFinite(V))R.Valid=false;if(!R.Valid)break;
  TArray<FVector2D> Points;Points.Reserve(NP);for(uint32 I=0;I<NP;++I){const float X=R.Get<float>(),Y=R.Get<float>();if(!FMath::IsFinite(X)||!FMath::IsFinite(Y)||FMath::Abs(X)>25000||FMath::Abs(Y)>25000)R.Valid=false;Points.Add({X,Y});}
  TArray<uint32> Ends;uint32 Last=0;for(uint32 I=0;I<NR;++I){const uint32 End=R.Get<uint32>();if(End<=Last||End>NP)R.Valid=false;Ends.Add(End);Last=End;}if(NR&&Last!=NP)R.Valid=false;
  TArray<uint32> Indices;Indices.Reserve(NI);for(uint32 I=0;I<NI;++I){uint32 J=R.Get<uint32>();if(J>=NP)R.Valid=false;Indices.Add(J);}if(!R.Valid)break;if(!KeepBuilding(F[3],F[5],Tier))continue;
  if(F[0]<-1||F[0]>2001||F[1]<-1||F[1]>2001||F[2]<-450||F[2]>9000||F[4]<0||F[4]>=F[3]){R.Valid=false;break;}
  const double East=E.Key.X*2000.+F[0],North=E.Key.Y*2000.+F[1];float Ground=F[2],Actual;if(Sample&&Sample(East,North,Actual)&&FMath::IsFinite(Actual))Ground=Actual;
  const double Bottom=Ground+(F[4]>.01?F[4]:-FMath::Clamp(F[9],.2f,12.f)),Top=Ground+F[3];const FLinearColor Tint=CityFacadeTint(Id,Mat,F[3],F[5]),RoofTint=CityRoofTint(Id);
  const bool Extra=Tier==4&&!KeepBuilding(F[3],F[5],1);
  // Distant small simple polygons use a bounded instanced box; retain all nearby
  // source rings and never fill a courtyard with this optional proxy.
  if(Extra&&!(Flags&1)&&NR!=1)continue;
  if(Extra&&!(Flags&1)){FBox2D Bounds(ForceInit);for(auto P:Points)Bounds+=P;const FVector2D Offset=Bounds.GetCenter(),Size=Bounds.GetSize();if(Size.X<=0||Size.Y<=0||Size.X>2000||Size.Y>2000)continue;F[0]+=Offset.X;F[1]+=Offset.Y;F[6]=Size.Y;F[7]=Size.X;F[8]=0;}
  if((Flags&1)||Extra){if(F[6]<=0||F[7]<=0||F[6]>10000||F[7]>10000){R.Valid=false;break;}const int RoofStyle=Flags&16?5:Flags&8?4:3;const double RoofH=RoofStyle==3?0:FMath::Clamp(double(F[10]),.2,FMath::Max(.2,double(F[3]-F[4]-.5)));const double WallTop=Top-RoofH;const FQuat Q=FRotator(0,F[8],0).Quaternion();
   Instances[Mat].Poses.Add(FTransform(Q,FVector(F[1]*100,F[0]*100,(Bottom+WallTop)*50),FVector(F[6],F[7],WallTop-Bottom)));Instances[Mat].Colors.Add(Tint);
   Instances[RoofStyle].Poses.Add(FTransform(Q,FVector(F[1]*100,F[0]*100,RoofStyle==3?Top*100+10:WallTop*100),FVector(F[6]+.25,F[7]+.25,RoofStyle==3?.3:RoofH)));Instances[RoofStyle].Colors.Add(RoofTint);if(Instances[Mat].Poses.Num()>=2048)FlushInstances(Mat);if(Instances[RoofStyle].Poses.Num()>=2048)FlushInstances(RoofStyle);
  }else{
   if(NP<3||NR<1||NI<3){R.Valid=false;break;}uint32 Begin=0;
   for(uint32 End:Ends){for(uint32 I=Begin;I<End;++I){const auto A=Points[I],C=Points[I+1<End?I+1:Begin],D=C-A;const double Length=D.Size();if(Length<.001)continue;if(Mesh[Mat].V.Num()+4>4096)FlushMesh(Mat);auto& M=Mesh[Mat];const int Base=M.V.Num();const FVector Normal(-D.X,D.Y,0);const FVector N=Normal.GetSafeNormal();const FVector P0((F[1]+A.Y)*100,(F[0]+A.X)*100,Bottom*100),P1((F[1]+C.Y)*100,(F[0]+C.X)*100,Bottom*100);
     M.V.Append({P0,P1,FVector(P1.X,P1.Y,Top*100),FVector(P0.X,P0.Y,Top*100)});for(int K=0;K<4;++K){M.N.Add(N);M.C.Add(Tint);}M.UV.Append({{0,0},{Length/6,0},{Length/6,(Top-Bottom)/4},{0,(Top-Bottom)/4}});M.I.Append({Base,Base+1,Base+2,Base,Base+2,Base+3});}Begin=End;}
   // Keep all courtyard holes from offline earcut, with independent roof normals.
   for(int32 I=0;I<Indices.Num();I+=3){if(Mesh[3].V.Num()+3>4096)FlushMesh(3);auto& M=Mesh[3];const int Base=M.V.Num();for(int K=0;K<3;++K){auto P=Points[Indices[I+K]];M.V.Add(FVector((F[1]+P.Y)*100,(F[0]+P.X)*100,Top*100));M.N.Add(FVector::UpVector);M.C.Add(RoofTint);M.UV.Add({P.X/8,P.Y/8});}M.I.Append({Base,Base+1,Base+2});}
  }++B->Buildings;if(Extra)++B->ExtraBuildings;
 }
 if(!R.Valid||R.P!=R.End)return B;for(int I=0;I<6;++I)FlushInstances(I);for(int I=0;I<4;++I)FlushMesh(I);B->Valid=true;B->PrepareMs=(FPlatformTime::Seconds()-Start)*1000;return B;
}
void UFlightlineCityScenery::Plan(FVector2D Center){
 LastCenter=Center;Wanted.Reset();Queue.Reset();
 // Search nearby10km buckets instead of sweeping every rural tile across the entire region.
 const FIntPoint Lo(FMath::FloorToInt((Center.X-80000)/10000),FMath::FloorToInt((Center.Y-80000)/10000)),Hi(FMath::FloorToInt((Center.X+80000)/10000),FMath::FloorToInt((Center.Y+80000)/10000));
 for(int X=Lo.X;X<=Hi.X;++X)for(int Y=Lo.Y;Y<=Hi.Y;++Y)if(const auto* Keys=SpatialBuckets.Find({X,Y}))for(const auto& Key:*Keys){const auto& Entry=Entries[Key];const FVector2D C((Key.X+.5)*2000.,(Key.Y+.5)*2000.);const double D=FMath::Max(0.,(C-Center).Size()-1415.);const int Tier=D<5000?0:D<FFlightlineDensityBudget::Radius(DensityLevel())?4:D<14000?1:D<35000?2:3;if(D>75000||!KeepBuilding(Entry.MaxHeight,1000,Tier))continue;Wanted.Add(Key,Tier);auto* Current=Active.Find(Key);if((!Current||Current->Tier!=Tier)&&!Failed.Contains(Key))Queue.Add(Key);}

 Queue.Sort([&](FIntPoint A,FIntPoint B){return FVector2D::DistSquared(FVector2D((A.X+.5)*2000,(A.Y+.5)*2000),Center)<FVector2D::DistSquared(FVector2D((B.X+.5)*2000,(B.Y+.5)*2000),Center);});
 for(auto It=Active.CreateIterator();It;++It)if(!Wanted.Contains(It.Key())){for(auto* M:It.Value().Materials)if(M)M->SetScalarParameterValue(TEXT("CityVisible"),0);Retiring.Append(It.Value().Components);It.RemoveCurrent();}
}
void UFlightlineCityScenery::Pump(){
 if(FlightlineCloud::Enabled())for(int I=0;I<FMath::Min(12,Queue.Num());++I)FlightlineCloud::Request({Entries[Queue[I]].File});
 if(Retiring.Num()){auto* M=Retiring.Pop();Owned.Remove(M);M->DestroyComponent();}
 if(Pending.IsValid()&&Pending.IsReady()){Building=Pending.Get();Pending=TFuture<FBuildPtr>();InstanceCursor=MeshCursor=0;Staging.Reset();StagingMaterials.Reset();if(!Building->Valid){Failed.Add(Building->Entry.Key);UE_LOG(LogTemp,Error,TEXT("CITY_TILE_REJECTED %s"),*Building->Entry.File);Building.Reset();}else if(!Wanted.Contains(Building->Entry.Key)||Wanted[Building->Entry.Key]!=Building->Tier)Building.Reset();}
 if(Building&&(!Wanted.Contains(Building->Entry.Key)||Wanted[Building->Entry.Key]!=Building->Tier)){Retiring.Append(Staging);Staging.Reset();StagingMaterials.Reset();auto Cancelled=MoveTemp(Building);Async(EAsyncExecution::ThreadPool,[Cancelled=MoveTemp(Cancelled)](){});}
 if(Building){
  if(!FlightlineCloud::AllowSceneCommit(1))return;
  if(StagingMaterials.IsEmpty())for(auto* Base:Materials){auto* M=UMaterialInstanceDynamic::Create(Base,this);M->SetScalarParameterValue(TEXT("CityVisible"),0);StagingMaterials.Add(M);}
  const double Start=FPlatformTime::Seconds();UMeshComponent* Component=nullptr;const FVector Origin(Building->Entry.Key.Y*200000.,Building->Entry.Key.X*200000.,0);
  if(InstanceCursor<Building->Instances.Num()){
   auto& C=Building->Instances[InstanceCursor++];auto* M=NewObject<UInstancedStaticMeshComponent>(GetOwner());M->SetAbsolute(true,true,true);M->SetWorldLocation(Origin);M->SetMobility(EComponentMobility::Movable);M->SetStaticMesh(Shapes[C.Style<4?0:C.Style-3]);M->SetMaterial(0,StagingMaterials[C.Style<3?C.Style:3]);M->SetNumCustomDataFloats(3);M->SetCollisionEnabled(ECollisionEnabled::NoCollision);M->SetCastShadow(false);M->SetVisibleInRayTracing(false);M->AddInstances(C.Poses,false,false,false);for(int I=0;I<C.Colors.Num();++I)for(int K=0;K<3;++K)M->SetCustomDataValue(I,K,(K==0?C.Colors[I].R:K==1?C.Colors[I].G:C.Colors[I].B),false);Component=M;
  }else if(MeshCursor<Building->Meshes.Num()){
   auto& C=Building->Meshes[MeshCursor++];auto* M=NewObject<UProceduralMeshComponent>(GetOwner());M->SetAbsolute(true,true,true);M->SetWorldLocation(Origin);M->SetMobility(EComponentMobility::Movable);M->SetCollisionEnabled(ECollisionEnabled::NoCollision);M->SetCastShadow(false);M->SetVisibleInRayTracing(false);M->SetMaterial(0,StagingMaterials[C.Style]);M->CreateMeshSection_LinearColor(0,C.V,C.I,C.N,C.UV,C.C,TArray<FProcMeshTangent>(),false);Component=M;
  }
  if(Component){if(Building->Tier==4){Component->SetAffectDistanceFieldLighting(false);Component->SetAffectDynamicIndirectLighting(false);}Component->SetVisibility(true);GetOwner()->AddInstanceComponent(Component);Component->RegisterComponent();Owned.Add(Component);Staging.Add(Component);MaxCommitMs=FMath::Max(MaxCommitMs,(FPlatformTime::Seconds()-Start)*1000);return;}
  FActive A;A.Tier=Building->Tier;A.Buildings=Building->Buildings;A.ExtraBuildings=Building->ExtraBuildings;A.Components=MoveTemp(Staging);for(auto* M:StagingMaterials)A.Materials.Add(M);if(auto* Old=Active.Find(Building->Entry.Key)){for(auto* M:Old->Materials)M->SetScalarParameterValue(TEXT("CityVisible"),0);Retiring.Append(Old->Components);}for(auto* M:StagingMaterials)M->SetScalarParameterValue(TEXT("CityVisible"),1);Active.Add(Building->Entry.Key,MoveTemp(A));UE_LOG(LogTemp,Log,TEXT("CITY_TILE_READY key=%d,%d buildings=%d tier=%d prepare_ms=%.2f commit_max_ms=%.2f"),Building->Entry.Key.X,Building->Entry.Key.Y,Building->Buildings,Building->Tier,Building->PrepareMs,MaxCommitMs);StagingMaterials.Reset();auto Old=MoveTemp(Building);Async(EAsyncExecution::ThreadPool,[Old=MoveTemp(Old)](){});
 }
 if(!Pending.IsValid()&&!Building){while(Queue.Num()){const FIntPoint K=Queue[0];Queue.RemoveAt(0);if(!Wanted.Contains(K)||Failed.Contains(K))continue;const FEntry E=Entries[K];if(!FlightlineCloud::Ready({E.File})){Queue.Insert(K,0);return;}const int32 Tier=Wanted[K];TFunction<bool(float,float,float&)> Sample;
   if(auto* Region=GetOwner()->FindComponentByClass<UFlightlineRegionalTerrain>()){
    TMap<FIntPoint,UFlightlineRegionalTerrain::FData> Snapshot;for(const auto& Row:Region->Active){const auto& D=Row.Value.Data;if((D->Origin-FVector2D((K.X+.5)*2000.,(K.Y+.5)*2000.)).Size()<25000)Snapshot.Add(Row.Key,D);}
    Sample=[Snapshot=MoveTemp(Snapshot)](float East,float North,float& H){double Lat,Lon;if(!FlightlineGeo::Unproject(East,North,Lat,Lon))return false;const FIntPoint Key(FMath::FloorToInt(Lon*8),FMath::FloorToInt(Lat*8));if(auto* D=Snapshot.Find(Key))return UFlightlineRegionalTerrain::HeightAt(**D,East,North,H);return false;};
   }
   auto CloudPendingLease=FlightlineCloud::Pin({E.File});Pending=Async(EAsyncExecution::ThreadPool,[E,Tier,CloudPendingLease,Sample=MoveTemp(Sample)]() mutable{return Prepare(E,Tier,MoveTemp(Sample));});break;
  }}
}
void UFlightlineCityScenery::TickComponent(float Dt,ELevelTick Type,FActorComponentTickFunction* F){Super::TickComponent(Dt,Type,F);if(!IsReady())return;Age+=Dt;FVector P=GetOwner()->GetActorLocation();const FVector2D C(P.Y/100,P.X/100);UpdateDensity(C);if(Age>=2){Age=0;if((C-LastCenter).SizeSquared()>750.*750.)Plan(C);}Pump();Review();}
void UFlightlineCityScenery::UpdateDensity(const FVector2D& Center){
 if(ForcedDensity>=0)return;
 const double Now=FPlatformTime::Seconds();const bool Stereo=GEngine&&GEngine->IsStereoscopic3D();
 if(!DensityStarted){DensityStarted=DensityWindowStart=Now;DensityOrigin=Center;Density.Reset(Stereo,0);}
 const double AgeSeconds=Now-DensityStarted;
 bool Changed=false;
 if(Density.Stereo!=Stereo||(Center-DensityOrigin).SizeSquared()>40000.*40000.){Changed=Density.Level!=0;Density.Reset(Stereo,AgeSeconds);DensityOrigin=Center;DensityWindowStart=Now;DensityFrames.Reset();}
 const bool Legacy=FParse::Param(FCommandLine::Get(),TEXT("FlightlineLegacyDensityBudget"));Density.DesktopLimitMs=Legacy?33.:13.5;
 if(DensityLastFrame&&AgeSeconds>10){const double Frame=(Now-DensityLastFrame)*1000;double Work=Frame;if(!Stereo&&!Legacy){const uint32 GPU=RHIGetGPUFrameCycles();Work=FMath::Max3<double>(GPU?FPlatformTime::ToMilliseconds(GPU):0.,FPlatformTime::ToMilliseconds(GGameThreadTime),FPlatformTime::ToMilliseconds(GRHIThreadTime));if(Work<=0)Work=Frame;}DensityFrames.Add(Work);if(Frame>(Legacy||Stereo?50:25)&&Density.Level>0)Changed|=Density.Observe(FMath::Max(Work,Density.BudgetMs+.1),AgeSeconds,Queue.Num(),Stereo);}
 DensityLastFrame=Now;
 if(Now-DensityWindowStart>=4){
  if(DensityFrames.Num()>=30){DensityFrames.Sort();const double P95=DensityFrames[FMath::Min(DensityFrames.Num()-1,int(DensityFrames.Num()*.95))];Changed|=Density.Observe(P95,AgeSeconds,Queue.Num(),Stereo);}
  DensityFrames.Reset();DensityWindowStart=Now;
 }
 if(Changed){UE_LOG(LogTemp,Log,TEXT("SCENERY_DENSITY level=%d radius_m=%.0f frame_budget_ms=%.2f retreats=%d stereo=%d"),Density.Level,FFlightlineDensityBudget::Radius(Density.Level),Density.BudgetMs,Density.Retreats,Stereo);Plan(Center);}
}
void UFlightlineCityScenery::Review(){
 const bool Town=FParse::Param(FCommandLine::Get(),TEXT("FlightlineTownReview"));if(!Town&&!FParse::Param(FCommandLine::Get(),TEXT("FlightlineCityReview")))return;const double Now=FPlatformTime::Seconds();if(!ReviewStarted)ReviewStarted=Now;const double AgeSeconds=Now-ReviewStarted;FString Name;if(!FParse::Value(FCommandLine::Get(),TEXT("FlightlineStartCity="),Name))return;FCity C;if(!FindCity(Name,C))return;
 if(!ReviewCamera){ReviewCamera=GetWorld()->SpawnActor<ACameraActor>();ReviewCamera->GetCameraComponent()->SetFieldOfView(75);if(auto* PC=GetWorld()->GetFirstPlayerController())PC->SetViewTarget(ReviewCamera);}
 // Re-evaluate against loaded source terrain, so an elevated rural town is never reviewed from below its hillside.
 float H=0,EyeH=0;const double DE=Town?-1200:-4500,DN=Town?-900:-3500;
 if(auto* T=GetOwner()->FindComponentByClass<UFlightlineTerrainScenery>()){T->TryRenderedHeight(C.E,C.N,H);T->TryRenderedHeight(C.E+DE,C.N+DN,EyeH);}
 const FVector Aim(C.N*100,C.E*100,(H+40)*100),Eye((C.N+DN)*100,(C.E+DE)*100,FMath::Max(double(H)+(Town?490:1340),double(EyeH)+200)*100);ReviewCamera->SetActorLocation(Eye);ReviewCamera->SetActorRotation((Aim-Eye).Rotation());

 if(AgeSeconds>20){if(ReviewLast)ReviewFrames.Add((Now-ReviewLast)*1000);ReviewLast=Now;}
 const FString Folder=FPaths::ProjectSavedDir()/TEXT("Validation");IFileManager::Get().MakeDirectory(*Folder,true);
 const bool Settled=Queue.IsEmpty()&&!Pending.IsValid()&&!Building;
 if(!ReviewCaptured&&AgeSeconds>35&&(Settled||AgeSeconds>95)){FScreenshotRequest::RequestScreenshot(Folder/TEXT("city-review.png"),false,false);ReviewCaptured=true;}
 if(ReviewCaptured&&AgeSeconds>38&&(Settled||AgeSeconds>99)){auto O=MakeShared<FJsonObject>();O->SetStringField(TEXT("city"),C.Name);O->SetStringField(TEXT("jurisdiction"),C.Jurisdiction);O->SetNumberField(TEXT("catalogue_centers"),Cities.Num());O->SetNumberField(TEXT("active_tiles"),Active.Num());O->SetNumberField(TEXT("rendered_building_parts"),RenderedBuildings());O->SetNumberField(TEXT("density_level"),DensityLevel());O->SetNumberField(TEXT("density_extra_parts"),ExtraBuildings());O->SetNumberField(TEXT("pending_tiles"),Queue.Num()+(Pending.IsValid()?1:0)+(Building?1:0));O->SetNumberField(TEXT("rejected_tiles"),Failed.Num());O->SetNumberField(TEXT("max_city_commit_ms"),MaxCommitMs);O->SetNumberField(TEXT("mesh_components"),Owned.Num());ReviewFrames.Sort();if(ReviewFrames.Num()){O->SetNumberField(TEXT("wall_median_ms"),ReviewFrames[ReviewFrames.Num()/2]);O->SetNumberField(TEXT("wall_max_ms"),ReviewFrames.Last());}FString Text;FJsonSerializer::Serialize(O,TJsonWriterFactory<>::Create(&Text));FFileHelper::SaveStringToFile(Text,*(Folder/TEXT("city-review.json")));FPlatformMisc::RequestExit(false);}
}
#if WITH_DEV_AUTOMATION_TESTS
#include "Misc/AutomationTest.h"
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FFlightlineCityRules,"Flightline.Scenery.RegionalCities",EAutomationTestFlags::EditorContext|EAutomationTestFlags::EngineFilter)
bool FFlightlineCityRules::RunTest(const FString&){
 TSet<uint32> FacadeColors,RoofColors;
 for(uint64 Id=1;Id<=256;++Id){const auto A=CityFacadeTint(Id,1,8,100),B=CityFacadeTint(Id,1,8,100),R=CityRoofTint(Id);TestTrue(TEXT("Stable per-building palette across reload/LOD"),A==B);TestTrue(TEXT("Finite non-emissive facade multiplier"),FMath::IsFinite(A.R)&&A.R>0&&A.R<=1&&A.G>0&&A.G<=1&&A.B>0&&A.B<=1);TestTrue(TEXT("Independent roof palette"),!A.Equals(R,.001f));FacadeColors.Add(A.ToFColor(false).ToPackedARGB());RoofColors.Add(R.ToFColor(false).ToPackedARGB());}
 TestTrue(TEXT("Residential palette has visible chromatic variation"),FacadeColors.Num()>=6);TestTrue(TEXT("Roofs use varied independent colors"),RoofColors.Num()>=5);
TestTrue(TEXT("Nearby mapped house retained"),UFlightlineCityScenery::KeepBuilding(7,70,0));TestFalse(TEXT("Small distant house culled economically"),UFlightlineCityScenery::KeepBuilding(7,70,2));TestTrue(TEXT("Skyline retained at long distance"),UFlightlineCityScenery::KeepBuilding(150,500,3));TestFalse(TEXT("Invalid source height rejected"),UFlightlineCityScenery::KeepBuilding(NAN,100,0));auto* S=NewObject<UFlightlineCityScenery>();TestTrue(TEXT("Real offline city catalog/materials load"),S->IsReady());TestTrue(TEXT("All requested major urban inventory retained"),S->Cities.Num()>=257);for(int I=1;I<S->Shapes.Num();++I){const FVector Size=S->Shapes[I]->GetBoundingBox().GetSize();TestTrue(TEXT("Original roof imported at one-meter canonical scale"),FMath::Abs(Size.X-100)<1&&FMath::Abs(Size.Y-100)<1&&FMath::Abs(Size.Z-100)<1);}UFlightlineCityScenery::FCity C;for(const TCHAR* N:{TEXT("NewYork"),TEXT("Montreal"),TEXT("QuebecCity"),TEXT("Hartford"),TEXT("Providence"),TEXT("Burlington"),TEXT("Manchester"),TEXT("Boston")})TestTrue(FString(TEXT("Catalog includes "))+N,S->FindCity(N,C));for(const TCHAR* Name:{TEXT("Boston"),TEXT("NewYork"),TEXT("Montreal"),TEXT("Kuujjuaq")}){UFlightlineCityScenery::FCity City;if(!S->FindCity(Name,City))continue;const FVector2D Center(City.E,City.N);TMap<FIntPoint,int32> Expected;for(const auto& Row:S->Entries){const double D=FMath::Max(0.,(FVector2D((Row.Key.X+.5)*2000.,(Row.Key.Y+.5)*2000.)-Center).Size()-1415.);const int Tier=D<5000?0:D<14000?1:D<35000?2:3;if(D<=75000&&UFlightlineCityScenery::KeepBuilding(Row.Value.MaxHeight,1000,Tier))Expected.Add(Row.Key,Tier);}S->Plan(Center);TestEqual(FString(TEXT("Spatial selection count matches exhaustive selection at "))+Name,S->Wanted.Num(),Expected.Num());for(const auto& Row:Expected){const auto* Actual=S->Wanted.Find(Row.Key);if(!Actual||*Actual!=Row.Value){AddError(FString(TEXT("Spatial bucket lost/mis-tiered source tile at "))+Name);break;}}}int Checked=0;for(const auto& Row:S->Entries){if(Row.Value.Count>10&&Row.Value.Count<500){auto B=UFlightlineCityScenery::Prepare(Row.Value,0,{});TestTrue(TEXT("Actual city binary parses and builds"),B->Valid&&B->Buildings>0);for(const auto& Chunk:B->Meshes){TestTrue(TEXT("Bounded mesh commits"),Chunk.V.Num()<=4096);if(Chunk.Style==3)for(int J=0;J<Chunk.I.Num();J+=3){const FVector A=Chunk.V[Chunk.I[J]],B0=Chunk.V[Chunk.I[J+1]],C0=Chunk.V[Chunk.I[J+2]];if(FVector::CrossProduct(C0-A,B0-A).Z<-.001){AddError(TEXT("City roof winding faces downward"));break;}}for(int I:Chunk.I)if(I<0||I>=Chunk.V.Num()){AddError(TEXT("Roof/wall index outside buffer"));break;}}if(++Checked>=3)break;}}TestEqual(TEXT("Actual data parser fixtures exercised"),Checked,3);return true;}
#endif
