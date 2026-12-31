#pragma once
#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "GameFramework/HUD.h"
#include "FlightlineDogfight.generated.h"
class ULineBatchComponent;

// Game encounter dynamics are independent of the player's authoritative JSBSim model.
struct FFlightlineDuel {
 enum class EPhase { Off, Waiting, Engaged, Won, Lost };
 struct FShot { FVector Position, Velocity; float Life; bool bHostile; double Distance=0; };
 EPhase Phase=EPhase::Off;
 FVector Enemy=FVector::ZeroVector,Direction=FVector::ForwardVector;
 FVector PreviousPlayer=FVector::ZeroVector;
 FVector InitialDirection=FVector::ForwardVector;
 float EnemySpeed=15400,PlayerHP=100,EnemyHP=100,Time=0,PlayerCooldown=0,EnemyCooldown=0,BreakTime=0;
 int32 Wave=0,Ammo=240,PlayerHits=0,EnemyHits=0,PlayerShots=0;
 FVector LastInheritedVelocity=FVector::ZeroVector;
 double LastMuzzleSpeed=0;
 double MaxEnemyHeadingChange=0;
 TArray<FShot> Shots;
 void StartWave(const FVector& Player,const FVector& Forward,int32 NewWave);
 void Step(float Dt,const FVector& Player,const FVector& Forward,bool Fire,double GroundFloor,const FVector& OwnVelocity=FVector::ZeroVector,const FVector& Wind=FVector::ZeroVector,double Density=1.225);
 static bool SweptHit(const FVector& Start,const FVector& End,const FVector& TargetStart,const FVector& TargetEnd,double Radius);
 static void AdvanceRound(FShot& Shot,double Dt,const FVector& Wind,double Density);
 static FVector Muzzle(const FVector& Position,const FVector& Forward){return Position+Forward*650+FVector(0,0,40);}
 static FVector LeadAim(const FVector& Player,const FVector& Velocity,const FVector& Target,const FVector& TargetVelocity,const FVector& Wind,double Density,const FVector& TargetAcceleration=FVector::ZeroVector);
 static bool RadarDetects(const FVector& Local,float& Azimuth,float& RangeKm);
 static bool RadarScope(const FVector& Relative,double Heading,float& Bearing,float& RangeKm);
 static int32 SelectRadarScale(int32 Current,float RangeKm,bool Contact);
 static bool TracerSegment(const FShot& Shot,FVector& Tail);
 static constexpr double MuzzleSpeed=103000.;
};

UCLASS()
class FLIGHTLINE_API UFlightlineDogfight : public UActorComponent {
 GENERATED_BODY()
public:
 void Arm();
 void Stop();
 void Update(float Dt,bool Ready,bool Paused,bool Fire,double Floor,const FVector& Velocity,const FVector& Wind,double Density);
 bool ToggleLock();
 bool HasContact()const{return bContact;}
 bool HasRadarBlip()const{return bRadarBlip;}
 bool DrewTracer()const{return bDrewTracer;}
 bool IsLocked()const{return bLocked;}
 float Azimuth()const{return RadarAzimuth;}
 float RangeKm()const{return RadarRangeKm;}
 int32 ScopeKm()const{return RadarScaleKm;}
 int32 MinimumScopeKm()const{return MinRadarScaleKm;}
 const FVector& LeadDirection()const{return AimDirection;}
 bool IsActive()const{return Duel.Phase!=FFlightlineDuel::EPhase::Off;}
 const FFlightlineDuel& State()const{return Duel;}
 float EnemyTravelMeters()const{return EnemyTravel/100.f;}
private:
 FFlightlineDuel Duel;
 UPROPERTY(Transient) AActor* Opponent=nullptr;
 UPROPERTY(Transient) ULineBatchComponent* TracerLines=nullptr;
 float EnemyTravel=0;
 bool bContact=false,bLocked=false;
 bool bRadarBlip=false,bDrewTracer=false;
 bool bHadTrack=false;
 float RadarAzimuth=0,RadarRangeKm=0,LeadAge=0;
 int32 RadarScaleKm=5,MinRadarScaleKm=5;
 FVector AimDirection=FVector::ForwardVector;
 FVector PreviousTrackVelocity=FVector::ZeroVector,TrackAcceleration=FVector::ZeroVector;
 void UpdateTrack(float Dt,const FVector& Velocity,const FVector& Wind,double Density);
 void BuildOpponent();
 void UpdateTracers(bool Visible);
};

UCLASS()
class FLIGHTLINE_API AFlightlineDuelHUD : public AHUD {
 GENERATED_BODY()
public:
 void DrawHUD() override;
 bool DrewLockedTrack() const{return bDrewLockedTrack;}
 bool DrewOffAxisSearchTrack() const{return bDrewOffAxisSearchTrack;}
 bool DrewLeadCue() const{return bDrewLeadCue;}
private:
 bool bDrewLockedTrack=false,bDrewLeadCue=false,bDrewOffAxisSearchTrack=false;
};
