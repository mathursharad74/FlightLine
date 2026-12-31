#include "FlightlineCloudScenery.h"
#include "FlightlineTerrainScenery.h"
#include "FlightlineRegionalTerrain.h"
#include "FlightlineTerrainElevation.h"
#include "ProceduralMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/StaticMesh.h"
#include "Engine/Texture2D.h"
#include "Engine/Texture.h"
#include "TextureResource.h"
#include "Serialization/BulkData.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "IImageWrapper.h"
#include "IImageWrapperModule.h"
#include "Modules/ModuleManager.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Dom/JsonObject.h"
#include "Serialization/JsonSerializer.h"
#include <limits>
#include "Async/Async.h"
#include "HAL/PlatformTime.h"
namespace {
constexpr int Grid=257;constexpr float Step=10000.f/256;
TSharedPtr<FJsonObject> ReadTerrainJson(const FString& File){FString S;TSharedPtr<FJsonObject> O;if(FFileHelper::LoadFileToString(S,*File))FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(S),O);return O;}
bool DecodeTerrain(const FString& File,TArray64<uint8>& Bytes,int32& Width,int32& Height,IImageWrapperModule* Module){TArray<uint8> Compressed;if(!Module||!FFileHelper::LoadFileToArray(Compressed,*File))return false;EImageFormat Format=Module->DetectImageFormat(Compressed.GetData(),Compressed.Num());if(Format==EImageFormat::Invalid)return false;auto Wrapper=Module->CreateImageWrapper(Format);if(!Wrapper.IsValid()||!Wrapper->SetCompressed(Compressed.GetData(),Compressed.Num()))return false;Width=Wrapper->GetWidth();Height=Wrapper->GetHeight();return Width>0&&Height>0&&Width<=8192&&Height<=8192&&Wrapper->GetRaw(ERGBFormat::BGRA,8,Bytes)&&Bytes.Num()==int64(Width)*Height*4;}
// Background jobs own these plain arrays. Never call the mutable UObject DEM cache off-thread.
struct FWorkerDEM {
 const TMap<FIntPoint,FString>& Files;TMap<FIntPoint,TArray<float>> Cache;TSet<FIntPoint> Failed;
 explicit FWorkerDEM(const TMap<FIntPoint,FString>& InFiles):Files(InFiles){}
 const TArray<float>* Get(FIntPoint Key){if(const auto* Found=Cache.Find(Key))return Found;if(Failed.Contains(Key))return nullptr;const auto* File=Files.Find(Key);if(!File){Failed.Add(Key);return nullptr;}TArray<uint8> Bytes;if(!FFileHelper::LoadFileToArray(Bytes,**File)||Bytes.Num()!=Grid*Grid*int32(sizeof(float))){Failed.Add(Key);return nullptr;}TArray<float> Values;Values.SetNumUninitialized(Grid*Grid);FMemory::Memcpy(Values.GetData(),Bytes.GetData(),Bytes.Num());Cache.Add(Key,MoveTemp(Values));return Cache.Find(Key);}
 bool SampleTile(FIntPoint Key,double E,double N,float& H){const double U=(E-Key.X*10000.)/Step,V=(N-Key.Y*10000.)/Step;if(U<-.000001||V<-.000001||U>256.000001||V>256.000001)return false;const auto* Values=Get(Key);if(!Values)return false;const double CU=FMath::Clamp(U,0.,256.),CV=FMath::Clamp(V,0.,256.);const int32 I=FMath::Min(255,FMath::FloorToInt(CU)),J=FMath::Min(255,FMath::FloorToInt(CV));const float A=(*Values)[J*Grid+I],B=(*Values)[J*Grid+I+1],C=(*Values)[(J+1)*Grid+I],D=(*Values)[(J+1)*Grid+I+1];if(!FMath::IsFinite(A)||!FMath::IsFinite(B)||!FMath::IsFinite(C)||!FMath::IsFinite(D))return false;const double X=CU-I,Y=CV-J;H=float((1-Y)*((1-X)*A+X*B)+Y*((1-X)*C+X*D));return FMath::IsFinite(H);}
 bool TrySample(double E,double N,float& H){if(!FMath::IsFinite(E)||!FMath::IsFinite(N))return false;const FIntPoint Key(FMath::FloorToInt(E/10000),FMath::FloorToInt(N/10000));if(SampleTile(Key,E,N,H))return true;for(int32 Y=-1;Y<=1;++Y)for(int32 X=-1;X<=1;++X)if((X||Y)&&SampleTile(Key+FIntPoint(X,Y),E,N,H))return true;return false;}
};
}
struct UFlightlineTerrainScenery::FPreparedTile {
 struct FMip {int32 Width=0,Height=0;TArray64<uint8> Pixels;};
 FTile Tile;TArray<FVector> Vertices,Normals;TArray<FVector2D> UV;TArray<FProcMeshTangent> Tangents;TArray<int32> Indices;TArray<FMip> Mips;double PrepareMs=0;bool bSuccess=false;
};
UFlightlineTerrainScenery::UFlightlineTerrainScenery(){PrimaryComponentTick.bCanEverTick=true;}
void UFlightlineTerrainScenery::SetElevationComponent(UFlightlineTerrainElevation* Value){Elevation=Value;LastTile=FIntPoint(MAX_int32,MAX_int32);Age=3;FailedTiles.Reset();}
void UFlightlineTerrainScenery::PrimeAt(float East,float North){if(FlightlineCloud::Enabled()){if(auto* R=GetOwner()->FindComponentByClass<UFlightlineRegionalTerrain>())R->PrimeAt(East,North);return;}if(auto* Region=GetOwner()->FindComponentByClass<UFlightlineRegionalTerrain>())if(Region->IsReady()){Region->PrimeAt(East,North);RebaseExisting();ProcessRebase(MAX_dbl,MAX_int32);return;}if(bInitialized&&Elevation&&FMath::IsFinite(East)&&FMath::IsFinite(North))Refresh(FIntPoint(FMath::FloorToInt(East/10000),FMath::FloorToInt(North/10000)),true);}
void UFlightlineTerrainScenery::BeginPlay(){Super::BeginPlay();Root=FPaths::Combine(FPaths::ProjectDir(),TEXT("SceneryRuntime/Massachusetts/imagery"));auto Index=ReadTerrainJson(FPaths::Combine(Root,TEXT("index.json")));const TArray<TSharedPtr<FJsonValue>>* Rows;if(Index.IsValid()&&Index->TryGetArrayField(TEXT("tiles"),Rows))for(auto V:*Rows){auto R=V->AsObject();const TArray<TSharedPtr<FJsonValue>>* K,*B;FString File,Cover;if(!R.IsValid()||!R->TryGetArrayField(TEXT("tile"),K)||K->Num()!=2||!R->TryGetArrayField(TEXT("bounds_m"),B)||B->Num()!=4||!R->TryGetStringField(TEXT("file"),File)||!R->TryGetStringField(TEXT("coverage_file"),Cover)||File.Contains(TEXT(".."))||Cover.Contains(TEXT(".."))||!FPaths::IsRelative(File)||!FPaths::IsRelative(Cover))continue;Images.Add(FIntPoint(int32((*K)[0]->AsNumber()),int32((*K)[1]->AsNumber())),{File,Cover,FVector4((*B)[0]->AsNumber(),(*B)[1]->AsNumber(),(*B)[2]->AsNumber(),(*B)[3]->AsNumber())});}
 auto Mask=ReadTerrainJson(FPaths::Combine(FPaths::ProjectDir(),TEXT("SceneryRuntime/Massachusetts/vectors/municipal-land-mask.json")));if(Mask.IsValid()&&Mask->TryGetArrayField(TEXT("municipalities"),Rows))for(auto V:*Rows){FLand P;P.Bounds=FBox2D(ForceInit);for(auto RingValue:V->AsObject()->GetArrayField(TEXT("rings"))){TArray<FVector2D> Ring;for(auto Point:RingValue->AsArray()){auto XY=Point->AsArray();if(XY.Num()==2){FVector2D Q(XY[0]->AsNumber(),XY[1]->AsNumber());if(FMath::IsFinite(Q.X)&&FMath::IsFinite(Q.Y)){Ring.Add(Q);P.Bounds+=Q;}}}if(Ring.Num()>=3)P.Rings.Add(MoveTemp(Ring));}if(P.Rings.Num())Land.Add(MoveTemp(P));}
 if(auto* Region=GetOwner()->FindComponentByClass<UFlightlineRegionalTerrain>())if(Region->IsReady()){bInitialized=true;return;}
 TerrainMaterial=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Flightline/Materials/M_MATerrain.M_MATerrain"));if(Images.IsEmpty()||Land.IsEmpty()||!TerrainMaterial){UE_LOG(LogTemp,Warning,TEXT("Measured terrain rendering source/material missing; existing scenery retained."));return;}ImageModule=&FModuleManager::LoadModuleChecked<IImageWrapperModule>(TEXT("ImageWrapper"));
 auto Files=MakeShared<TMap<FIntPoint,FString>,ESPMode::ThreadSafe>();const FString DEMRoot=FPaths::Combine(FPaths::ProjectDir(),TEXT("SceneryRuntime/Massachusetts/elevation"));auto DEMIndex=ReadTerrainJson(FPaths::Combine(DEMRoot,TEXT("index.json")));const TArray<TSharedPtr<FJsonValue>>* DEMRows=nullptr;if(DEMIndex.IsValid()&&DEMIndex->TryGetArrayField(TEXT("tiles"),DEMRows))for(const auto& Value:*DEMRows){auto Row=Value->AsObject();const TArray<TSharedPtr<FJsonValue>>* Key=nullptr;FString File;if(Row.IsValid()&&Row->TryGetArrayField(TEXT("tile"),Key)&&Key->Num()==2&&Row->TryGetStringField(TEXT("file"),File)&&FPaths::IsRelative(File)&&!File.Contains(TEXT(".."))&&!File.Contains(TEXT(":")))Files->Add(FIntPoint(int32((*Key)[0]->AsNumber()),int32((*Key)[1]->AsNumber())),FPaths::Combine(DEMRoot,File));}DEMFiles=Files;if(Files->IsEmpty()){UE_LOG(LogTemp,Warning,TEXT("Measured terrain immutable DEM index missing; existing scenery retained."));return;}bInitialized=true;
 auto* WaterMaterial=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Flightline/Materials/M_MAOcean.M_MAOcean"));if(WaterMaterial){Ocean=NewObject<UStaticMeshComponent>(GetOwner());Ocean->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Plane.Plane")));Ocean->SetMaterial(0,WaterMaterial);Ocean->SetAbsolute(true,true,true);Ocean->SetMobility(EComponentMobility::Movable);Ocean->SetCollisionEnabled(ECollisionEnabled::NoCollision);Ocean->SetCastShadow(false);Ocean->SetWorldScale3D(FVector(60000,60000,1));GetOwner()->AddInstanceComponent(Ocean);Ocean->RegisterComponent();}
}
bool UFlightlineTerrainScenery::IsLand(const FVector2D& P,const TArray<int32>& Candidates)const{for(int I:Candidates){const auto& L=Land[I];if(!L.Bounds.IsInsideOrOn(P))continue;bool Inside=false;for(const auto& Ring:L.Rings)for(int A=0,B=Ring.Num()-1;A<Ring.Num();B=A++){auto X=Ring[A],Y=Ring[B];if((X.Y>P.Y)!=(Y.Y>P.Y)&&P.X<(Y.X-X.X)*(P.Y-X.Y)/(Y.Y-X.Y)+X.X)Inside=!Inside;}if(Inside)return true;}return false;}
bool UFlightlineTerrainScenery::TriangleHeight(float U,float V,float A,float B,float C,float D,float& H){if(U<0||V<0||U>1||V>1)return false;if(U+V<=1){if(!FMath::IsFinite(A)||!FMath::IsFinite(B)||!FMath::IsFinite(C))return false;H=A*(1-U-V)+B*U+C*V;}else{if(!FMath::IsFinite(B)||!FMath::IsFinite(C)||!FMath::IsFinite(D))return false;H=B*(1-V)+C*(1-U)+D*(U+V-1);}return FMath::IsFinite(H);}
TSharedPtr<UFlightlineTerrainScenery::FPreparedTile,ESPMode::ThreadSafe> UFlightlineTerrainScenery::PrepareTile(FIntPoint Key,FImage Image,FString DataRoot,TArray<FLand> LandCopy,TSharedPtr<const TMap<FIntPoint,FString>,ESPMode::ThreadSafe> DEM,IImageWrapperModule* Decoder){
 auto Prepared=MakeShared<FPreparedTile,ESPMode::ThreadSafe>();Prepared->Tile.Key=Key;const double Started=FPlatformTime::Seconds();if(!DEM.IsValid()||!Decoder)return Prepared;FWorkerDEM SampleData(*DEM);const auto& Polygons=LandCopy;
 auto CoveredByLand=[&](const FVector2D& P,const TArray<int32>& Candidates){for(int I:Candidates){const auto& L=Polygons[I];if(!L.Bounds.IsInsideOrOn(P))continue;bool Inside=false;for(const auto& Ring:L.Rings)for(int A=0,B=Ring.Num()-1;A<Ring.Num();B=A++){auto X=Ring[A],Y=Ring[B];if((X.Y>P.Y)!=(Y.Y>P.Y)&&P.X<(Y.X-X.X)*(P.Y-X.Y)/(Y.Y-X.Y)+X.X)Inside=!Inside;}if(Inside)return true;}return false;};
const float E0=Key.X*10000.f,N0=Key.Y*10000.f;if(FMath::Abs(Image.Bounds.X-E0)>.1||FMath::Abs(Image.Bounds.Y-N0)>.1||FMath::Abs(Image.Bounds.Z-(E0+10000))>.1||FMath::Abs(Image.Bounds.W-(N0+10000))>.1)return Prepared;TArray64<uint8> Cover;int CW,CH;if(!DecodeTerrain(FPaths::Combine(DataRoot,Image.Coverage),Cover,CW,CH,Decoder))return Prepared;TArray<int32> LandIndices;FBox2D Bounds(FVector2D(E0,N0),FVector2D(E0+10000,N0+10000));for(int I=0;I<Polygons.Num();++I)if(Bounds.Intersect(Polygons[I].Bounds))LandIndices.Add(I);if(LandIndices.IsEmpty())return Prepared;
 FTile Tile;Tile.Key=Key;Tile.Heights.Init(std::numeric_limits<float>::quiet_NaN(),Grid*Grid);Tile.Valid.Init(0,Grid*Grid);Tile.KnownWater.Init(0,Grid*Grid);TArray<FVector> Vertices,Normals;TArray<FVector2D> UV;TArray<FProcMeshTangent> Tangents;Vertices.SetNumUninitialized(Grid*Grid);Normals.Init(FVector::UpVector,Grid*Grid);UV.SetNumUninitialized(Grid*Grid);Tangents.Init(FProcMeshTangent(FVector::RightVector,false),Grid*Grid);for(int J=0;J<Grid;++J)for(int I=0;I<Grid;++I){int At=J*Grid+I;float E=E0+I*Step,N=N0+J*Step;float U=I/256.f,V=1-J/256.f;UV[At]=FVector2D(U,V);Vertices[At]=FVector(J*Step*100,I*Step*100,0);int PixelX=FMath::Clamp(FMath::FloorToInt(U*CW),0,CW-1),PixelY=FMath::Clamp(FMath::FloorToInt(V*CH),0,CH-1);int64 Pixel=(int64(PixelY)*CW+PixelX)*4;const bool OnLand=CoveredByLand(FVector2D(E,N),LandIndices);Tile.KnownWater[At]=OnLand?0:1;float H;if(Cover[Pixel]>127&&Cover[Pixel+3]>127&&OnLand&&SampleData.TrySample(E,N,H)&&FMath::IsFinite(H)){Tile.Heights[At]=H;Tile.Valid[At]=1;Vertices[At].Z=H*100;}}
 TArray<int32> Indices;Indices.Reserve(256*256*6);for(int J=0;J<256;++J)for(int I=0;I<256;++I){int A=J*Grid+I,B=A+1,C=A+Grid,D=C+1;if(Tile.Valid[A]&&Tile.Valid[B]&&Tile.Valid[C]){Indices.Append({A,B,C});}if(Tile.Valid[B]&&Tile.Valid[C]&&Tile.Valid[D])Indices.Append({B,D,C});}
 if(Indices.IsEmpty())return Prepared;
 // Engine uses clockwise fronts: local east is +Y, north +X, so A,B,C fronts up.
 TArray<FVector> Sums;Sums.Init(FVector::ZeroVector,Vertices.Num());for(int I=0;I<Indices.Num();I+=3){int A=Indices[I],B=Indices[I+1],C=Indices[I+2];FVector Normal=FVector::CrossProduct(Vertices[C]-Vertices[A],Vertices[B]-Vertices[A]);Sums[A]+=Normal;Sums[B]+=Normal;Sums[C]+=Normal;}for(int I=0;I<Normals.Num();++I)if(!Sums[I].IsNearlyZero()){Normals[I]=Sums[I].GetSafeNormal();FVector T=FVector::RightVector-Normals[I]*FVector::DotProduct(FVector::RightVector,Normals[I]);Tangents[I]=FProcMeshTangent(T.GetSafeNormal(),false);}
 for(int J=0;J<Grid;++J)for(int I=0;I<Grid;++I){int At=J*Grid+I;if(!Tile.Valid[At])continue;float E=E0+I*Step,N=N0+J*Step,West,East,South,North;if(SampleData.TrySample(E-Step,N,West)&&SampleData.TrySample(E+Step,N,East)&&SampleData.TrySample(E,N-Step,South)&&SampleData.TrySample(E,N+Step,North)){Normals[At]=FVector(-(North-South)/(2*Step),-(East-West)/(2*Step),1).GetSafeNormal();FVector T=FVector::RightVector-Normals[At]*FVector::DotProduct(FVector::RightVector,Normals[At]);Tangents[At]=FProcMeshTangent(T.GetSafeNormal(),false);}}

 TArray64<uint8> Raw;int W=0,H=0;if(!DecodeTerrain(FPaths::Combine(DataRoot,Image.File),Raw,W,H,Decoder))return Prepared;
 float Linear[256];uint8 Encoded[4096];for(int I=0;I<256;++I){float S=I/255.f;Linear[I]=S<=.04045f?S/12.92f:FMath::Pow((S+.055f)/1.055f,2.4f);}for(int I=0;I<4096;++I){float L=I/4095.f,S=L<=.0031308f?12.92f*L:1.055f*FMath::Pow(L,1.f/2.4f)-.055f;Encoded[I]=uint8(FMath::Clamp(FMath::RoundToInt(S*255),0,255));}
 while(true){FPreparedTile::FMip Mip;Mip.Width=W;Mip.Height=H;if(W==1&&H==1){Mip.Pixels=MoveTemp(Raw);Prepared->Mips.Add(MoveTemp(Mip));break;}int NW=FMath::Max(1,W/2),NH=FMath::Max(1,H/2);TArray64<uint8> Next;Next.SetNumUninitialized(int64(NW)*NH*4);for(int Y=0;Y<NH;++Y)for(int X=0;X<NW;++X)for(int C=0;C<4;++C){float Sum=0;for(int DY=0;DY<2;++DY)for(int DX=0;DX<2;++DX){int64 At=(int64(FMath::Min(H-1,Y*2+DY))*W+FMath::Min(W-1,X*2+DX))*4+C;Sum+=C==3?Raw[At]/255.f:Linear[Raw[At]];}Next[(int64(Y)*NW+X)*4+C]=C==3?uint8(Sum*255/4):Encoded[FMath::Clamp(FMath::RoundToInt(Sum*.25f*4095),0,4095)];}Mip.Pixels=MoveTemp(Raw);Prepared->Mips.Add(MoveTemp(Mip));Raw=MoveTemp(Next);W=NW;H=NH;}
 Prepared->Tile=MoveTemp(Tile);Prepared->Vertices=MoveTemp(Vertices);Prepared->Normals=MoveTemp(Normals);Prepared->UV=MoveTemp(UV);Prepared->Tangents=MoveTemp(Tangents);Prepared->Indices=MoveTemp(Indices);Prepared->bSuccess=true;Prepared->PrepareMs=(FPlatformTime::Seconds()-Started)*1000.;return Prepared;
}
bool UFlightlineTerrainScenery::TryRenderedHeight(float E,float N,float& H)const{if(GetOwner())if(auto* Region=GetOwner()->FindComponentByClass<UFlightlineRegionalTerrain>())if(Region->IsReady())return Region->TryHeight(E,N,H);if(!FMath::IsFinite(E)||!FMath::IsFinite(N))return false;for(const auto& T:Tiles){float U=(E-T.Key.X*10000.f)/Step,V=(N-T.Key.Y*10000.f)/Step;if(U<0||V<0||U>256||V>256)continue;int I=FMath::Min(255,FMath::FloorToInt(U)),J=FMath::Min(255,FMath::FloorToInt(V));int A=J*Grid+I,B=A+1,C=A+Grid,D=C+1;float Value;if(TriangleHeight(U-I,V-J,T.Heights[A],T.Heights[B],T.Heights[C],T.Heights[D],Value)){H=Value;return true;}}return false;}
bool UFlightlineTerrainScenery::HasVisualCoverage(float E,float N)const{
 float H;if(TryRenderedHeight(E,N,H))return true;
 if(GetOwner())if(auto* Region=GetOwner()->FindComponentByClass<UFlightlineRegionalTerrain>())if(Region->IsReady()){
 // Known coastal water only inside the existing Boston coastline source bounds.
 if(FMath::Abs(E)>30000||FMath::Abs(N)>30000)return false;TArray<int32> Candidates;for(int I=0;I<Land.Num();++I)Candidates.Add(I);return !IsLand(FVector2D(E,N),Candidates);
 }
 if(!Ocean||!FMath::IsFinite(E)||!FMath::IsFinite(N))return false;
 for(const auto& T:Tiles){const float U=(E-T.Key.X*10000.f)/Step,V=(N-T.Key.Y*10000.f)/Step;if(U<0||V<0||U>256||V>256)continue;const int I=FMath::Min(255,FMath::FloorToInt(U)),J=FMath::Min(255,FMath::FloorToInt(V));const int A=J*Grid+I,B=A+1,C=A+Grid,D=C+1;auto Covered=[&](int At){return (T.Valid.IsValidIndex(At)&&T.Valid[At])||(T.KnownWater.IsValidIndex(At)&&T.KnownWater[At]);};if(U-I+V-J<=1){if(Covered(A)&&Covered(B)&&Covered(C))return true;}else if(Covered(B)&&Covered(C)&&Covered(D))return true;}
 return false;
}
void UFlightlineTerrainScenery::SetWeatherWetness(float Value){if(GetOwner())if(auto* Region=GetOwner()->FindComponentByClass<UFlightlineRegionalTerrain>())if(Region->IsReady()){Region->SetWetness(Value);return;}Wetness=FMath::Clamp(Value,0.f,1.f);for(auto M:Materials)M->SetScalarParameterValue(TEXT("WeatherWetness"),Wetness);}
void UFlightlineTerrainScenery::RebaseExisting(){
 if(RebaseActors.IsEmpty()){for(TActorIterator<AStaticMeshActor> It(GetWorld());It;++It)RebaseActors.Add(*It);RebaseCursor=0;bRebaseAgain=false;}
 else if(RebaseCursor<RebaseActors.Num())bRebaseAgain=true;else RebaseCursor=0;
}
void UFlightlineTerrainScenery::ProcessRebase(double BudgetMilliseconds,int32 QueryBudget){
 const double Started=FPlatformTime::Seconds();int32 Queries=0;
 while(Queries<QueryBudget&&(FPlatformTime::Seconds()-Started)*1000<BudgetMilliseconds){
  if(RebaseCursor>=RebaseActors.Num()){if(bRebaseAgain){bRebaseAgain=false;RebaseCursor=0;}else return;}
  if(RebaseActors.IsEmpty())return;
  auto* Actor=RebaseActors[RebaseCursor].Get();if(!Actor){++RebaseCursor;bAerialChecking=false;continue;}auto* Component=Actor->GetStaticMeshComponent();if(!Component||!Component->GetStaticMesh()){++RebaseCursor;bAerialChecking=false;continue;}const FString Name=Component->GetStaticMesh()->GetName();
  if(Name.StartsWith(TEXT("Aerial"))){
   if(auto* Region=GetOwner()->FindComponentByClass<UFlightlineRegionalTerrain>())if(Region->IsReady()){
    FVector C,E;Actor->GetActorBounds(false,C,E);bool Complete=true;
    // A verified geographic tile publishes complete measured land plus the
    // explicitly classified sea surface. Avoid millions of per-pixel legacy
    // height queries, and never retain coplanar photo-water over the new sea.
    for(int X=-1;X<=1;++X)for(int Y=-1;Y<=1;++Y)Complete&=Region->HasVisualCoverage((C.Y+X*E.Y)/100,(C.X+Y*E.X)/100);
    if(Complete){Actor->SetActorHiddenInGame(true);HiddenOldAerial.Add(Actor);}else if(HiddenOldAerial.Remove(Actor)>0)Actor->SetActorHiddenInGame(false);
    ++RebaseCursor;bAerialChecking=false;continue;
   }
   bool Complete=true;
   if(!bAerialChecking){FVector Center,Extent;Actor->GetActorBounds(false,Center,Extent);const FVector2D Points[]={FVector2D((Center.Y-Extent.Y)/100,(Center.X-Extent.X)/100),FVector2D((Center.Y+Extent.Y)/100,(Center.X-Extent.X)/100),FVector2D((Center.Y-Extent.Y)/100,(Center.X+Extent.X)/100),FVector2D((Center.Y+Extent.Y)/100,(Center.X+Extent.X)/100),FVector2D(Center.Y/100,Center.X/100)};for(auto Point:Points){++Queries;if(!HasVisualCoverage(Point.X,Point.Y)){Complete=false;break;}}if(Complete){AerialE0=FMath::FloorToInt(Points[0].X/Step);AerialE1=FMath::CeilToInt(Points[3].X/Step);AerialN0=FMath::FloorToInt(Points[0].Y/Step);AerialN1=FMath::CeilToInt(Points[3].Y/Step);AerialE=AerialE0;AerialN=AerialN0;bAerialChecking=true;}}
   if(Complete&&bAerialChecking){while(AerialE<=AerialE1&&Queries<QueryBudget&&(FPlatformTime::Seconds()-Started)*1000<BudgetMilliseconds){++Queries;if(!HasVisualCoverage(AerialE*Step,AerialN*Step)){Complete=false;break;}if(++AerialN>AerialN1){AerialN=AerialN0;++AerialE;}}if(Complete&&AerialE<=AerialE1)return;}
   if(Complete){if(!HiddenOldAerial.Contains(Actor)){Actor->SetActorHiddenInGame(true);HiddenOldAerial.Add(Actor);}}else if(HiddenOldAerial.Remove(Actor)>0)Actor->SetActorHiddenInGame(false);bAerialChecking=false;++RebaseCursor;continue;
  }
  ++RebaseCursor;bAerialChecking=false;
  if(!(Name.StartsWith(TEXT("City_"))||Name.StartsWith(TEXT("Building"))||Name.StartsWith(TEXT("Runway"))||Name.StartsWith(TEXT("Taxiway"))||Name.StartsWith(TEXT("Airport"))))continue;
  FVector Center,Extent;Actor->GetActorBounds(false,Center,Extent);float SampleE=Center.Y/100,SampleN=Center.X/100;
  if(Name.StartsWith(TEXT("City_"))){TArray<FString> Parts;Name.ParseIntoArray(Parts,TEXT("_"));if(Parts.Num()>=4){SampleE=(FCString::Atoi(*Parts[1].Replace(TEXT("m"),TEXT("-")))+.5f)*600;SampleN=(FCString::Atoi(*Parts[2].Replace(TEXT("m"),TEXT("-")))+.5f)*600;}}
  else if(Name.StartsWith(TEXT("AirportProps_"))||Name.StartsWith(TEXT("Runway_"))){SampleE=0;SampleN=0;}
  float Height=0;bool HaveHeight=false;for(FVector2D Offset:{FVector2D(0,0),FVector2D(150,0),FVector2D(-150,0),FVector2D(0,150),FVector2D(0,-150)}){++Queries;if(TryRenderedHeight(SampleE+Offset.X,SampleN+Offset.Y,Height)){HaveHeight=true;break;}}
  auto Weak=TWeakObjectPtr<AActor>(Actor);if(!OriginalActorZ.Contains(Weak))OriginalActorZ.Add(Weak,Actor->GetActorLocation().Z);const float Target=OriginalActorZ[Weak]+(HaveHeight?Height*100:0);FVector Location=Actor->GetActorLocation();
  // Both elevation and fallback restoration obey static mobility, and unchanged
  // transforms never invalidate the actor's render state again.
  if(FMath::Abs(Location.Z-Target)>.1f){if(Component->Mobility!=EComponentMobility::Movable)Component->SetMobility(EComponentMobility::Movable);Location.Z=Target;Actor->SetActorLocation(Location,false,nullptr,ETeleportType::TeleportPhysics);}
 }
}
TArray<UFlightlineTerrainScenery::FLand> UFlightlineTerrainScenery::TileLand(FIntPoint Key)const {TArray<FLand> Result;const FBox2D Bounds(FVector2D(Key.X*10000.,Key.Y*10000.),FVector2D((Key.X+1)*10000.,(Key.Y+1)*10000.));for(const auto& Polygon:Land)if(Bounds.Intersect(Polygon.Bounds))Result.Add(Polygon);return Result;}
bool UFlightlineTerrainScenery::BuildTile(FIntPoint Key,const FImage& Image){auto Data=PrepareTile(Key,Image,Root,TileLand(Key),DEMFiles,ImageModule);if(!Data.IsValid()||!Data->bSuccess){FailedTiles.Add(Key);return false;}return CommitTile(Data);}
bool UFlightlineTerrainScenery::CommitTile(const TSharedPtr<FPreparedTile,ESPMode::ThreadSafe>& Data){
 check(IsInGameThread());if(!Data.IsValid()||!Data->bSuccess||Data->Mips.IsEmpty())return false;for(const auto& Existing:Tiles)if(Existing.Key==Data->Tile.Key)return true;const double Started=FPlatformTime::Seconds();const auto& Top=Data->Mips[0];auto* Texture=UTexture2D::CreateTransient(Top.Width,Top.Height,PF_B8G8R8A8);if(!Texture)return false;Texture->SRGB=true;Texture->Filter=TF_Trilinear;Texture->AddressX=TA_Clamp;Texture->AddressY=TA_Clamp;Texture->NeverStream=true;
 for(int32 Level=0;Level<Data->Mips.Num();++Level){const auto& Source=Data->Mips[Level];auto* Mip=Level==0?&Texture->GetPlatformData()->Mips[0]:new FTexture2DMipMap(Source.Width,Source.Height,1);if(Level)Texture->GetPlatformData()->Mips.Add(Mip);Mip->BulkData.Lock(LOCK_READ_WRITE);void* Memory=Mip->BulkData.Realloc(Source.Pixels.Num());FMemory::Memcpy(Memory,Source.Pixels.GetData(),Source.Pixels.Num());Mip->BulkData.Unlock();}Texture->UpdateResource();
 const auto Key=Data->Tile.Key;auto* Mesh=NewObject<UProceduralMeshComponent>(GetOwner());Mesh->SetAbsolute(true,true,true);Mesh->SetMobility(EComponentMobility::Movable);Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);Mesh->SetWorldLocation(FVector(Key.Y*1000000.,Key.X*1000000.,0));Mesh->CreateMeshSection_LinearColor(0,Data->Vertices,Data->Indices,Data->Normals,Data->UV,TArray<FLinearColor>(),Data->Tangents,false);auto* Material=UMaterialInstanceDynamic::Create(TerrainMaterial,this);Material->SetTextureParameterValue(TEXT("BaseTexture"),Texture);Material->SetScalarParameterValue(TEXT("WeatherWetness"),Wetness);Mesh->SetMaterial(0,Material);GetOwner()->AddInstanceComponent(Mesh);Mesh->RegisterComponent();Meshes.Add(Mesh);Textures.Add(Texture);Materials.Add(Material);Tiles.Add(Data->Tile);
 const double CommitMs=(FPlatformTime::Seconds()-Started)*1000.;MaxCommitMs=FMath::Max(MaxCommitMs,CommitMs);UE_LOG(LogTemp,Log,TEXT("TERRAIN_STREAM tile=%d,%d prepare_ms=%.2f commit_ms=%.2f resident=%d failed=%d"),Key.X,Key.Y,Data->PrepareMs,CommitMs,Tiles.Num(),FailedTiles.Num());return true;
}
void UFlightlineTerrainScenery::Refresh(const FIntPoint& Center,bool Synchronous){
 // A one-tile retention band keeps the outgoing measured surface until incoming
 // tiles finish. Never discard all nine old tiles before preparing replacements.
 bool Changed=false;for(int I=Tiles.Num()-1;I>=0;--I)if(FMath::Abs(Tiles[I].Key.X-Center.X)>2||FMath::Abs(Tiles[I].Key.Y-Center.Y)>2){Meshes[I]->DestroyComponent();Meshes.RemoveAt(I);Textures.RemoveAt(I);Materials.RemoveAt(I);Tiles.RemoveAt(I);Changed=true;bAerialChecking=false;}
 LastTile=Center;WorkQueue.Reset();for(int X=-1;X<=1;++X)for(int Y=-1;Y<=1;++Y){const FIntPoint Key=Center+FIntPoint(X,Y);if(FailedTiles.Contains(Key)||!Images.Contains(Key))continue;bool Existing=false;for(const auto& Tile:Tiles)if(Tile.Key==Key){Existing=true;break;}if(Existing)continue;if(Synchronous){Changed|=BuildTile(Key,Images[Key]);}else if(!Preparation.IsValid()||PreparingKey!=Key)WorkQueue.Add(Key);}
 WorkQueue.Sort([Center](const FIntPoint& A,const FIntPoint& B){const FIntPoint DA=A-Center,DB=B-Center;const int32 SA=DA.X*DA.X+DA.Y*DA.Y,SB=DB.X*DB.X+DB.Y*DB.Y;return SA==SB?(A.X==B.X?A.Y<B.Y:A.X<B.X):SA<SB;});if(Changed)RebaseExisting();if(Synchronous)ProcessRebase(MAX_dbl,MAX_int32);if(Ocean){const FVector Position((Center.Y+.5)*1000000,(Center.X+.5)*1000000,-2);if(!Ocean->GetComponentLocation().Equals(Position,.1))Ocean->SetWorldLocation(Position);}
}
void UFlightlineTerrainScenery::PumpStreaming(){
 if(Preparation.IsValid()&&Preparation.IsReady()){auto Data=Preparation.Get();Preparation=TFuture<TSharedPtr<FPreparedTile,ESPMode::ThreadSafe>>();if(!Data.IsValid()||!Data->bSuccess)FailedTiles.Add(PreparingKey);else if(FMath::Abs(Data->Tile.Key.X-LastTile.X)<=2&&FMath::Abs(Data->Tile.Key.Y-LastTile.Y)<=2){if(CommitTile(Data))RebaseExisting();else FailedTiles.Add(Data->Tile.Key);}PreparingKey=FIntPoint(MAX_int32,MAX_int32);
 // Large decoded image/geometry buffers are freed by a worker, not a flight frame.
 Async(EAsyncExecution::ThreadPool,[Release=MoveTemp(Data)]()mutable{Release.Reset();});
 }
 if(!Preparation.IsValid()&&!WorkQueue.IsEmpty()){const auto Key=WorkQueue[0];WorkQueue.RemoveAt(0);if(FailedTiles.Contains(Key)||!Images.Contains(Key))return;PreparingKey=Key;const auto Image=Images[Key];auto Polygons=TileLand(Key);const auto DataRoot=Root;const auto DEM=DEMFiles;auto* Decoder=ImageModule;Preparation=Async(EAsyncExecution::ThreadPool,[Key,Image,DataRoot,DEM,Decoder,Polygons=MoveTemp(Polygons)]()mutable{return PrepareTile(Key,Image,DataRoot,MoveTemp(Polygons),DEM,Decoder);});}
}
void UFlightlineTerrainScenery::TickComponent(float Dt,ELevelTick Type,FActorComponentTickFunction* Function){Super::TickComponent(Dt,Type,Function);if(!bInitialized||!Elevation)return;if(auto* Region=GetOwner()->FindComponentByClass<UFlightlineRegionalTerrain>())if(Region->IsReady()){ProcessRebase();return;}Age+=Dt;if(Age>=1){Age=0;const FVector P=GetOwner()->GetActorLocation();const FIntPoint Center(FMath::FloorToInt(P.Y/1000000),FMath::FloorToInt(P.X/1000000));if(Center!=LastTile)Refresh(Center);}PumpStreaming();ProcessRebase();}
#if WITH_DEV_AUTOMATION_TESTS
#include "Misc/AutomationTest.h"
#include "Materials/Material.h"
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FFlightlineRenderedTerrain,TEXT("Flightline.Terrain.RenderedTriangleConsistency"),EAutomationTestFlags::EditorContext|EAutomationTestFlags::EngineFilter)
bool FFlightlineRenderedTerrain::RunTest(const FString&){float H=-99;TestTrue(TEXT("Southwest triangle accepts point"),UFlightlineTerrainScenery::TriangleHeight(.2f,.3f,10,20,30,80,H));TestTrue(TEXT("Southwest rendered plane barycentric height"),FMath::IsNearlyEqual(H,18.f,.001f));TestTrue(TEXT("Northeast triangle accepts point"),UFlightlineTerrainScenery::TriangleHeight(.8f,.7f,10,20,30,80,H));TestTrue(TEXT("Northeast rendered plane barycentric height"),FMath::IsNearlyEqual(H,52.f,.001f));float Left,Right;UFlightlineTerrainScenery::TriangleHeight(.4f,.6f,10,20,30,80,Left);UFlightlineTerrainScenery::TriangleHeight(.400001f,.6f,10,20,30,80,Right);TestTrue(TEXT("Diagonal triangle boundary continuous"),FMath::Abs(Left-Right)<.001);float Nan=std::numeric_limits<float>::quiet_NaN();TestFalse(TEXT("NoData triangle never returns zero elevation"),UFlightlineTerrainScenery::TriangleHeight(.2,.3,10,Nan,30,80,H));TMap<FIntPoint,FString> NoFiles;FWorkerDEM Worker(NoFiles);TArray<float> Samples;Samples.SetNumUninitialized(Grid*Grid);for(int32 Y=0;Y<Grid;++Y)for(int32 X=0;X<Grid;++X)Samples[Y*Grid+X]=10+X+2*Y;Worker.Cache.Add(FIntPoint(0,0),MoveTemp(Samples));float Sample=-1;TestTrue(TEXT("Worker DEM snapshot samples analytical plane"),Worker.TrySample(Step*.25,Step*.5,Sample));TestTrue(TEXT("Worker bilinear units preserved"),FMath::IsNearlyEqual(Sample,11.25f,.0001f));TestTrue(TEXT("Worker shared-edge fallback remains valid"),Worker.TrySample(10000,0,Sample));TestTrue(TEXT("Worker shared-edge elevation preserved"),FMath::IsNearlyEqual(Sample,266.f,.0001f));Worker.Cache[FIntPoint(0,0)][0]=std::numeric_limits<float>::quiet_NaN();TestFalse(TEXT("Worker NoData never becomes sea-level geometry"),Worker.TrySample(Step*.25,Step*.5,Sample));FVector A(0,0,0),East(0,100,0),North(100,0,0);TestTrue(TEXT("Epic clockwise terrain indices front upward"),FVector::CrossProduct(North-A,East-A).GetSafeNormal().Equals(FVector::UpVector));auto* Visual=NewObject<UFlightlineTerrainScenery>();Visual->Ocean=NewObject<UStaticMeshComponent>(Visual);UFlightlineTerrainScenery::FTile T;T.Key=FIntPoint(0,0);T.Heights.Init(Nan,Grid*Grid);T.Valid.Init(0,Grid*Grid);T.KnownWater.Init(1,Grid*Grid);Visual->Tiles.Add(MoveTemp(T));
TestTrue(TEXT("Mapped resident water permits retirement of flat photo overlay"),Visual->HasVisualCoverage(Step*.2f,Step*.3f));float WaterHeight=123;TestFalse(TEXT("Visual water coverage never fabricates land elevation"),Visual->TryRenderedHeight(Step*.2f,Step*.3f,WaterHeight));TestEqual(TEXT("Unknown physical height is preserved"),WaterHeight,123.f);
Visual->Tiles[0].KnownWater.Init(0,Grid*Grid);TestFalse(TEXT("Unknown land retains fallback imagery"),Visual->HasVisualCoverage(Step*.2f,Step*.3f));TestFalse(TEXT("Outside resident coverage retains fallback imagery"),Visual->HasVisualCoverage(-1000,-1000));
Visual->Tiles[0].KnownWater.Init(1,Grid*Grid);Visual->Ocean=nullptr;TestFalse(TEXT("Water cannot hide imagery when no ocean exists"),Visual->HasVisualCoverage(Step*.2f,Step*.3f));
auto* WaterMaterial=LoadObject<UMaterial>(nullptr,TEXT("/Game/Flightline/Materials/M_MAOcean.M_MAOcean"));if(TestNotNull(TEXT("Stable water material loaded"),WaterMaterial)){TestTrue(TEXT("Water avoids stochastic reflection lighting"),WaterMaterial->GetShadingModels().HasShadingModel(MSM_Unlit));TestEqual(TEXT("Water retains opaque depth occlusion"),WaterMaterial->GetBlendMode(),BLEND_Opaque);}
return true;}
#endif


