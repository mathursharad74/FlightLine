#include "FlightlineCloudScenery.h"
#include "FlightlineMiniMap.h"
#include "FlightlineGeodesy.h"
#include "FlightlineCityScenery.h"
#include "FlightlinePawn.h"
#include "Engine/Canvas.h"
#include "Engine/Texture2D.h"
#include "Engine/Engine.h"
#include "CanvasItem.h"
#include "IImageWrapper.h"
#include "IImageWrapperModule.h"
#include "Modules/ModuleManager.h"
#include "Misc/Paths.h"
#include "Misc/FileHelper.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "Async/Async.h"
#include "Misc/AutomationTest.h"

UFlightlineMiniMap::UFlightlineMiniMap(){PrimaryComponentTick.bCanEverTick=true;PrimaryComponentTick.TickInterval=.2f;}
void UFlightlineMiniMap::BeginPlay(){Super::BeginPlay();FModuleManager::LoadModuleChecked<IImageWrapperModule>(TEXT("ImageWrapper"));Enabled=!FParse::Param(FCommandLine::Get(),TEXT("FlightlineNoMiniMap"));}
FVector2D UFlightlineMiniMap::MapPoint(double Lat,double Lon,double CL,double CO,float Pixels,double Range){return FVector2D(Pixels*.5+(Lon-CO)*111320*FMath::Cos(FMath::DegreesToRadians(CL))*Pixels/(2*Range),Pixels*.5-(Lat-CL)*111320*Pixels/(2*Range));}
void UFlightlineMiniMap::TickComponent(float Dt,ELevelTick T,FActorComponentTickFunction* F){
 Super::TickComponent(Dt,T,F);const auto* Plane=Cast<AFlightlinePawn>(GetOwner());if(!Enabled||!Plane||Plane->IsVRRequested())return;
 const FVector P=GetOwner()->GetActorLocation();if(!FlightlineGeo::Unproject(P.Y/100,P.X/100,Latitude,Longitude))return;
 PlaceAge+=Dt;if(PlaceAge>=2){PlaceAge=0;double Best=DBL_MAX;if(auto* Cities=GetOwner()->FindComponentByClass<UFlightlineCityScenery>())for(const auto& C:Cities->Catalogue()){if(C.Population<5000)continue;const double D=FVector2D::DistSquared(FVector2D(C.E,C.N),FVector2D(P.Y/100,P.X/100));if(D<Best){Best=D;Place=C.Name+TEXT(", ")+C.Jurisdiction;PlaceDistanceKm=FMath::Sqrt(D)/1000;}}}
 TArray<FIntPoint> Wanted;const double DX=9000/(111320*FMath::Cos(FMath::DegreesToRadians(Latitude))),DY=9000/111320.;
 for(int X=FMath::FloorToInt((Longitude-DX)*8);X<=FMath::FloorToInt((Longitude+DX)*8);++X)for(int Y=FMath::FloorToInt((Latitude-DY)*8);Y<=FMath::FloorToInt((Latitude+DY)*8);++Y)Wanted.Add(FIntPoint(X,Y));
 for(auto It=Cache.CreateIterator();It;++It)if(!Wanted.Contains(It.Key())){Owned.Remove(It.Value());It.RemoveCurrent();}
 for(auto It=Missing.CreateIterator();It;++It)if(!Wanted.Contains(*It))It.RemoveCurrent();
 if(Pending.IsValid()&&Pending.IsReady()){auto Tile=Pending.Get();Pending=TFuture<TSharedPtr<FTile,ESPMode::ThreadSafe>>();if(Wanted.Contains(Tile->Key)){if(Tile->Pixels.Num()){auto* Texture=UTexture2D::CreateTransient(Tile->W,Tile->H,PF_B8G8R8A8);Texture->SRGB=true;Texture->NeverStream=true;Texture->Filter=TF_Bilinear;Texture->AddressX=TA_Clamp;Texture->AddressY=TA_Clamp;auto& Mip=Texture->GetPlatformData()->Mips[0];void* Data=Mip.BulkData.Lock(LOCK_READ_WRITE);FMemory::Memcpy(Data,Tile->Pixels.GetData(),Tile->Pixels.Num());Mip.BulkData.Unlock();Texture->UpdateResource();Owned.Add(Texture);Cache.Add(Tile->Key,Texture);}else Missing.Add(Tile->Key);}}
 if(!Pending.IsValid()){Wanted.Sort([this](FIntPoint A,FIntPoint B){auto D=[this](FIntPoint K){return FMath::Square((K.X+.5)/8.-Longitude)+FMath::Square((K.Y+.5)/8.-Latitude);};return D(A)<D(B);});for(const auto Key:Wanted)if(!Cache.Contains(Key)&&!Missing.Contains(Key)){
  const FString Root=FPaths::ProjectDir();const FString CloudName=FString::Printf(TEXT("%d_%d.png"),Key.X,Key.Y);if(!FlightlineCloud::Ready({Root/TEXT("SceneryRuntime/Northeast/imagery")/CloudName,Root/TEXT("SceneryRuntime/TerrainColor/tiles")/CloudName}))continue;auto CloudPendingLease=FlightlineCloud::Pin({Root/TEXT("SceneryRuntime/Northeast/imagery")/CloudName,Root/TEXT("SceneryRuntime/TerrainColor/tiles")/CloudName});Pending=Async(EAsyncExecution::ThreadPool,[Root,Key,CloudPendingLease](){TSharedPtr<FTile,ESPMode::ThreadSafe> Tile=MakeShared<FTile,ESPMode::ThreadSafe>();Tile->Key=Key;const FString Name=FString::Printf(TEXT("%d_%d.png"),Key.X,Key.Y);auto CloudLease=FlightlineCloud::Pin({Root/TEXT("SceneryRuntime/Northeast/imagery")/Name,Root/TEXT("SceneryRuntime/TerrainColor/tiles")/Name});FString Path=Root/TEXT("SceneryRuntime/Northeast/imagery")/Name;if(!FPaths::FileExists(Path))Path=Root/TEXT("SceneryRuntime/TerrainColor/tiles")/Name;TArray<uint8> Bytes;if(!FFileHelper::LoadFileToArray(Bytes,*Path))return Tile;auto& Module=FModuleManager::GetModuleChecked<IImageWrapperModule>(TEXT("ImageWrapper"));auto W=Module.CreateImageWrapper(EImageFormat::PNG);if(!W.IsValid()||!W->SetCompressed(Bytes.GetData(),Bytes.Num())||!W->GetRaw(ERGBFormat::BGRA,8,Tile->Pixels))return Tile;Tile->W=W->GetWidth();Tile->H=W->GetHeight();while(Tile->W>128||Tile->H>128){const int NW=FMath::Max(1,Tile->W/2),NH=FMath::Max(1,Tile->H/2);TArray64<uint8> Next;Next.SetNumUninitialized(int64(NW)*NH*4);for(int Y=0;Y<NH;++Y)for(int X=0;X<NW;++X)for(int C=0;C<4;++C){int Sum=0;for(int DY=0;DY<2;++DY)for(int DX=0;DX<2;++DX)Sum+=Tile->Pixels[(int64(FMath::Min(Tile->H-1,Y*2+DY))*Tile->W+FMath::Min(Tile->W-1,X*2+DX))*4+C];Next[(int64(Y)*NW+X)*4+C]=Sum/4;}Tile->Pixels=MoveTemp(Next);Tile->W=NW;Tile->H=NH;}
 // Preserve real aerial detail and fill uncovered photo pixels with the existing coarser satellite image.
 const FString Fallback=Root/TEXT("SceneryRuntime/TerrainColor/tiles")/Name;if(Path!=Fallback){TArray<uint8> FB;TArray64<uint8> FR;if(FFileHelper::LoadFileToArray(FB,*Fallback)){auto FW=Module.CreateImageWrapper(EImageFormat::PNG);if(FW.IsValid()&&FW->SetCompressed(FB.GetData(),FB.Num())&&FW->GetRaw(ERGBFormat::BGRA,8,FR)){const int SW=FW->GetWidth(),SH=FW->GetHeight();for(int Y=0;Y<Tile->H;++Y)for(int X=0;X<Tile->W;++X){const int64 I=(int64(Y)*Tile->W+X)*4,J=(int64(FMath::Min(SH-1,Y*SH/Tile->H))*SW+FMath::Min(SW-1,X*SW/Tile->W))*4;const int Alpha=Tile->Pixels[I+3];for(int C=0;C<3;++C)Tile->Pixels[I+C]=(Tile->Pixels[I+C]*Alpha+FR[J+C]*(255-Alpha)+127)/255;Tile->Pixels[I+3]=255;}}}}return Tile;});break;
 }}
}
void UFlightlineMiniMap::Draw(UCanvas* C,float Heading){
 if(!Enabled||!C)return;++Frames;const float Size=FMath::Clamp(C->ClipX*.17f,170.f,250.f),X=C->ClipX-Size-16,Y=66,Top=Y+22;
 auto Rect=[&](FVector2D P,FVector2D S,FLinearColor Color){FCanvasTileItem I(P,S,Color);I.BlendMode=SE_BLEND_Translucent;C->DrawItem(I);};
 auto Text=[&](FString S,float TX,float TY,float Scale=.8f){FCanvasTextItem I(FVector2D(TX,TY),FText::FromString(S),GEngine->GetSmallFont(),FLinearColor::White);I.Scale=FVector2D(Scale);I.EnableShadow(FLinearColor::Black);C->DrawItem(I);};
 Rect(FVector2D(X-4,Y-4),FVector2D(Size+8,Size+66),FLinearColor(.006,.012,.02,.94));Rect(FVector2D(X,Top),FVector2D(Size,Size),FLinearColor(.035,.055,.07,1));
 for(const auto& Row:Cache){const auto A=MapPoint((Row.Key.Y+1)/8.,Row.Key.X/8.,Latitude,Longitude,Size),B=MapPoint(Row.Key.Y/8.,(Row.Key.X+1)/8.,Latitude,Longitude,Size);const FVector2D L(FMath::Clamp(A.X,0.,double(Size)),FMath::Clamp(A.Y,0.,double(Size))),R(FMath::Clamp(B.X,0.,double(Size)),FMath::Clamp(B.Y,0.,double(Size)));if(R.X<=L.X||R.Y<=L.Y)continue;C->K2_DrawTexture(Row.Value,FVector2D(X,Top)+L,R-L,(L-A)/(B-A),(R-L)/(B-A),FLinearColor::White,BLEND_Translucent);}
 const FVector2D Center(X+Size*.5,Top+Size*.5),V=HeadingVector(Heading),Side(-V.Y,V.X);const FVector2D A=Center+V*12,B=Center-V*8+Side*7,D=Center-V*8-Side*7;
 for(const auto Pair:TArray<TPair<FVector2D,FVector2D>>{{A,B},{B,D},{D,A}}){C->K2_DrawLine(Pair.Key,Pair.Value,5,FLinearColor::Black);C->K2_DrawLine(Pair.Key,Pair.Value,2.5,FLinearColor(1,.85,.12));}
 C->K2_DrawLine(FVector2D(X+10,Top+Size-12),FVector2D(X+10+Size*5000/18000,Top+Size-12),3,FLinearColor::White);
 Text(TEXT("MAP  N ^  /  18 km"),X+5,Y);Text(TEXT("5 km"),X+10,Top+Size-31,.7f);
 Text(FString::Printf(TEXT("%.4f  %.4f  /  %03.0f deg"),Latitude,Longitude,Heading),X+4,Top+Size+5,.75f);
 Text(Place.IsEmpty()?TEXT("Loading local map"):FString::Printf(TEXT("%s  %.1f km"),*Place,PlaceDistanceKm),X+4,Top+Size+23,.72f);
 if(Cache.IsEmpty())Text(Missing.Num()?TEXT("No local imagery"):TEXT("Loading imagery..."),X+12,Top+35);
}
#if WITH_DEV_AUTOMATION_TESTS
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FFlightlineMapGeography,"Flightline.Navigation.PositionMap",EAutomationTestFlags::EditorContext|EAutomationTestFlags::EngineFilter)
bool FFlightlineMapGeography::RunTest(const FString&){const auto Center=UFlightlineMiniMap::MapPoint(42,-71,42,-71,200);TestTrue(TEXT("Ownship is centered"),Center.Equals(FVector2D(100,100),.001));TestTrue(TEXT("North goes up"),UFlightlineMiniMap::MapPoint(42.01,-71,42,-71,200).Y<100);TestTrue(TEXT("East goes right"),UFlightlineMiniMap::MapPoint(42,-70.99,42,-71,200).X>100);TestTrue(TEXT("North heading points up"),UFlightlineMiniMap::HeadingVector(0).Equals(FVector2D(0,-1),.001));TestTrue(TEXT("East heading points right"),UFlightlineMiniMap::HeadingVector(90).Equals(FVector2D(1,0),.001));return true;}
#endif
