#pragma once
#include "CoreMinimal.h"
#include "FlightlineGeodesy.h"
// National coordinate foundation. Heights here are ELLIPSOIDAL metres.
// Source orthometric DEM values require an explicit geoid conversion before use.
// This does not activate a national renderer or extend the legacy Boston chart.
namespace FlightlineGlobalGeo {
inline bool ToECEF(double Lat,double Lon,double EllipsoidHeight,FVector& Out){
 if(!FMath::IsFinite(Lat)||!FMath::IsFinite(Lon)||!FMath::IsFinite(EllipsoidHeight)||FMath::Abs(Lat)>90||FMath::Abs(Lon)>180)return false;
 Out=FlightlineGeo::ECEF(Lat,Lon,EllipsoidHeight);return !Out.ContainsNaN();
}
inline bool FromECEF(const FVector& P,double& Lat,double& Lon,double& EllipsoidHeight){
 if(P.ContainsNaN()||P.SizeSquared()<1)return false;
 const double R=FMath::Sqrt(P.X*P.X+P.Y*P.Y),E2=FlightlineGeo::F*(2-FlightlineGeo::F);
 if(R<1e-8){Lat=P.Z>=0?90:-90;Lon=0;EllipsoidHeight=FMath::Abs(P.Z)-FlightlineGeo::B;return true;}
 double Phi=FMath::Atan2(P.Z,R*(1-E2));
 for(int I=0;I<20;++I){const double S=FMath::Sin(Phi),N=FlightlineGeo::A/FMath::Sqrt(1-E2*S*S);const double Next=FMath::Atan2(P.Z+E2*N*S,R);if(FMath::Abs(Next-Phi)<1e-14){Phi=Next;break;}Phi=Next;}
 const double S=FMath::Sin(Phi),C=FMath::Cos(Phi),N=FlightlineGeo::A/FMath::Sqrt(1-E2*S*S);
 EllipsoidHeight=FMath::Abs(C)>.1?R/C-N:P.Z/S-N*(1-E2);Lat=FMath::RadiansToDegrees(Phi);Lon=FMath::RadiansToDegrees(FMath::Atan2(P.Y,P.X));
 return FMath::IsFinite(Lat)&&FMath::IsFinite(Lon)&&FMath::IsFinite(EllipsoidHeight);
}
struct FLocalFrame {
 FVector Origin=FVector::ZeroVector,East=FVector::ZeroVector,North=FVector::ZeroVector,Up=FVector::ZeroVector;bool Valid=false;
 FLocalFrame(double Lat,double Lon,double EllipsoidHeight){
  if(!ToECEF(Lat,Lon,EllipsoidHeight,Origin))return;
  const double P=FMath::DegreesToRadians(Lat),L=FMath::DegreesToRadians(Lon);East={-FMath::Sin(L),FMath::Cos(L),0};North={-FMath::Sin(P)*FMath::Cos(L),-FMath::Sin(P)*FMath::Sin(L),FMath::Cos(P)};Up={FMath::Cos(P)*FMath::Cos(L),FMath::Cos(P)*FMath::Sin(L),FMath::Sin(P)};Valid=true;
 }
 // Unreal-compatible local axes: north X, east Y, up Z, in metres.
 FVector ToLocal(const FVector& Ecef)const{const FVector D=Ecef-Origin;return {FVector::DotProduct(D,North),FVector::DotProduct(D,East),FVector::DotProduct(D,Up)};}
 FVector ToEarth(const FVector& Local)const{return Origin+North*Local.X+East*Local.Y+Up*Local.Z;}
};
}
