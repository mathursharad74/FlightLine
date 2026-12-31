#include "FlightlineCloudScenery.h"
#include "FlightlineTerrainElevation.h"
#include "Dom/JsonObject.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#if WITH_DEV_AUTOMATION_TESTS
#include "Misc/AutomationTest.h"
#include "HAL/FileManager.h"
#endif

UFlightlineTerrainElevation::UFlightlineTerrainElevation(){PrimaryComponentTick.bCanEverTick=false;}
void UFlightlineTerrainElevation::BeginPlay(){Super::BeginPlay();if(!bAttemptedInitialization) Initialize();}

bool UFlightlineTerrainElevation::Initialize(const FString& OptionalRoot)
{
 bAttemptedInitialization=true;TileFiles.Reset();Cache.Reset();UseCounter=0;
 Root=OptionalRoot.IsEmpty()?FPaths::Combine(FPaths::ProjectDir(),TEXT("SceneryRuntime/Massachusetts/elevation")):OptionalRoot;
 Root=FPaths::ConvertRelativePathToFull(Root);
 FString Text;TSharedPtr<FJsonObject> Index;
 if(!FFileHelper::LoadFileToString(Text,*FPaths::Combine(Root,TEXT("index.json")))
   ||!FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text),Index)||!Index.IsValid())return false;
 double GridValue=0,TileValue=0,Spacing=0;
 if(!Index->TryGetNumberField(TEXT("grid_samples"),GridValue)||!Index->TryGetNumberField(TEXT("tile_size_m"),TileValue)
   ||!Index->TryGetNumberField(TEXT("sample_spacing_m"),Spacing)||GridValue!=257||TileValue!=10000
   ||FMath::Abs(Spacing-TileValue/(GridValue-1))>.000001)return false;
 Grid=int32(GridValue);TileSize=TileValue;Step=Spacing;
 const TArray<TSharedPtr<FJsonValue>>* Rows=nullptr;
 if(!Index->TryGetArrayField(TEXT("tiles"),Rows))return false;
 for(const auto& Value:*Rows)
 {
  const TSharedPtr<FJsonObject>* Row=nullptr;if(!Value->TryGetObject(Row))continue;
  const TArray<TSharedPtr<FJsonValue>>* Tile=nullptr;FString File;
  if(!(*Row)->TryGetArrayField(TEXT("tile"),Tile)||Tile->Num()!=2||!(*Row)->TryGetStringField(TEXT("file"),File))continue;
  double X=0,Y=0;if(!(*Tile)[0]->TryGetNumber(X)||!(*Tile)[1]->TryGetNumber(Y)
    ||!FMath::IsFinite(X)||!FMath::IsFinite(Y)||FMath::Abs(X)>1000||FMath::Abs(Y)>1000
    ||X!=FMath::FloorToDouble(X)||Y!=FMath::FloorToDouble(Y))continue;
  // Data is bundled locally. Refuse traversal/absolute paths from malformed metadata.
  if(!FPaths::IsRelative(File)||File.Contains(TEXT(".."))||File.Contains(TEXT(":")))continue;
  TileFiles.Add(FIntPoint(int32(X),int32(Y)),FPaths::Combine(Root,File));
 }
 return !TileFiles.IsEmpty();
}

const UFlightlineTerrainElevation::FCachedTile* UFlightlineTerrainElevation::GetTile(FIntPoint Tile)
{
 if(FCachedTile* Found=Cache.Find(Tile)){Found->LastUse=++UseCounter;return Found;}
 const FString* File=TileFiles.Find(Tile);if(!File)return nullptr;if(!FlightlineCloud::Ready({*File}))return nullptr;auto CloudLease=FlightlineCloud::Pin({*File});
 if(Cache.Num()>=16)
 {
  FIntPoint Oldest=Cache.CreateConstIterator().Key();uint64 Age=MAX_uint64;
  for(const auto& Entry:Cache)if(Entry.Value.LastUse<Age){Age=Entry.Value.LastUse;Oldest=Entry.Key;}
  Cache.Remove(Oldest);
 }
 FCachedTile Loaded;Loaded.LastUse=++UseCounter;
 TArray<uint8> Bytes;
 if(FFileHelper::LoadFileToArray(Bytes,**File)&&Bytes.Num()==Grid*Grid*int32(sizeof(float)))
 {
  Loaded.Samples.SetNumUninitialized(Grid*Grid);
  static_assert(PLATFORM_LITTLE_ENDIAN,"Elevation F32 decoder requires little-endian platform");
  FMemory::Memcpy(Loaded.Samples.GetData(),Bytes.GetData(),Bytes.Num());Loaded.bAvailable=true;
 }
 // Remember failed file loads too; don't repeat disk probes every frame.
 Cache.Add(Tile,MoveTemp(Loaded));return Cache.Find(Tile);
}

