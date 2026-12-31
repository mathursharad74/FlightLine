#pragma once
#include "CoreMinimal.h"
// WGS84 authority. Regional presentation is an ellipsoidal azimuthal-equidistant
// chart with explicit source orthometric vertical Z, not an ellipsoidal-height curved-Earth renderer.
namespace FlightlineGeo {
constexpr double A=6378137.,F=1./298.257223563,B=A*(1-F),Lat0=42.35105816666667,Lon0=-71.01179388888889;
inline bool Inverse(double Lat1,double Lon1,double Lat2,double Lon2,double& Distance,double& Bearing){
 if(!FMath::IsFinite(Lat1)||!FMath::IsFinite(Lon1)||!FMath::IsFinite(Lat2)||!FMath::IsFinite(Lon2)||FMath::Abs(Lat1)>89||FMath::Abs(Lat2)>89)return false;
 const double U1=FMath::Atan((1-F)*FMath::Tan(FMath::DegreesToRadians(Lat1))),U2=FMath::Atan((1-F)*FMath::Tan(FMath::DegreesToRadians(Lat2))),L=FMath::DegreesToRadians(Lon2-Lon1);double Lambda=L,Sigma=0,SinSigma=0,CosSigma=0,Cos2A=0,Cos2SM=0;bool Converged=false;
 for(int I=0;I<64;++I){const double SL=FMath::Sin(Lambda),CL=FMath::Cos(Lambda),P=FMath::Cos(U2)*SL,Q=FMath::Cos(U1)*FMath::Sin(U2)-FMath::Sin(U1)*FMath::Cos(U2)*CL;SinSigma=FMath::Sqrt(P*P+Q*Q);if(SinSigma<1e-15){Distance=0;Bearing=0;return true;}CosSigma=FMath::Sin(U1)*FMath::Sin(U2)+FMath::Cos(U1)*FMath::Cos(U2)*CL;Sigma=FMath::Atan2(SinSigma,CosSigma);const double SA=FMath::Cos(U1)*FMath::Cos(U2)*SL/SinSigma;Cos2A=1-SA*SA;Cos2SM=Cos2A>1e-15?CosSigma-2*FMath::Sin(U1)*FMath::Sin(U2)/Cos2A:0;const double C=F/16*Cos2A*(4+F*(4-3*Cos2A)),Old=Lambda;Lambda=L+(1-C)*F*SA*(Sigma+C*SinSigma*(Cos2SM+C*CosSigma*(-1+2*Cos2SM*Cos2SM)));if(FMath::Abs(Lambda-Old)<1e-13){Converged=true;break;}}
 if(!Converged)return false;const double U2S=Cos2A*(A*A-B*B)/(B*B),K1=1+U2S/16384*(4096+U2S*(-768+U2S*(320-175*U2S))),K2=U2S/1024*(256+U2S*(-128+U2S*(74-47*U2S))),Delta=K2*SinSigma*(Cos2SM+K2/4*(CosSigma*(-1+2*Cos2SM*Cos2SM)-K2/6*Cos2SM*(-3+4*SinSigma*SinSigma)*(-3+4*Cos2SM*Cos2SM)));Distance=B*K1*(Sigma-Delta);Bearing=FMath::Atan2(FMath::Cos(U2)*FMath::Sin(Lambda),FMath::Cos(U1)*FMath::Sin(U2)-FMath::Sin(U1)*FMath::Cos(U2)*FMath::Cos(Lambda));return FMath::IsFinite(Distance);
}
inline bool Direct(double Lat,double Lon,double Distance,double Bearing,double& OutLat,double& OutLon){
 if(!FMath::IsFinite(Distance)||Distance<0||Distance>3000000||!FMath::IsFinite(Bearing))return false;
 const double U=FMath::Atan((1-F)*FMath::Tan(FMath::DegreesToRadians(Lat))),S1=FMath::Atan2(FMath::Tan(U),FMath::Cos(Bearing)),SA=FMath::Cos(U)*FMath::Sin(Bearing),C2A=1-SA*SA,US=C2A*(A*A-B*B)/(B*B),K1=1+US/16384*(4096+US*(-768+US*(320-175*US))),K2=US/1024*(256+US*(-128+US*(74-47*US)));double S=Distance/(B*K1),C2SM=0;bool Done=false;
 for(int I=0;I<64;++I){C2SM=FMath::Cos(2*S1+S);const double SS=FMath::Sin(S),CS=FMath::Cos(S),D=K2*SS*(C2SM+K2/4*(CS*(-1+2*C2SM*C2SM)-K2/6*C2SM*(-3+4*SS*SS)*(-3+4*C2SM*C2SM))),Next=Distance/(B*K1)+D;if(FMath::Abs(Next-S)<1e-13){S=Next;Done=true;break;}S=Next;}
 if(!Done)return false;const double SS=FMath::Sin(S),CS=FMath::Cos(S),T=FMath::Sin(U)*SS-FMath::Cos(U)*CS*FMath::Cos(Bearing);OutLat=FMath::RadiansToDegrees(FMath::Atan2(FMath::Sin(U)*CS+FMath::Cos(U)*SS*FMath::Cos(Bearing),(1-F)*FMath::Sqrt(SA*SA+T*T)));const double L=FMath::Atan2(SS*FMath::Sin(Bearing),FMath::Cos(U)*CS-FMath::Sin(U)*SS*FMath::Cos(Bearing)),C=F/16*C2A*(4+F*(4-3*C2A));OutLon=Lon+FMath::RadiansToDegrees(L-(1-C)*F*SA*(S+C*SS*(C2SM+C*CS*(-1+2*C2SM*C2SM))));return FMath::IsFinite(OutLat)&&FMath::IsFinite(OutLon);
}
inline bool Project(double Lat,double Lon,FVector2D& EN){double D,T;if(!Inverse(Lat0,Lon0,Lat,Lon,D,T))return false;EN=FVector2D(D*FMath::Sin(T),D*FMath::Cos(T)-800);return true;}
inline bool Unproject(double E,double N,double& Lat,double& Lon){return Direct(Lat0,Lon0,FMath::Sqrt(E*E+(N+800)*(N+800)),FMath::Atan2(E,N+800),Lat,Lon);}
inline FVector ECEF(double Lat,double Lon,double EllipsoidHeight){const double P=FMath::DegreesToRadians(Lat),L=FMath::DegreesToRadians(Lon),R=A/FMath::Sqrt(1-F*(2-F)*FMath::Square(FMath::Sin(P)));return FVector((R+EllipsoidHeight)*FMath::Cos(P)*FMath::Cos(L),(R+EllipsoidHeight)*FMath::Cos(P)*FMath::Sin(L),(R*(1-F*(2-F))+EllipsoidHeight)*FMath::Sin(P));}
}
