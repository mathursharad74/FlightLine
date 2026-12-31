#pragma once
#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "Async/Future.h"
#include "FlightlineMiniMap.generated.h"
class UCanvas;class UTexture2D;
UCLASS()
class FLIGHTLINE_API UFlightlineMiniMap:public UActorComponent{
 GENERATED_BODY()
public:
 UFlightlineMiniMap();
 void BeginPlay()override;
 void TickComponent(float,ELevelTick,FActorComponentTickFunction*)override;
 void Draw(UCanvas*,float Heading);
 static FVector2D MapPoint(double Lat,double Lon,double CenterLat,double CenterLon,float Pixels,double HalfRange=9000);
 static FVector2D HeadingVector(float Degrees){return FVector2D(FMath::Sin(FMath::DegreesToRadians(Degrees)),-FMath::Cos(FMath::DegreesToRadians(Degrees)));}
 int32 CachedTiles()const{return Cache.Num();}
 int32 DrawnFrames()const{return Frames;}
private:
 struct FTile{FIntPoint Key;int32 W=0,H=0;TArray64<uint8> Pixels;};
 TFuture<TSharedPtr<FTile,ESPMode::ThreadSafe>> Pending;
 TMap<FIntPoint,UTexture2D*> Cache;TSet<FIntPoint> Missing;
 UPROPERTY(Transient) TArray<UTexture2D*> Owned;
 double Latitude=42.36,Longitude=-71.009,PlaceAge=10,PlaceDistanceKm=0;
 FString Place;bool Enabled=true;
 int32 Frames=0;
};
