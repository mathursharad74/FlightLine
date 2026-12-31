#if WITH_DEV_AUTOMATION_TESTS
#include "Misc/AutomationTest.h"
#include "FlightlineGlobalGeodesy.h"
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FFlightlineGlobalGeodesy,"Flightline.Terrain.GlobalCoordinateFoundation",EAutomationTestFlags::EditorContext|EAutomationTestFlags::EngineFilter)
bool FFlightlineGlobalGeodesy::RunTest(const FString&){
 struct FReference{double Lat,Lon,H,X,Y,Z;};
 // Independent PROJ EPSG4979->4978 references; H is a test ellipsoid height, not a claimed MSL survey.
 const FReference References[]={
 {42.364,-71.009,0,1535931.6532524300,-4462946.6405813191,4275564.4990311284},
 {63.0695,-151.0074,6190,-2535912.2388158427,-1405250.9795972330,5669009.5657834969},
 {19.8207,-155.4681,4207,-5464343.6099419324,-2493919.9635239406,2150460.6635702578},
 {46.8523,-121.7603,4392,-2301636.3917916203,-3717909.1355088479,4633755.4738801448},
 {52,179.8,30,-3934954.9632814024,13735.6397936376,5002826.9858052433},
 {52,-179.8,30,-3934954.9632814024,-13735.6397936376,5002826.9858052433}};
 for(const auto& R:References){FVector P;TestTrue(TEXT("Global geodetic conversion accepts all national theaters"),FlightlineGlobalGeo::ToECEF(R.Lat,R.Lon,R.H,P));TestTrue(TEXT("Independent ECEF reference below1cm"),P.Equals(FVector(R.X,R.Y,R.Z),.01));double Lat,Lon,H;TestTrue(TEXT("Global inverse converges"),FlightlineGlobalGeo::FromECEF(P,Lat,Lon,H));TestTrue(TEXT("National roundtrip latitude and height"),FMath::Abs(Lat-R.Lat)<1e-9&&FMath::Abs(Lon-R.Lon)<1e-9&&FMath::Abs(H-R.H)<.001);FlightlineGlobalGeo::FLocalFrame Frame(R.Lat,R.Lon,R.H);const FVector Delta(1245,-333,61);TestTrue(TEXT("Double precision local north/east/up roundtrip"),Frame.ToLocal(Frame.ToEarth(Delta)).Equals(Delta,.000001));TestTrue(TEXT("Local basis remains orthonormal"),FMath::Abs(FVector::DotProduct(Frame.East,Frame.Up))<1e-12&&FMath::Abs(Frame.North.Size()-1)<1e-12);}
 double Lat,Lon,H;TestFalse(TEXT("Earth center has no valid surface coordinate"),FlightlineGlobalGeo::FromECEF(FVector::ZeroVector,Lat,Lon,H));FVector P;TestFalse(TEXT("Nonfinite coordinates rejected"),FlightlineGlobalGeo::ToECEF(INFINITY,0,0,P));
 TestTrue(TEXT("Pole conversion remains finite"),FlightlineGlobalGeo::ToECEF(90,0,10,P)&&FlightlineGlobalGeo::FromECEF(P,Lat,Lon,H)&&FMath::Abs(H-10)<.001);
 FlightlineGlobalGeo::FLocalFrame Frame(FlightlineGeo::Lat0,FlightlineGeo::Lon0,0);double FarLat,FarLon;FlightlineGeo::Direct(FlightlineGeo::Lat0,FlightlineGeo::Lon0,10000,PI/2,FarLat,FarLon);FlightlineGlobalGeo::ToECEF(FarLat,FarLon,0,P);TestTrue(TEXT("Earth curvature is retained instead of stretching a flat chart"),Frame.ToLocal(P).Z<-7&&Frame.ToLocal(P).Z>-9);
 return true;
}
#endif