bool UFlightlineTerrainElevation::TryTile(FIntPoint Tile,double EastM,double NorthM,float& HeightM)
{
 const double U=(EastM-double(Tile.X)*TileSize)/Step,V=(NorthM-double(Tile.Y)*TileSize)/Step;
 constexpr double EdgeTolerance=.000001;
 if(U<-EdgeTolerance||V<-EdgeTolerance||U>Grid-1+EdgeTolerance||V>Grid-1+EdgeTolerance)return false;
 const FCachedTile* Data=GetTile(Tile);if(!Data||!Data->bAvailable)return false;
 const double CU=FMath::Clamp(U,0.,double(Grid-1)),CV=FMath::Clamp(V,0.,double(Grid-1));
 const int32 I=FMath::Min(Grid-2,FMath::FloorToInt(CU)),J=FMath::Min(Grid-2,FMath::FloorToInt(CV));
 const float A=Data->Samples[J*Grid+I],B=Data->Samples[J*Grid+I+1];
 const float C=Data->Samples[(J+1)*Grid+I],D=Data->Samples[(J+1)*Grid+I+1];
 if(!FMath::IsFinite(A)||!FMath::IsFinite(B)||!FMath::IsFinite(C)||!FMath::IsFinite(D))return false;
 const double TX=CU-I,TY=CV-J;
 const double Result=(1-TY)*((1-TX)*A+TX*B)+TY*((1-TX)*C+TX*D);
 if(!FMath::IsFinite(Result))return false;
 HeightM=float(Result);return true;
}

bool UFlightlineTerrainElevation::TrySample(double EastM,double NorthM,float& HeightM)
{
 if(!FMath::IsFinite(EastM)||!FMath::IsFinite(NorthM)||FMath::Abs(EastM)>1.e7||FMath::Abs(NorthM)>1.e7)return false;
 if(!bAttemptedInitialization&&!Initialize())return false;
 const FIntPoint Primary(FMath::FloorToInt(EastM/TileSize),FMath::FloorToInt(NorthM/TileSize));
 if(TryTile(Primary,EastM,NorthM,HeightM))return true;
 // At shared edges a neighbor may have measured pixels when export coverage on
 // one side is sparse. Neighbor queries are accepted only within the same bounds.
 for(int32 Y=-1;Y<=1;++Y)for(int32 X=-1;X<=1;++X)
  if((X||Y)&&TryTile(Primary+FIntPoint(X,Y),EastM,NorthM,HeightM))return true;
 return false;
}

#if WITH_DEV_AUTOMATION_TESTS
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FFlightlineElevationSampling,"Flightline.Terrain.ElevationSampling",
 EAutomationTestFlags::EditorContext|EAutomationTestFlags::EngineFilter)
