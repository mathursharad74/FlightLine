#pragma once
#include "FlightlineGeodesy.h"
namespace FlightlineMountainNavigation {
constexpr double Latitude=44.2706,Longitude=-71.3033,SummitM=1917.;
struct FState { bool Valid=false,Near=false; double Bearing=0,RangeNM=0,Turn=0; FVector Target=FVector::ZeroVector; };
inline FState Evaluate(const FVector& Position,double TrueHeading){
 FState S;double Lat,Lon,Distance,Bearing;FVector2D Target;
 if(Position.ContainsNaN()||!FMath::IsFinite(TrueHeading)||!FlightlineGeo::Unproject(Position.Y/100,Position.X/100,Lat,Lon)||!FlightlineGeo::Inverse(Lat,Lon,Latitude,Longitude,Distance,Bearing)||!FlightlineGeo::Project(Latitude,Longitude,Target))return S;
 S.Valid=true;S.Bearing=FMath::Fmod(FMath::RadiansToDegrees(Bearing)+360.,360.);S.RangeNM=Distance/1852.;S.Near=S.RangeNM<2.;S.Turn=FMath::FindDeltaAngleDegrees(TrueHeading,S.Bearing);S.Target=FVector(Target.Y*100,Target.X*100,SummitM*100);return S;
}
inline FVector2D EdgeDirection(const FVector& CameraLocal){
 // Behind targets need a horizontal turn cue even when slightly above/below.
 const double Horizontal=CameraLocal.X<0?(CameraLocal.Y<0?-1.:1.)*FMath::Max(FMath::Abs(CameraLocal.Y),-CameraLocal.X):CameraLocal.Y;
 const FVector2D D(Horizontal,-CameraLocal.Z);return D.IsNearlyZero()?FVector2D(1,0):D.GetSafeNormal();
}
inline FString Instruction(const FState& S){
 if(!S.Valid)return TEXT("NAV UNAVAILABLE");if(S.Near)return TEXT("NEAR SUMMIT");
 return FMath::Abs(S.Turn)<3?TEXT("ON COURSE"):FString::Printf(TEXT("TURN %s %.0f DEG"),S.Turn<0?TEXT("LEFT"):TEXT("RIGHT"),FMath::Abs(S.Turn));
}
}
