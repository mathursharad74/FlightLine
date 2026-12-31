#pragma once
#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "FlightlineCockpit.generated.h"
class USceneComponent; class UCanvas; class UCanvasRenderTarget2D; class UStaticMeshComponent;
UCLASS()
class FLIGHTLINE_API UFlightlineCockpit : public UActorComponent {
 GENERATED_BODY()
public:
 UFlightlineCockpit();
 void SetFighter(bool Enabled){bFighter=Enabled;}
 void SetHUDUpdatesEnabled(bool Enabled){bHUDUpdatesEnabled=Enabled;}
 void UpdateRadar(bool Page,bool Contact,bool Locked,float AzDeg,float RangeKm,int32 ScaleKm){bFacesDirty|=bRadarPage!=Page||bRadarContact!=Contact||bRadarLocked!=Locked||RadarAzDeg!=AzDeg||RadarRangeKm!=RangeKm||RadarScaleKm!=ScaleKm;bRadarPage=Page;bRadarContact=Contact;bRadarLocked=Locked;RadarAzDeg=AzDeg;RadarRangeKm=RangeKm;RadarScaleKm=ScaleKm;}
 void UpdateJet(float Mach,float G,float FuelLb,float Gear,float Brake){bHUDDirty|=JetMach!=Mach||JetG!=G;bFacesDirty|=JetMach!=Mach||JetG!=G||JetFuel!=FuelLb||JetGear!=Gear||JetBrake!=Brake;JetMach=Mach;JetG=G;JetFuel=FuelLb;JetGear=Gear;JetBrake=Brake;}
 void Initialize(USceneComponent* AircraftRoot,FVector PilotOrigin=FVector(-10,-23,75));
 void Update(float MPH,float AltFt,float VSI,float RPM,float FuelGal,float Flaps,float Trim,float PitchDeg,float RollDeg,float HeadingDeg,float Elevator,float Aileron,float SimTimeSeconds=0);
 static float GaugeNeedleAngle(int32 GaugeIndex,float Value);
 static float AltimeterHandAngle(float Feet,float FeetPerTurn);
 virtual void TickComponent(float DeltaTime,ELevelTick TickType,FActorComponentTickFunction* ThisTickFunction) override;
private:
 friend class FFlightlineFighterCockpitAutomation;
 bool bRadarPage=false,bRadarContact=false,bRadarLocked=false;
 float RadarAzDeg=0,RadarRangeKm=0;
 int32 RadarScaleKm=5;
 bool bFighter=false,bMountainNavigationEnabled=false;
 float JetMach=0,JetG=1,JetFuel=0,JetGear=0,JetBrake=0;
 void InitializeFighter(USceneComponent* AircraftRoot,FVector PilotOrigin);
 void DrawFighter(UCanvas* Canvas,int32 Width,int32 Height);
 UFUNCTION() void DrawJetHUD(UCanvas* Canvas,int32 Width,int32 Height);
 UFUNCTION() void DrawMountainHUD(UCanvas* Canvas,int32 Width,int32 Height);
 UPROPERTY() UCanvasRenderTarget2D* MountainHUD=nullptr;
 float MountainAge=0; FString MountainTextKey;
 UPROPERTY() UCanvasRenderTarget2D* JetHUD=nullptr;
 UPROPERTY() UCanvasRenderTarget2D* Faces=nullptr;
 UPROPERTY() USceneComponent* Mount=nullptr;
 UPROPERTY() TArray<UStaticMeshComponent*> Yokes;
 UPROPERTY() USceneComponent* FighterStickPivot=nullptr;
 bool bFacesDirty=true,bHUDDirty=true,bHUDUpdatesEnabled=true; float Values[10]={}; float Pitch=0,Roll=0,ElevatorValue=0,AileronValue=0,DrawAge=0,SimTime=0;
 UFUNCTION() void DrawFaces(UCanvas* Canvas,int32 Width,int32 Height);
 UStaticMeshComponent* Box(const FString& Name,FVector Position,FVector Size);
};