bool FFlightlineElevationSampling::RunTest(const FString& Parameters)
{
 // This fixture deliberately exercises missing indexed terrain files. Require that diagnostic without hiding unrelated warnings.
 AddExpectedMessagePlain(TEXT("ElevationSamplerFixture/missing.f32"),ELogVerbosity::Warning,EAutomationExpectedMessageFlags::Contains,0);
 const FString Fixture=FPaths::Combine(FPaths::ProjectSavedDir(),TEXT("Validation/ElevationSamplerFixture"));
 IFileManager::Get().MakeDirectory(*Fixture,true);
 // A sloping surveyed-like test surface: 10 m + 1 m per grid-column + 2 m per grid-row.
 // Its analytical height is independent of the runtime interpolation implementation.
 TArray<float> Samples;Samples.SetNumUninitialized(257*257);
 for(int32 J=0;J<257;++J)for(int32 I=0;I<257;++I)Samples[J*257+I]=10.f+I+2.f*J;
 auto Save=[&](FString Name,const TArray<float>& Data){
  TArray<uint8> Bytes;Bytes.Append(reinterpret_cast<const uint8*>(Data.GetData()),Data.Num()*sizeof(float));
  return FFileHelper::SaveArrayToFile(Bytes,*FPaths::Combine(Fixture,Name));};
 TestTrue(TEXT("Numeric fixture written"),Save(TEXT("west.f32"),Samples));
 TArray<float> Neighbor=Samples;
 for(float& Value:Neighbor)Value+=256;
 TestTrue(TEXT("Shared-edge neighbor written"),Save(TEXT("east.f32"),Neighbor));
 TArray<float> Unavailable=Samples;for(float& Value:Unavailable)Value=NAN;
 TestTrue(TEXT("NoData fixture written"),Save(TEXT("nodata.f32"),Unavailable));
 FString Rows;
 for(int32 I=-1;I<18;++I)
 {
  if(!Rows.IsEmpty())Rows+=TEXT(",");
  const FString File=I==-1?TEXT("nodata.f32"):I==0?TEXT("west.f32"):I==1?TEXT("east.f32"):TEXT("missing.f32");
  Rows+=FString::Printf(TEXT("{\"tile\":[%d,0],\"file\":\"%s\"}"),I,*File);
 }
 const FString Manifest=TEXT("{\"tile_size_m\":10000,\"grid_samples\":257,\"sample_spacing_m\":39.0625,\"tiles\":[")+Rows+TEXT("]}");
 TestTrue(TEXT("Fixture manifest written"),FFileHelper::SaveStringToFile(Manifest,*FPaths::Combine(Fixture,TEXT("index.json"))));
 UFlightlineTerrainElevation* Sampler=NewObject<UFlightlineTerrainElevation>();
 TestTrue(TEXT("Explicit fixture initializes"),Sampler->Initialize(Fixture));
 float H=-999;
 TestTrue(TEXT("Bilinear interior query"),Sampler->TrySample(39.0625*12.25,39.0625*7.5,H));
 TestTrue(TEXT("Matches analytical sloping surface"),FMath::Abs(H-37.25f)<.0001f);
 TestTrue(TEXT("Exact east boundary resolves"),Sampler->TrySample(10000,39.0625*7.5,H));
 TestTrue(TEXT("Shared-edge height agrees"),FMath::Abs(H-281.f)<.0001f);
 // At x=0 the west tile is NoData, east tile is measured: legitimate fallback.
 TestTrue(TEXT("NoData border uses measured neighbor"),Sampler->TrySample(-.000001,39.0625*7.5,H));
 H=123.5;
 TestFalse(TEXT("NoData interior unavailable"),Sampler->TrySample(-5000,5000,H));
 TestEqual(TEXT("Failure preserves caller altitude"),H,123.5f);
 TestFalse(TEXT("Absent tile unavailable"),Sampler->TrySample(5000,-5000,H));
 TestFalse(TEXT("Missing binary unavailable"),Sampler->TrySample(25000,5000,H));
 TestFalse(TEXT("Nonfinite query rejected"),Sampler->TrySample(NAN,5000,H));
 for(int32 I=0;I<18;++I)Sampler->TrySample(I*10000+5000,5000,H);
 TestTrue(TEXT("Tile cache remains bounded at 16"),Sampler->GetCachedTileCount()<=16);
 TestTrue(TEXT("Evicted measured tile reloads"),Sampler->TrySample(39.0625*12.25,39.0625*7.5,H));
 TestTrue(TEXT("Reload preserves analytical elevation"),FMath::Abs(H-37.25f)<.0001f);
 const FString MeasuredRoot=FPaths::Combine(FPaths::ProjectDir(),TEXT("SourceAssets/Massachusetts/elevation"));
 if(FPaths::FileExists(FPaths::Combine(MeasuredRoot,TEXT("index.json"))))
 {
  TestTrue(TEXT("Measured source index initializes"),Sampler->Initialize(MeasuredRoot));
  struct FCheck{const TCHAR* Name;double Lon,Lat,IndependentSourceHeight;};
  // Separate identify requests stored in elevation/validation establish these
  // meter-unit reference values. A coarse mesh can differ on slopes.
  const FCheck Checks[]={{TEXT("Logan"),-71.009,42.364,3},{TEXT("Greylock"),-73.166,42.637,1063},
    {TEXT("Wachusett"),-71.887,42.489,611},{TEXT("Nantucket"),-70.095,41.282,0}};
  for(const FCheck& Check:Checks)
  {
   const double E=(Check.Lon+71.01179388888889)*82300,N=(Check.Lat-42.35105816666667)*111320-800;
   const bool Valid=Sampler->TrySample(E,N,H);
   TestTrue(FString::Printf(TEXT("Measured coverage: %s"),Check.Name),Valid);
   if(Valid)TestTrue(FString::Printf(TEXT("Independent source height within mesh tolerance: %s"),Check.Name),
     FMath::Abs(double(H)-Check.IndependentSourceHeight)<5.);
  }
 }
 return true;
}
#endif
