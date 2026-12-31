#include "FlightlineCloudScenery.h"
#include "FlightlineRoadTraffic.h"
#include "FlightlineRegionalTerrain.h"
#include "Async/Async.h"
#include "HAL/PlatformTime.h"
#include "Misc/ScopeExit.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "GameFramework/Actor.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Serialization/JsonSerializer.h"
#include "Dom/JsonObject.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "HAL/FileManager.h"
#include "UnrealClient.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "GameFramework/PlayerController.h"
#include "Engine/World.h"
namespace {
TSharedPtr<FJsonObject> ReadTrafficJson(const FString& Path){ FString Text; TSharedPtr<FJsonObject> Object; if(FFileHelper::LoadFileToString(Text,*Path)) FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text),Object); return Object; }
bool RoadPose(const TArray<FVector2D>& Points,const TArray<float>& Distances,float Distance,FVector2D& Position,FVector2D& Tangent){
 if(Points.Num()<2||Distances.Num()!=Points.Num())return false;
 Distance=FMath::Clamp(Distance,0.f,Distances.Last()); int32 I=1;
 while(I<Distances.Num()-1&&Distances[I]<Distance)++I;
 const float Span=Distances[I]-Distances[I-1]; if(Span<.01f)return false;
 Tangent=(Points[I]-Points[I-1]).GetSafeNormal(); Position=FMath::Lerp(Points[I-1],Points[I],(Distance-Distances[I-1])/Span); return true;
}
}
UFlightlineRoadTraffic::UFlightlineRoadTraffic(){PrimaryComponentTick.bCanEverTick=true;}
void UFlightlineRoadTraffic::BeginPlay(){
 Super::BeginPlay();bRequireCoverage=true;bValidation=FParse::Param(FCommandLine::Get(),TEXT("FlightlineTrafficValidation")); DataRoot=FPaths::Combine(FPaths::ProjectDir(),TEXT("SceneryRuntime/Massachusetts/vectors"));if(GetOwner())if(auto* Region=GetOwner()->FindComponentByClass<UFlightlineRegionalTerrain>())if(Region->IsReady())DataRoot=FPaths::Combine(FPaths::ProjectDir(),TEXT("SceneryRuntime/Northeast/ma-vectors"));
 auto Coverage=ReadTrafficJson(FPaths::Combine(DataRoot,TEXT("ground-coverage.json")));const TArray<TSharedPtr<FJsonValue>>* Rectangles=nullptr;if(Coverage.IsValid()&&Coverage->TryGetArrayField(TEXT("rectangles"),Rectangles)){for(const auto& Value:*Rectangles){const auto& R=Value->AsArray();if(R.Num()==4)GroundCoverage.Add(FVector4(R[0]->AsNumber(),R[1]->AsNumber(),R[2]->AsNumber(),R[3]->AsNumber()));}}else UE_LOG(LogTemp,Warning,TEXT("Road traffic ground coverage index missing; cars hidden until rendered ground coverage is provided."));
 auto Index=ReadTrafficJson(FPaths::Combine(DataRoot,TEXT("roads-index.json")));
 if(!Index.IsValid()){UE_LOG(LogTemp,Warning,TEXT("Road traffic: no road index; no fabricated routes."));return;}
 double Size=10000;Index->TryGetNumberField(TEXT("tile_size_m"),Size);TileSize=FMath::Max(100.f,float(Size));
 const TArray<TSharedPtr<FJsonValue>>* Tiles=nullptr;
 if(Index->TryGetArrayField(TEXT("tiles"),Tiles))for(const auto& Value:*Tiles){auto Object=Value->AsObject();if(!Object.IsValid())continue;const TArray<TSharedPtr<FJsonValue>>* XY=nullptr;FString File;if(Object->TryGetArrayField(TEXT("tile"),XY)&&XY->Num()==2&&Object->TryGetStringField(TEXT("file"),File)&&!File.Contains(TEXT("..")))TileFiles.Add(FIntPoint(int32((*XY)[0]->AsNumber()),int32((*XY)[1]->AsNumber())),File);}
 auto Cube=LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Cube.Cube"));
 auto Sphere=LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Sphere.Sphere"));
 auto Material=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Flightline/Materials/M_C172Metal.M_C172Metal"));
 if(!Material)Material=LoadObject<UMaterialInterface>(nullptr,TEXT("/Engine/BasicShapes/BasicShapeMaterial.BasicShapeMaterial"));
 const FLinearColor Colors[]={FLinearColor(.32f,.035f,.02f),FLinearColor(.035f,.09f,.19f),FLinearColor(.55f,.57f,.56f),FLinearColor(.055f,.06f,.065f),FLinearColor(.02f,.035f,.045f),FLinearColor(.012f,.012f,.012f)};
 for(int32 I=0;I<6;++I){auto Mesh=NewObject<UInstancedStaticMeshComponent>(GetOwner());Mesh->SetStaticMesh(I==5?Sphere:Cube);Mesh->SetMobility(EComponentMobility::Movable);Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);Mesh->SetCastShadow(I!=5);Mesh->SetCullDistances(0,450000);auto MID=UMaterialInstanceDynamic::Create(Material,this);MID->SetVectorParameterValue(TEXT("Color"),Colors[I]);MID->SetVectorParameterValue(TEXT("BaseColor"),Colors[I]);Mesh->SetMaterial(0,MID);GetOwner()->AddInstanceComponent(Mesh);Mesh->RegisterComponent();Meshes.Add(Mesh);}
 RefreshRoads(GetOwner()->GetActorLocation());RenderCars();
}
void UFlightlineRoadTraffic::RefreshRoads(const FVector& View){
 // Never wait for disk, JSON or a previous job on the game thread. Keep displaying
 // and moving the current cars until a complete immutable replacement is ready.
 if(PendingRoads.IsValid()||TileFiles.IsEmpty())return;
 const FIntPoint Tile(FMath::FloorToInt(View.Y/100/TileSize),FMath::FloorToInt(View.X/100/TileSize));
 if(Tile==LastTile&&FVector::DistSquared2D(View,LastTrafficCenter)<FMath::Square(100000.f))return;
 LastTile=Tile;LastTrafficCenter=View;TArray<FString> Files;
 for(int32 X=-2;X<=2;++X)for(int32 Y=-2;Y<=2;++Y)
  if(const FString* File=TileFiles.Find(Tile+FIntPoint(X,Y)))Files.Add(FPaths::Combine(DataRoot,*File));
 if(!FlightlineCloud::Ready(Files)){LastTile=FIntPoint(MAX_int32,MAX_int32);return;}const FVector2D Center(View.Y/100,View.X/100);FRoadCache Cache=PreparedCache;
 auto CloudPendingLease=FlightlineCloud::Pin(Files);PendingRoads=Async(EAsyncExecution::ThreadPool,[Files=MoveTemp(Files),Center,CloudPendingLease,Cache=MoveTemp(Cache)](){return PrepareRoads(Files,Center,Cache);});
}
UFlightlineRoadTraffic::FPreparedRoads UFlightlineRoadTraffic::PrepareRoads(const TArray<FString>& Files,FVector2D Center,const FRoadCache& Cache){
 auto CloudLease=FlightlineCloud::Pin(Files);const double Started=FPlatformTime::Seconds();FPreparedRoads Result;TSet<FString> Seen;
 for(const FString& File:Files){
  TSharedPtr<const TArray<FRoad>,ESPMode::ThreadSafe> Source;
  if(const auto* Cached=Cache.Find(File)){Source=*Cached;++Result.CacheHits;}
  else {
   ++Result.FilesRead;TArray<FRoad> Decoded;
   auto Data=ReadTrafficJson(File);const TArray<TSharedPtr<FJsonValue>>* Entries=nullptr;
   if(Data.IsValid()&&Data->TryGetArrayField(TEXT("roads"),Entries)){
 for(const auto& Entry:*Entries){auto Object=Entry->AsObject();if(!Object.IsValid())continue;bool Eligible=false;if(!Object->TryGetBoolField(TEXT("traffic_eligible"),Eligible)||!Eligible)continue;
 // Only explicitly eligible, surface roads. Unknown bridges/tunnels are filtered by the data producer.
 double Facility=0;Object->TryGetNumberField(TEXT("facility"),Facility);if(Facility==3||Facility==4||Facility==11||Facility==12)continue;
 FRoad Road;double Id=0;if(!Object->TryGetStringField(TEXT("id"),Road.Key)){if(!Object->TryGetNumberField(TEXT("id"),Id))continue;Road.Key=FString::Printf(TEXT("%.0f"),Id);}double Part=0;Object->TryGetNumberField(TEXT("part"),Part);Road.Key+=FString::Printf(TEXT(":%d"),int32(Part));
 double Speed=13.4,Operation=2;Object->TryGetNumberField(TEXT("speed_mps"),Speed);Object->TryGetNumberField(TEXT("operation"),Operation);Road.Speed=FMath::Clamp(float(Speed),4.f,33.f);Road.bTwoWay=Operation!=1;if(!Road.bTwoWay)continue;
 const TArray<TSharedPtr<FJsonValue>>* Points=nullptr;if(!Object->TryGetArrayField(TEXT("points"),Points))continue;
 for(const auto& Point:*Points){const auto& XY=Point->AsArray();if(XY.Num()!=2)continue;FVector2D P(XY[0]->AsNumber(),XY[1]->AsNumber());if(!FMath::IsFinite(P.X)||!FMath::IsFinite(P.Y))continue;if(Road.Points.Num()&&FVector2D::Distance(P,Road.Points.Last())<.1)continue;if(Road.Points.Num())Road.Length+=FVector2D::Distance(P,Road.Points.Last());Road.Points.Add(P);Road.Distances.Add(Road.Length);}

    if(Road.Length>=150&&Road.Points.Num()>1)Decoded.Add(MoveTemp(Road));
   }}
   Source=MakeShared<TArray<FRoad>,ESPMode::ThreadSafe>(MoveTemp(Decoded));
  }
  // Bound cache to this request's25 source tiles; immutable arrays can be shared
  // safely with the next job, avoiding reparsing all25 files every kilometre.
  Result.Cache.Add(File,Source);
  for(const FRoad& SourceRoad:*Source){
   if(Seen.Contains(SourceRoad.Key))continue;Seen.Add(SourceRoad.Key);
   double ClosestSquared=MAX_dbl;float Station=0;
   for(int32 I=1;I<SourceRoad.Points.Num();++I){
    const FVector2D A=SourceRoad.Points[I-1],Segment=SourceRoad.Points[I]-A;
    const double Alpha=FMath::Clamp(FVector2D::DotProduct(Center-A,Segment)/Segment.SizeSquared(),0.,1.);
    const double DistanceSquared=(A+Segment*Alpha-Center).SizeSquared();
    if(DistanceSquared<ClosestSquared){ClosestSquared=DistanceSquared;Station=SourceRoad.Distances[I-1]+float(Alpha)*(SourceRoad.Distances[I]-SourceRoad.Distances[I-1]);}
   }
   if(ClosestSquared<=FMath::Square(3500.)){
    const float Radius=FMath::Sqrt(FMath::Max(0.,FMath::Square(3500.)-ClosestSquared));
    const float Minimum=FMath::Max(0.f,Station-Radius),Maximum=FMath::Min(SourceRoad.Length,Station+Radius);
    if(Maximum-Minimum>=100){FRoad Road=SourceRoad;Road.SpawnMin=Minimum;Road.SpawnMax=Maximum;Result.Roads.Add(MoveTemp(Road));}
   }
  }
 }
 // Spawn immutable car records on the worker, not in a downtown presentation frame.
 FRandomStream SpawnRandom{int32(HashCombine(GetTypeHash(FMath::FloorToInt(Center.X/100)),GetTypeHash(FMath::FloorToInt(Center.Y/100))))};
 if(!Result.Roads.IsEmpty()){const int32 Count=FMath::Min(150,Result.Roads.Num()*2);Result.Cars.Reserve(Count);for(int32 I=0;I<Count;++I)for(int32 Attempt=0;Attempt<20;++Attempt){FCar Car;Car.Road=SpawnRandom.RandRange(0,Result.Roads.Num()-1);const auto& Road=Result.Roads[Car.Road];Car.Direction=Road.bTwoWay&&SpawnRandom.FRand()<.5f?-1:1;Car.Distance=SpawnRandom.FRandRange(Road.SpawnMin+15,(Road.SpawnMax>0?Road.SpawnMax:Road.Length)-15);Car.Speed=Road.Speed*SpawnRandom.FRandRange(.85f,1.02f);Car.Color=SpawnRandom.RandRange(0,3);bool Clear=true;for(const auto& Other:Result.Cars)if(Other.Road==Car.Road&&Other.Direction==Car.Direction&&FMath::Abs(Other.Distance-Car.Distance)<30){Clear=false;break;}if(Clear){Result.Cars.Add(Car);break;}}}
 Result.PrepareMS=(FPlatformTime::Seconds()-Started)*1000.;return Result;
}
void UFlightlineRoadTraffic::PollRoads(){
 if(!PendingRoads.IsValid()||!PendingRoads.IsReady())return;
 const double Started=FPlatformTime::Seconds();FPreparedRoads Prepared=PendingRoads.Get();PendingRoads=TFuture<FPreparedRoads>();
 LastPrepareMS=Prepared.PrepareMS;TotalFilesRead+=Prepared.FilesRead;TotalCacheHits+=Prepared.CacheHits;++CompletedLoads;
 auto OldRoads=MoveTemp(Roads);auto OldCache=MoveTemp(PreparedCache);auto OldCars=MoveTemp(Cars);
 PreparedCache=MoveTemp(Prepared.Cache);Roads=MoveTemp(Prepared.Roads);Cars=MoveTemp(Prepared.Cars);RenderCars();
 Async(EAsyncExecution::ThreadPool,[OldRoads=MoveTemp(OldRoads),OldCache=MoveTemp(OldCache),OldCars=MoveTemp(OldCars)](){});
 const double ApplyMS=(FPlatformTime::Seconds()-Started)*1000.;MaxApplyMS=FMath::Max(MaxApplyMS,ApplyMS);
 UE_LOG(LogTemp,Log,TEXT("TRAFFIC_STREAM load=%d routes=%d cars=%d worker_ms=%.3f apply_ms=%.3f files_read=%d cache_hits=%d cached_tiles=%d"),CompletedLoads,Roads.Num(),Cars.Num(),LastPrepareMS,ApplyMS,Prepared.FilesRead,Prepared.CacheHits,PreparedCache.Num());
}
void UFlightlineRoadTraffic::Populate(){
 if(Roads.IsEmpty())return;const int32 Count=FMath::Min(150,Roads.Num()*2);
 for(int32 I=0;I<Count;++I)for(int32 Attempt=0;Attempt<20;++Attempt){FCar Car;Car.Road=Random.RandRange(0,Roads.Num()-1);const FRoad& Road=Roads[Car.Road];Car.Direction=Road.bTwoWay&&Random.FRand()<.5f?-1:1;Car.Distance=Random.FRandRange(Road.SpawnMin+15,(Road.SpawnMax>0?Road.SpawnMax:Road.Length)-15);Car.Speed=Road.Speed*Random.FRandRange(.85f,1.02f);Car.Color=Random.RandRange(0,3);if(HasSpace(Car)){Cars.Add(Car);break;}}
}
bool UFlightlineRoadTraffic::HasSpace(const FCar& Candidate,int32 Ignore) const {for(int32 I=0;I<Cars.Num();++I)if(I!=Ignore&&Cars[I].Road==Candidate.Road&&Cars[I].Direction==Candidate.Direction&&FMath::Abs(Cars[I].Distance-Candidate.Distance)<30)return false;return true;}
bool UFlightlineRoadTraffic::SampleGround(const FVector2D& P,float& Height) const {
 if(GroundSampler)return GroundSampler(P.X,P.Y,Height)&&FMath::IsFinite(Height);
 Height=ElevationSampler?ElevationSampler(P.X,P.Y):0.f;return FMath::IsFinite(Height);
}
bool UFlightlineRoadTraffic::SampleVehicleSurface(const FVector2D& P,float& Height) const {
 if(RoadSurfaceSampler)return RoadSurfaceSampler(P.X,P.Y,Height)&&FMath::IsFinite(Height);
 return SampleGround(P,Height);
}
bool UFlightlineRoadTraffic::HasGround(const FVector2D& P,float Inset) const {
 if(GroundSampler){float Height=0;if(!SampleGround(P,Height))return false;if(Inset>0)for(float X:{-Inset,Inset})for(float Y:{-Inset,Inset})if(!SampleGround(P+FVector2D(X,Y),Height))return false;return true;}
 if(GroundCoverage.IsEmpty())return !bRequireCoverage;for(const FVector4& R:GroundCoverage)if(P.X>=R.X+Inset&&P.Y>=R.Y+Inset&&P.X<=R.Z-Inset&&P.Y<=R.W-Inset)return true;return false;
}
void UFlightlineRoadTraffic::TickComponent(float Dt,ELevelTick Type,FActorComponentTickFunction* Function){
 const double TickStarted=FPlatformTime::Seconds();ON_SCOPE_EXIT{MaxTickMS=FMath::Max(MaxTickMS,(FPlatformTime::Seconds()-TickStarted)*1000.);};
 Super::TickComponent(Dt,Type,Function);if(Meshes.IsEmpty())return;PollRoads();RefreshAge+=Dt;if(RefreshAge>=3){RefreshAge=0;RefreshRoads(GetOwner()->GetActorLocation());}
 GroundRefreshAge+=Dt;if(bPaused&&!bValidation){if(GroundRefreshAge>=1){GroundRefreshAge=0;RenderCars();}return;}
 const TArray<FCar> Previous=Cars;
 for(int32 I=0;I<Cars.Num();++I){auto& Car=Cars[I];const auto& Road=Roads[Car.Road];float Step=FMath::Clamp(Dt,0.f,.1f)*Car.Speed;
  for(int32 J=0;J<Previous.Num();++J)if(I!=J&&Previous[J].Road==Car.Road&&Previous[J].Direction==Car.Direction){const float Gap=(Previous[J].Distance-Previous[I].Distance)*Car.Direction;if(Gap>0)Step=FMath::Min(Step,FMath::Max(0.f,Gap-30));}
  Car.Distance+=Car.Direction*Step;ValidationTravel+=Step;if(Car.Distance<Road.SpawnMin||Car.Distance>(Road.SpawnMax>0?Road.SpawnMax:Road.Length)){for(int32 Attempt=0;Attempt<20;++Attempt){FCar NextCar=Car;NextCar.Road=Random.RandRange(0,Roads.Num()-1);const auto& Next=Roads[NextCar.Road];NextCar.Direction=Next.bTwoWay&&Random.FRand()<.5f?-1:1;NextCar.Distance=NextCar.Direction==1?Next.SpawnMin:(Next.SpawnMax>0?Next.SpawnMax:Next.Length);NextCar.Speed=Next.Speed*Random.FRandRange(.85f,1.02f);if(HasSpace(NextCar,I)){Car=NextCar;break;}}}
 }
 RenderCars();
 if(bValidation){ValidationAge+=Dt;if(!ValidationCamera&&ValidationAge>=8){float BestMargin=-1;FVector Focus=FVector::ZeroVector;bool HasFocus=false;for(const auto& Candidate:Cars){const auto& R=Roads[Candidate.Road];const float Margin=FMath::Min(Candidate.Distance-R.SpawnMin,(R.SpawnMax>0?R.SpawnMax:R.Length)-Candidate.Distance);if(Margin<=BestMargin)continue;FVector2D Position,Tangent;if(!RoadPose(R.Points,R.Distances,Candidate.Distance,Position,Tangent))continue;Tangent*=Candidate.Direction;Position+=FVector2D(Tangent.Y,-Tangent.X)*1.55f;if(!HasGround(Position,20))continue;float Height=0;if(!SampleVehicleSurface(Position,Height))continue;BestMargin=Margin;Focus=FVector(Position.Y*100,Position.X*100,Height*100+72);HasFocus=true;}if(HasFocus)if(auto* Controller=GetWorld()->GetFirstPlayerController()){ValidationCamera=GetWorld()->SpawnActor<ACameraActor>();const FVector Location=Focus+FVector(-7000,-4500,6000);ValidationCamera->SetActorLocation(Location);ValidationCamera->SetActorRotation((Focus-Location).Rotation());auto* Camera=ValidationCamera->GetCameraComponent();Camera->SetFieldOfView(75);Camera->PostProcessSettings.bOverride_MotionBlurAmount=true;Camera->PostProcessSettings.MotionBlurAmount=0;Camera->PostProcessSettings.bOverride_DepthOfFieldFstop=true;Camera->PostProcessSettings.DepthOfFieldFstop=32;Camera->PostProcessSettings.bOverride_DepthOfFieldFocalDistance=true;Camera->PostProcessSettings.DepthOfFieldFocalDistance=(Focus-Location).Size();GetWorld()->Exec(GetWorld(),TEXT("r.DepthOfFieldQuality 0"));Controller->SetViewTarget(ValidationCamera);UE_LOG(LogTemp,Log,TEXT("TRAFFIC_CAMERA x=%.1f y=%.1f z=%.1f targetx=%.1f targety=%.1f margin_m=%.1f"),Location.X,Location.Y,Location.Z,Focus.X,Focus.Y,BestMargin);}}if(ValidationAge>=NextValidationLog){NextValidationLog+=5;UE_LOG(LogTemp,Log,TEXT("TRAFFIC_MOTION seconds=%.2f cars=%d total_travel_m=%.2f first_station_m=%.2f"),ValidationAge,Cars.Num(),ValidationTravel,Cars.Num()?Cars[0].Distance:0);if(ValidationAge>=10&&ValidationAge<21){const FString Image=FPaths::Combine(FPaths::ProjectSavedDir(),TEXT("Validation"),FString::Printf(TEXT("traffic-motion-%d.png"),FMath::RoundToInt(ValidationAge)));FScreenshotRequest::RequestScreenshot(Image,false,false);}if(ValidationAge>=30){auto Report=MakeShared<FJsonObject>();Report->SetNumberField(TEXT("seconds"),ValidationAge);Report->SetNumberField(TEXT("traffic_worker_prepare_ms"),LastPrepareMS);Report->SetNumberField(TEXT("traffic_max_apply_ms"),MaxApplyMS);Report->SetNumberField(TEXT("traffic_max_tick_ms"),MaxTickMS);Report->SetNumberField(TEXT("traffic_max_render_ms"),MaxRenderMS);Report->SetNumberField(TEXT("traffic_completed_loads"),CompletedLoads);Report->SetNumberField(TEXT("traffic_source_files_read"),TotalFilesRead);Report->SetNumberField(TEXT("traffic_cached_tile_hits"),TotalCacheHits);Report->SetNumberField(TEXT("cars"),Cars.Num());int32 RenderedCars=0;for(int32 MeshIndex=0;MeshIndex<4;++MeshIndex)RenderedCars+=Meshes[MeshIndex]->GetInstanceCount();Report->SetNumberField(TEXT("rendered_car_count"),RenderedCars);if(ValidationCamera){const FVector Camera=ValidationCamera->GetActorLocation();Report->SetNumberField(TEXT("camera_world_x_cm"),Camera.X);Report->SetNumberField(TEXT("camera_world_y_cm"),Camera.Y);Report->SetNumberField(TEXT("camera_world_z_cm"),Camera.Z);Report->SetStringField(TEXT("camera"),TEXT("Fixed external diagnostic camera centered on real rendered traffic; aircraft state unchanged."));}Report->SetNumberField(TEXT("total_actual_arc_travel_m"),ValidationTravel);Report->SetBoolField(TEXT("moving"),ValidationTravel>1&&RenderedCars>0);Report->SetStringField(TEXT("scope"),TEXT("Actual component ticks and instance transforms; no fabricated bridge heights, paused aircraft."));FString Json;FJsonSerializer::Serialize(Report,TJsonWriterFactory<>::Create(&Json));const FString Folder=FPaths::Combine(FPaths::ProjectSavedDir(),TEXT("Validation"));IFileManager::Get().MakeDirectory(*Folder,true);FFileHelper::SaveStringToFile(Json,*FPaths::Combine(Folder,TEXT("unreal-road-traffic-motion.json")));FPlatformMisc::RequestExit(false);}}}
}
void UFlightlineRoadTraffic::RenderCars(){
 const double RenderStarted=FPlatformTime::Seconds();ON_SCOPE_EXIT{MaxRenderMS=FMath::Max(MaxRenderMS,(FPlatformTime::Seconds()-RenderStarted)*1000.);};
 if(Meshes.Num()!=6)return;TArray<FTransform> Transforms[6];
 for(const auto& Car:Cars){const auto& Road=Roads[Car.Road];FVector2D P,T;if(!RoadPose(Road.Points,Road.Distances,Car.Distance,P,T))continue;T*=Car.Direction;
 const float Fade=FMath::Clamp(FMath::Min(Car.Distance-Road.SpawnMin,(Road.SpawnMax>0?Road.SpawnMax:Road.Length)-Car.Distance)/25.f,0.f,1.f);if(Fade<.03f)continue;
 // GIS east/north becomes Unreal Y/X. Right-lane offset follows travel direction.
 P+=FVector2D(T.Y,-T.X)*1.55f;if(!HasGround(P,3))continue;float Ground=0;if(!SampleVehicleSurface(P,Ground))continue;
 const FVector Base(P.Y*100,P.X*100,Ground*100);const FQuat Rotation(FVector::UpVector,FMath::Atan2(T.X,T.Y));
 auto Add=[&](int32 Mesh,const FVector& Offset,const FVector& Size){Transforms[Mesh].Add(FTransform(Rotation,Base+Rotation.RotateVector(Offset),Size*Fade));};
 Add(Car.Color,FVector(0,0,72),FVector(4.4,1.78,.72));Add(4,FVector(-20,0,126),FVector(2.25,1.60,.55));
 for(float X:{-140.f,140.f})for(float Y:{-87.f,87.f})Add(5,FVector(X,Y,35),FVector(.66,.24,.66));
 }
 for(int32 I=0;I<6;++I){if(Meshes[I]->GetInstanceCount()==Transforms[I].Num()){if(!Transforms[I].IsEmpty())Meshes[I]->BatchUpdateInstancesTransforms(0,Transforms[I],true,true,true);}else{Meshes[I]->ClearInstances();Meshes[I]->AddInstances(Transforms[I],false,true);}}
}
#if WITH_DEV_AUTOMATION_TESTS
#include "Misc/AutomationTest.h"
#include "Engine/World.h"
#include "Engine/Engine.h"
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FFlightlineRoadMotion,TEXT("Flightline.Scenery.RoadTrafficMotion"),EAutomationTestFlags::EditorContext|EAutomationTestFlags::EngineFilter)
bool FFlightlineRoadMotion::RunTest(const FString&){
 TArray<FVector2D> P={FVector2D(0,0),FVector2D(0,100),FVector2D(100,100)};TArray<float> D={0,100,200};FVector2D Position,Tangent;
 TestTrue(TEXT("A moving vehicle follows the bend rather than a straight chord"),RoadPose(P,D,125,Position,Tangent));TestTrue(TEXT("25 m into eastbound second segment"),Position.Equals(FVector2D(25,100),.01));TestTrue(TEXT("Heading turns east after bend"),Tangent.Equals(FVector2D(1,0),.01));
 // These tests inspect actual CPU instance transforms, not GPU rendering.
 // Keep a normal world scene, but leave these CPU-only components unregistered
 // so they never enqueue render-proxy work. Packaged captures cover GPU rendering.
 const auto Options=UWorld::InitializationValues().AllowAudioPlayback(false).CreatePhysicsScene(false).CreateNavigation(false).CreateAISystem(false);
 UWorld* World=UWorld::CreateWorld(EWorldType::Game,false,NAME_None,nullptr,true,ERHIFeatureLevel::Num,&Options);if(!TestNotNull(TEXT("Traffic world"),World))return false;GEngine->CreateNewWorldContext(EWorldType::Game).SetCurrentWorld(World);
 AActor* Owner=World->SpawnActor<AActor>();auto* Traffic=NewObject<UFlightlineRoadTraffic>(Owner);Owner->AddInstanceComponent(Traffic);Traffic->RegisterComponent();Traffic->RefreshAge=-1000;Traffic->SetElevationSampler([](float,float){return 12.f;});
 auto* Cube=LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Cube.Cube"));for(int32 I=0;I<6;++I){auto* Mesh=NewObject<UInstancedStaticMeshComponent>(Owner);Mesh->SetStaticMesh(Cube);Owner->AddInstanceComponent(Mesh);Traffic->Meshes.Add(Mesh);}
 UFlightlineRoadTraffic::FRoad Road;Road.Points=P;Road.Distances=D;Road.Length=200;Traffic->Roads.Add(Road);UFlightlineRoadTraffic::FCar Car;Car.Distance=50;Car.Speed=20;Traffic->Cars.Add(Car);Car.Distance=90;Car.Speed=1;Traffic->Cars.Add(Car);Traffic->RenderCars();FTransform Initial,Moving,Paused,Resumed;Traffic->Meshes[0]->GetInstanceTransform(0,Initial,true);
 Traffic->SetPaused(false);for(int32 I=0;I<10;++I)Traffic->TickComponent(.1f,LEVELTICK_All,nullptr);Traffic->Meshes[0]->GetInstanceTransform(0,Moving,true);TestTrue(TEXT("Actual runtime instances move after one second"),Moving.GetLocation().X>Initial.GetLocation().X+500);TestTrue(TEXT("Elevation sampler places rendered car at 12m terrain plus body offset"),FMath::IsNearlyEqual(Moving.GetLocation().Z,1272.,.1));TestTrue(TEXT("Faster follower preserves 30m spacing"),Traffic->Cars[1].Distance-Traffic->Cars[0].Distance>=29.99f);
 Traffic->SetPaused(true);Traffic->TickComponent(.1f,LEVELTICK_All,nullptr);Traffic->Meshes[0]->GetInstanceTransform(0,Paused,true);TestTrue(TEXT("Pause freezes instance transform"),Paused.Equals(Moving,.001));Traffic->SetPaused(false);Traffic->TickComponent(.1f,LEVELTICK_All,nullptr);Traffic->Meshes[0]->GetInstanceTransform(0,Resumed,true);TestTrue(TEXT("Resume continues actual instance motion"),Resumed.GetLocation().X>Paused.GetLocation().X);
 Traffic->bRequireCoverage=true;TestFalse(TEXT("Missing production coverage hides cars rather than showing them over a void"),Traffic->HasGround(FVector2D(0,0)));Traffic->GroundCoverage.Add(FVector4(-10,-10,100,100));TestTrue(TEXT("Mapped rendered terrain permits car position"),Traffic->HasGround(FVector2D(50,50)));TestFalse(TEXT("Position outside rendered terrain is excluded"),Traffic->HasGround(FVector2D(101,50)));TestFalse(TEXT("Diagnostic camera excludes edge positions"),Traffic->HasGround(FVector2D(0,50),20));float MeasuredHeight=35;
 Traffic->SetGroundSampler([&MeasuredHeight](float E,float N,float& H){if(E< -5||E>110||N< -5||N>110)return false;H=MeasuredHeight;return true;});
 FTransform TerrainPlaced;Traffic->Meshes[0]->GetInstanceTransform(0,TerrainPlaced,true);
 TestTrue(TEXT("Rendered-ground callback places actual car at measured35m"),FMath::IsNearlyEqual(TerrainPlaced.GetLocation().Z,3572.,.1));
 TestTrue(TEXT("Callback coverage supersedes legacy Boston-only coverage"),Traffic->HasGround(FVector2D(105,50)));
 TestFalse(TEXT("Diagnostic inset tests all four rendered-ground corners"),Traffic->HasGround(FVector2D(0,50),20));
 Traffic->SetPaused(true);MeasuredHeight=42;Traffic->TickComponent(1.1f,LEVELTICK_All,nullptr);Traffic->Meshes[0]->GetInstanceTransform(0,TerrainPlaced,true);
 TestTrue(TEXT("Paused streaming updates height without advancing cars"),FMath::IsNearlyEqual(TerrainPlaced.GetLocation().Z,4272.,.1));
 Traffic->SetRoadSurfaceSampler([](float,float,float& H){H=42.08f;return true;});Traffic->Meshes[0]->GetInstanceTransform(0,TerrainPlaced,true);
 TestTrue(TEXT("Car follows displayed asphalt height rather than underlying terrain"),FMath::IsNearlyEqual(TerrainPlaced.GetLocation().Z,4280.,.1));
 TestTrue(TEXT("Road sampler does not replace broad terrain coverage insets"),Traffic->HasGround(FVector2D(50,50),20));
 Traffic->SetRoadSurfaceSampler([](float,float,float& H){return false;});TestEqual(TEXT("Missing displayed road hides actual car instances"),Traffic->Meshes[0]->GetInstanceCount(),0);
 Traffic->SetRoadSurfaceSampler(TFunction<bool(float,float,float&)>());
 Traffic->SetGroundSampler([](float,float,float& H){H=0;return false;});
 TestEqual(TEXT("Unavailable rendered ground removes actual car instances"),Traffic->Meshes[0]->GetInstanceCount(),0);
 Traffic->SetGroundSampler([](float,float,float& H){H=NAN;return true;});
 TestFalse(TEXT("Invalid callback height fails closed"),Traffic->HasGround(FVector2D(50,50)));
 // Exercise actual asynchronous JSON preparation and cache reuse separately
 // from UObject/terrain callbacks, then a pending future while cars keep moving.
 const FString WorkerFixture=FPaths::Combine(FPaths::ProjectSavedDir(),TEXT("Validation/traffic-worker-fixture.json"));
 IFileManager::Get().MakeDirectory(*FPaths::GetPath(WorkerFixture),true);
 const FString FixtureJson=TEXT(R"({"roads":[{"id":"stream-fixture","part":0,"traffic_eligible":true,"facility":1,"operation":2,"speed_mps":20,"points":[[0,0],[0,100],[100,100]]},{"id":"ineligible","traffic_eligible":false,"points":[[0,0],[200,0]]},{"id":"oneway","traffic_eligible":true,"facility":1,"operation":1,"points":[[0,0],[200,0]]}]})");
 TestTrue(TEXT("Real worker JSON fixture written"),FFileHelper::SaveStringToFile(FixtureJson,*WorkerFixture));
 TArray<FString> WorkerFiles={WorkerFixture};
 auto PrepareFuture=Async(EAsyncExecution::ThreadPool,[WorkerFiles](){return UFlightlineRoadTraffic::PrepareRoads(WorkerFiles,FVector2D(0,0),UFlightlineRoadTraffic::FRoadCache());});
 const bool Ready=PrepareFuture.WaitFor(FTimespan::FromSeconds(2));TestTrue(TEXT("Tiny asynchronous source fixture finishes within2seconds"),Ready);
 if(!Ready){Owner->Destroy();World->DestroyWorld(false);GEngine->DestroyWorldContext(World);return false;}
 auto Prepared=PrepareFuture.Get();
 TestEqual(TEXT("Worker reads one source file"),Prepared.FilesRead,1);
 TestEqual(TEXT("Worker keeps only eligible two-way surface road"),Prepared.Roads.Num(),1);
 if(Prepared.Roads.Num())TestEqual(TEXT("Worker preserves source route and part identity"),Prepared.Roads[0].Key,FString(TEXT("stream-fixture:0")));
 TestTrue(TEXT("Worker prepares spawn records before presentation handover"),Prepared.Cars.Num()>0);
 for(int I=0;I<Prepared.Cars.Num();++I){const auto& PreparedCar=Prepared.Cars[I];TestTrue(TEXT("Prepared car references current immutable road batch"),Prepared.Roads.IsValidIndex(PreparedCar.Road));TestTrue(TEXT("Prepared vehicle speed finite and positive"),FMath::IsFinite(PreparedCar.Speed)&&PreparedCar.Speed>0);for(int J=0;J<I;++J)if(Prepared.Cars[J].Road==PreparedCar.Road&&Prepared.Cars[J].Direction==PreparedCar.Direction)TestTrue(TEXT("Worker spawn spacing preserved"),FMath::Abs(Prepared.Cars[J].Distance-PreparedCar.Distance)>=30);}
 auto WarmFuture=Async(EAsyncExecution::ThreadPool,[WorkerFiles,Cache=Prepared.Cache](){return UFlightlineRoadTraffic::PrepareRoads(WorkerFiles,FVector2D(100000,100000),Cache);});
 const bool WarmReady=WarmFuture.WaitFor(FTimespan::FromSeconds(2));TestTrue(TEXT("Warm asynchronous fixture finishes within2seconds"),WarmReady);
 if(!WarmReady){Owner->Destroy();World->DestroyWorld(false);GEngine->DestroyWorldContext(World);return false;}
 auto Warm=WarmFuture.Get();
 TestEqual(TEXT("Cached refresh performs zero file reads"),Warm.FilesRead,0);
 TestEqual(TEXT("Cached refresh reuses parsed tile"),Warm.CacheHits,1);
 TestEqual(TEXT("Cached geometry is reselected for new view, not stale route list"),Warm.Roads.Num(),0);
 const int32 PriorCars=Traffic->Cars.Num();const float PriorStation=Traffic->Cars[0].Distance;
 TPromise<UFlightlineRoadTraffic::FPreparedRoads> Replacement;
 Traffic->PendingRoads=Replacement.GetFuture();Traffic->SetPaused(false);Traffic->TickComponent(.05f,LEVELTICK_All,nullptr);
 TestEqual(TEXT("Pending route load retains existing car set"),Traffic->Cars.Num(),PriorCars);
 TestTrue(TEXT("Existing cars continue moving while replacement is pending"),Traffic->Cars[0].Distance>PriorStation);
 Replacement.SetValue(MoveTemp(Prepared));Traffic->PollRoads();
 TestEqual(TEXT("Ready immutable replacement is handed off once"),Traffic->CompletedLoads,1);
 TestFalse(TEXT("Consumed route future is cleared"),Traffic->PendingRoads.IsValid());
 TestEqual(TEXT("Source cache remains bounded to requested tiles"),Traffic->PreparedCache.Num(),1);
 Owner->Destroy();World->DestroyWorld(false);GEngine->DestroyWorldContext(World);return true;
}
#endif









